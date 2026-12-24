import os
import random
from datetime import datetime, timedelta, timezone
from functools import wraps

from dotenv import load_dotenv
from flask import (
    Flask, Response, abort, jsonify, redirect, render_template, request, session, url_for,
)
from supabase import create_client

from src.analysis_report import TABLES, build_report
from src.ingest import (
    COLUMN_HELP, ENUMS, SAMPLES, SPECS, IngestError, check_rows, clean_rows, process_csv, rows_text, table_columns,
)

load_dotenv()

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_KEY"]  # publishable (anon) key
SUPABASE_SECRET_KEY = os.environ["SUPABASE_SECRET_KEY"]  # SERVER ONLY.

app = Flask(__name__, static_folder="static")
app.secret_key = os.environ["FLASK_SECRET_KEY"]
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(days=30),  # returning users skip the login page
    MAX_CONTENT_LENGTH=3 * 1024 * 1024,             # reject huge uploads early
)

# Server-side client that saves users' data. It never receives a user's token,
# and every query below is filtered by the logged-in user's id.
admin = create_client(SUPABASE_URL, SUPABASE_SECRET_KEY)

# Onboarding steps, in order: 0 = name, then one step per CSV. 5 steps = done.
STEP_KEYS = ["name", *SPECS]
TOTAL_STEPS = len(STEP_KEYS)

# One of these is shown under the welcome heading, picked fresh on every homepage load
TAGLINES = [
    "Ready to dive into your financial journey?",
    "Ready to take control of your financial future?",
    "Let’s map out your next big financial move.",
    "Step into smarter spending and effortless growth.",
    "Your journey to financial clarity starts right here.",
    "Ready to turn your financial goals into milestones?",
]


# ---------------------------------------------------------------- helpers
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def onboarded_required(view):
    """Use under @login_required: sends new users to the data collection page first."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("onboarded"):
            return redirect(url_for("onboarding"))
        return view(*args, **kwargs)

    return wrapped


def get_step(user_id):
    rows = (
        admin.table("profiles").select("onboarding_step").eq("id", user_id).limit(1).execute().data
    )
    return rows[0]["onboarding_step"] if rows else 0


def save_profile(**fields):
    """Create/update this user's profile row (only the given columns change)."""
    user = session["user"]
    admin.table("profiles").upsert({"id": user["id"], "email": user["email"], **fields}).execute()


def finish_step(index, step_now):
    """Mark step `index` done. Returns True when the last step is complete."""
    new_step = max(step_now, index + 1)
    save_profile(onboarding_step=new_step)
    done = new_step >= TOTAL_STEPS
    if done:
        session["onboarded"] = True
    return done


@app.errorhandler(413)
def too_large(_):
    return jsonify(error="The file is too large. Please keep it under 2 MB."), 413


# ------------------------------------------------------------------- pages
@app.route("/")
def home():
    if "user" in session:
        return redirect(url_for("homepage"))
    return render_template("index.html")


@app.route("/login")
def login():
    if "user" in session:
        return redirect(url_for("homepage"))
    return render_template(
        "login.html", supabase_url=SUPABASE_URL, supabase_key=SUPABASE_KEY
    )


@app.route("/signup")
def signup():
    """Create-an-account page. Supabase creates the user; the page then sends them to Login."""
    if "user" in session:
        return redirect(url_for("homepage"))
    return render_template(
        "signup.html", supabase_url=SUPABASE_URL, supabase_key=SUPABASE_KEY
    )


@app.post("/auth/session")
def auth_session():
    """Receives the Supabase access token, verifies it and starts the Flask session."""
    token = (request.get_json(silent=True) or {}).get("access_token")
    if not token:
        return jsonify(error="Missing access token."), 400

    sb = create_client(SUPABASE_URL, SUPABASE_KEY)  # new client per login, token is never shared
    try:
        user = sb.auth.get_user(token).user
    except Exception as exc:
        app.logger.warning("Token verification failed: %s", exc)
        user = None
    if user is None:
        return jsonify(error="Login could not be verified. Please try again."), 401

    # Record the login in Supabase (RLS: users can only write their own row)
    row = {
        "id": user.id,
        "email": user.email,
        "last_login_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        sb.postgrest.auth(token)
        sb.table("profiles").upsert(row).execute()
    except Exception as exc:  # a profile hiccup must not block a valid login
        app.logger.warning("Could not update profile: %s", exc)

    # Onboarding progress
    # The name comes from the onboarding form (not from Google)
    profile = {}
    try:
        rows = (
            admin.table("profiles")
            .select("preferred_name, onboarding_step")
            .eq("id", user.id)
            .limit(1)
            .execute()
            .data
        )
        profile = rows[0] if rows else {}
    except Exception as exc:
        app.logger.warning("Could not read profile: %s", exc)

    session.clear()
    session.permanent = True
    session["user"] = {
        "id": user.id,
        "email": user.email,
        "name": profile.get("preferred_name") or "",
    }
    session["onboarded"] = (profile.get("onboarding_step") or 0) >= TOTAL_STEPS
    return jsonify(ok=True)


@app.route("/homepage")
@login_required
@onboarded_required
def homepage():
    return render_template(
        "home.html",
        name=session["user"]["name"],
        email=session["user"]["email"],
        tagline=random.choice(TAGLINES),
    )


# ---- Pages linked from the homepage tiles ----
# Income, Assets and Loans share one template (templates/analysis.html)
PAGES = {
    "income": {
        "title": "Income Analysis", "bar_title": "Income by source", "bar_note": "Total income",
        "pie_title": "Income distribution", "centre": "total income",
        "horizontal": True, "empty": "No income data yet.",
    },
    "assets": {
        "title": "Assets Analysis", "bar_title": "Assets by type", "bar_note": "Current value",
        "pie_title": "Asset allocation", "centre": "total assets",
        "horizontal": False, "empty": "No assets yet.",
    },
    "loans": {
        "title": "Loans Analysis", "bar_title": "Loans by type", "bar_note": "Outstanding amount",
        "pie_title": "Loan composition", "centre": "outstanding",
        "horizontal": True, "empty": "No loans yet.",
    },
}


def analysis_page(kind):
    return render_template("analysis.html", kind=kind, page=PAGES[kind])


def fetch_user_rows(table, columns):
    """All of the logged-in user's rows from `table`, 1000 at a time."""
    user_id = session["user"]["id"]  # from the server session, never from the browser
    rows, page = [], 1000
    while True:
        query = admin.table(table).select(", ".join(columns)).eq("user_id", user_id)
        for column in columns:  # a fixed order keeps the pages from overlapping
            query = query.order(column)
        batch = query.range(len(rows), len(rows) + page - 1).execute().data
        rows += batch
        if len(batch) < page:
            return rows


@app.get("/api/analysis/<kind>")
@login_required
@onboarded_required
def analysis_data(kind):
    """Numbers and chart data for the Expense, Income, Assets, Loans and Wealth Scores pages."""
    if kind not in TABLES:
        abort(404)
    try:
        tables = {name: fetch_user_rows(name, cols) for name, cols in TABLES[kind].items()}
        return jsonify(build_report(kind, tables))
    except Exception:
        app.logger.exception("Report for %s failed", kind)
        return jsonify(error="We could not load your data. Please try again."), 500


@app.route("/income")
@login_required
@onboarded_required
def income():
    return analysis_page("income")

@app.route("/expense")
@login_required
@onboarded_required
def expense():
    return render_template("expense.html")


@app.route("/assets")
@login_required
@onboarded_required
def assets():
    return analysis_page("assets")


@app.route("/loans")
@login_required
@onboarded_required
def loans():
    return analysis_page("loans")


@app.route("/summary")
@login_required
@onboarded_required
def summary():
    return render_template("wealth.html")


@app.route("/ai-chat")
@login_required
@onboarded_required
def ai_chat():
    return render_template("ai_chat.html")

# ------------------------------------- manage your CSV data (homepage menu)
def save_rows(kind, rows):
    """Replaces this user's rows in one table (all or nothing, done inside Supabase)."""
    admin.rpc(
        "replace_user_rows", {"p_table": kind, "p_user": session["user"]["id"], "p_rows": rows}
    ).execute()


def table_payload(kind, rows):
    spec = SPECS[kind]
    return {
        "kind": kind,
        "label": spec["label"],
        "columns": table_columns(kind),
        "numeric": spec["numeric"],
        "enums": {column: ENUMS[column] for column in table_columns(kind) if column in ENUMS},
        "help": COLUMN_HELP[kind],
        "rows": rows,
    }


@app.get("/api/data")
@login_required
@onboarded_required
def data_overview():
    """How many rows each of the four tables has (shown in the menu)."""
    user_id = session["user"]["id"]
    try:
        tables = []
        for kind, spec in SPECS.items():
            result = (
                admin.table(kind).select("date", count="exact").eq("user_id", user_id).limit(1).execute()
            )
            tables.append({"kind": kind, "label": spec["label"], "rows": result.count or 0})
        return jsonify(tables=tables)
    except Exception:
        app.logger.exception("Data overview failed")
        return jsonify(error="We could not load your tables. Please try again."), 500


@app.get("/api/data/<kind>")
@login_required
@onboarded_required
def data_table(kind):
    if kind not in SPECS:
        abort(404)
    try:
        rows = fetch_user_rows(kind, table_columns(kind))
        return jsonify(table_payload(kind, rows))
    except Exception:
        app.logger.exception("Reading %s failed", kind)
        return jsonify(error="We could not load this table. Please try again."), 500


def save_and_reply(kind, rows, log):
    """Saves cleaned rows, then sends back the table as it is now stored."""
    try:
        save_rows(kind, rows)
    except Exception:
        app.logger.exception("Saving %s failed", kind)
        return jsonify(error="We could not save your data. Please try again."), 500
    label = SPECS[kind]["label"]
    return jsonify(ok=True, message=f"{label} CSV updated successfully", log=log,
                   **table_payload(kind, rows))


@app.post("/api/data/<kind>/rows")
@login_required
@onboarded_required
def data_save_rows(kind):
    """Saves an edited table. Every cell is checked first, like an upload."""
    if kind not in SPECS:
        abort(404)
    rows = (request.get_json(silent=True) or {}).get("rows")
    errors = check_rows(kind, rows)
    if errors:
        return jsonify(error="Please fix the highlighted values.", errors=errors), 422
    log = []
    try:
        cleaned = clean_rows(kind, rows, log)
    except IngestError as exc:
        return jsonify(error=str(exc), errors=[]), 422
    return save_and_reply(kind, cleaned, log)


@app.post("/api/data/<kind>/upload")
@login_required
@onboarded_required
def data_upload(kind):
    """Replaces a table with a new CSV file, cleaned and checked like onboarding."""
    if kind not in SPECS:
        abort(404)
    file = request.files.get("file")
    if file is None or not file.filename:
        return jsonify(error="Please choose a CSV file."), 400
    if not file.filename.lower().endswith(".csv"):
        return jsonify(error="Please upload a .csv file."), 400
    log = []
    try:
        rows = process_csv(kind, file.read(), log)
    except IngestError as exc:
        return jsonify(error=str(exc)), 422
    return save_and_reply(kind, rows, log)

# ------------------------------------------- data collection (onboarding)
@app.route("/onboarding")
@login_required
def onboarding():
    step = get_step(session["user"]["id"])
    if step >= TOTAL_STEPS:
        session["onboarded"] = True
        return redirect(url_for("homepage"))
    return render_template(
        "onboarding.html", specs=SPECS, start=step, total=TOTAL_STEPS
    )


@app.post("/onboarding/name")
@login_required
def onboarding_name():
    name = " ".join(((request.get_json(silent=True) or {}).get("name") or "").split())
    if not 1 <= len(name) <= 40:
        return jsonify(error="Please enter a name (up to 40 characters)."), 400

    step = get_step(session["user"]["id"])
    save_profile(preferred_name=name)
    session["user"]["name"] = name
    session.modified = True
    finish_step(0, step)
    return jsonify(ok=True, done=False, messages=[f"Nice to meet you, {name}!", "Name saved ✓"])


@app.post("/onboarding/upload/<kind>")
@login_required
def onboarding_upload(kind):
    if kind not in SPECS:
        abort(404)
    index = STEP_KEYS.index(kind)
    step = get_step(session["user"]["id"])
    if step < index:
        return jsonify(error="Please finish the previous step first."), 409

    file = request.files.get("file")
    if file is None or not file.filename:
        return jsonify(error="Please choose a CSV file."), 400
    if not file.filename.lower().endswith(".csv"):
        return jsonify(error="Please upload a .csv file."), 400

    label = SPECS[kind]["label"]
    log = []
    try:
        rows = process_csv(kind, file.read(), log)
    except IngestError as exc:
        return jsonify(messages=log, error=str(exc)), 422

    log.append(f"Saving to your {label} table...")
    try:
        admin.rpc(
            "replace_user_rows",
            {"p_table": kind, "p_user": session["user"]["id"], "p_rows": rows},
        ).execute()
    except Exception:
        app.logger.exception("Saving %s failed", kind)
        return jsonify(messages=log, error="We could not save your data. Please try again."), 500

    log.append(f"Saved {rows_text(len(rows))} to {label} ✓")
    done = finish_step(index, step)
    if done:
        log.append("All set! Taking you to your homepage...")
    return jsonify(ok=True, done=done, messages=log)


@app.post("/onboarding/skip/<kind>")
@login_required
def onboarding_skip(kind):
    if kind not in SPECS or not SPECS[kind]["skippable"]:
        abort(404)
    index = STEP_KEYS.index(kind)
    step = get_step(session["user"]["id"])
    if step < index:
        return jsonify(error="Please finish the previous step first."), 409

    try:  # an empty list = table exists, but this user has no rows in it
        admin.rpc(
            "replace_user_rows", {"p_table": kind, "p_user": session["user"]["id"], "p_rows": []}
        ).execute()
    except Exception:
        app.logger.exception("Skipping %s failed", kind)
        return jsonify(error="Something went wrong. Please try again."), 500

    done = finish_step(index, step)
    log = [f"Skipped. No {SPECS[kind]['label'].lower()} saved."]
    if done:
        log.append("All set! Taking you to your homepage...")
    return jsonify(ok=True, done=done, messages=log)


@app.route("/onboarding/sample/<kind>")
@login_required
def onboarding_sample(kind):
    if kind not in SAMPLES:
        abort(404)
    return Response(
        SAMPLES[kind],
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=sample_{kind}.csv"},
    )


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)