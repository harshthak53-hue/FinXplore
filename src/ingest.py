"""Validate and clean one uploaded CSV so it is ready to save in Supabase.

Uses the V1 cleaning pipeline (src/data_cleaning.py) and adds the checks an
upload needs: file size, required columns, number/enum validation.
"""
import csv
import io
import json

import pandas as pd

from src.data_cleaning import clean_column_names, clean_data

MAX_BYTES = 2 * 1024 * 1024   # 2 MB per file
MAX_ROWS = 5000

# One entry per CSV. Order = order of the onboarding steps after the name step.
SPECS = {
    "income": {
        "label": "Income",
        "title": "Upload your income file",
        "required": ["date", "source", "amount"],
        "optional": ["description"],
        "numeric": ["amount"],
        "skippable": False,
    },
    "expenses": {
        "label": "Expenses",
        "title": "Upload your expense file",
        "required": ["date", "category", "amount", "frequency", "expense_type"],
        "optional": ["payment_method", "description"],
        "numeric": ["amount"],
        "skippable": False,
    },
    "assets": {
        "label": "Assets",
        "title": "Upload your assets file (optional)",
        "required": ["date", "asset_type", "name", "value"],
        "optional": [],
        "numeric": ["value"],
        "skippable": True,
    },
    "liabilities": {
        "label": "Loans and liabilities",
        "title": "Upload your loans file (optional)",
        "required": ["date", "loan_type", "name", "outstanding_amount", "monthly_emi"],
        "optional": [],
        "numeric": ["outstanding_amount", "monthly_emi"],
        "skippable": True,
    },
}

# Allowed values (the V1 expense logic depends on these)
ENUMS = {
    "frequency": ["Daily", "Weekly", "Monthly"],
    "expense_type": ["Fixed", "Variable"],
}

# Hints shown in the empty boxes of the edit table (example = grey sample text, note = the
# one-line rule shown in the "What each column needs" strip). Optional columns say so.
COLUMN_HELP = {
    "income": {
        "date": {"example": "2026-01-31", "note": "year-month-day, like 2026-01-31"},
        "source": {"example": "Salary", "note": "where the money came from, like Salary"},
        "amount": {"example": "25000", "note": "a number, like 25000"},
        "description": {"example": "Optional, e.g. Monthly salary", "note": "optional, a short note"},
    },
    "expenses": {
        "date": {"example": "2026-01-31", "note": "year-month-day, like 2026-01-31"},
        "category": {"example": "Food", "note": "what it was for, like Food or Rent"},
        "amount": {"example": "300", "note": "a number, like 300"},
        "frequency": {"example": "", "note": "Daily, Weekly or Monthly"},
        "expense_type": {"example": "", "note": "Fixed or Variable"},
        "payment_method": {"example": "UPI, Cash, Card", "note": "optional, like UPI, Cash or Card"},
        "description": {"example": "Optional note", "note": "optional, a short note"},
    },
    "assets": {
        "date": {"example": "2026-01-31", "note": "year-month-day, like 2026-01-31"},
        "asset_type": {"example": "Gold, FD, Mutual Funds", "note": "the kind of asset, like Gold or FD"},
        "name": {"example": "SBI Fixed Deposit", "note": "your own name for it"},
        "value": {"example": "75000", "note": "today's value as a number, like 75000"},
    },
    "liabilities": {
        "date": {"example": "2026-01-31", "note": "year-month-day, like 2026-01-31"},
        "loan_type": {"example": "Home loan", "note": "the kind of loan, like Home loan"},
        "name": {"example": "HDFC Bank", "note": "the lender or loan name"},
        "outstanding_amount": {"example": "1850000", "note": "amount still to pay, like 1850000"},
        "monthly_emi": {"example": "18500", "note": "monthly payment, like 18500"},
    },
}

SAMPLES = {
    "income": "date,source,amount,description\n"
              "2026-01-01,Salary,75000,Monthly salary\n"
              "2026-01-15,Bonus,3000,Performance bonus\n",
    "expenses": "date,category,amount,frequency,expense_type,payment_method,description\n"
                "2026-01-03,Food,300,Daily,Variable,UPI,Average daily food expense\n"
                "2026-01-18,Electricity,2500,Monthly,Fixed,UPI,Electricity bill\n",
    "assets": "date,asset_type,name,value\n"
              "2026-01-01,Savings account,HDFC Savings Account,45000\n"
              "2026-01-01,Gold,Gold Jewellery,120000\n",
    "liabilities": "date,loan_type,name,outstanding_amount,monthly_emi\n"
                   "2026-01-01,Home loan,HDFC Home Loan,1850000,18500\n"
                   "2026-01-01,Personal loan,Personal Loan,200000,6500\n",
}


def rows_text(n):
    return f"{n} row" + ("" if n == 1 else "s")


class IngestError(Exception):
    """A problem with the uploaded file, written so the user can fix it."""


def _to_number(series):
    """'₹1,850,000.0' -> 1850000.0 ; raises ValueError on anything else."""
    text = (
        series.astype(str)
        .str.replace("₹", "", regex=False)
        .str.replace(",", "", regex=False)
        .str.strip()
    )
    return pd.to_numeric(text, errors="raise")


def process_csv(kind, raw, log):
    """Return cleaned rows (list of dicts) for `kind`.

    `log` is a list; short progress messages are appended to it so the page can
    show the user what is happening. Raises IngestError for a bad file.
    """
    spec = SPECS[kind]
    required, optional = spec["required"], spec["optional"]

    if not raw:
        raise IngestError("The file is empty.")
    if len(raw) > MAX_BYTES:
        raise IngestError("The file is too large. Please keep it under 2 MB.")

    # ---- read -------------------------------------------------------------
    for encoding in ("utf-8-sig", "latin-1"):  # Excel sometimes saves non-UTF-8
        try:
            df = pd.read_csv(io.BytesIO(raw), dtype=str, encoding=encoding)
            break
        except UnicodeDecodeError:
            continue
        except (pd.errors.ParserError, pd.errors.EmptyDataError):
            raise IngestError("This does not look like a valid CSV file.")
    df = df.dropna(how="all")
    if len(df) > MAX_ROWS:
        raise IngestError(f"Too many rows ({len(df)}). The limit is {MAX_ROWS}.")
    log.append(f"Reading file... {rows_text(len(df))} found.")

    # ---- check columns ----------------------------------------------------
    df = clean_column_names(df)
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise IngestError(
            f"Missing column(s): {', '.join(missing)}. "
            f"Your file needs: {', '.join(required)}."
        )
    df = df[required + [c for c in optional if c in df.columns]].copy()
    log.append("Columns look good.")

    # ---- tidy text so blanks count as missing -----------------------------
    for col in df.columns:
        df[col] = df[col].str.strip()
    for col in optional:                      # optional text: blank is fine
        df[col] = df[col].fillna("") if col in df.columns else ""
    for col in required:                      # required: blank = missing row
        df[col] = df[col].replace("", pd.NA)

    # ---- V1 cleaning pipeline --------------------------------------------
    log.append("Cleaning: column names, missing values, numbers, dates, duplicates...")
    before = len(df)
    try:
        df = clean_data(df)
        for col in spec["numeric"]:           # V1 only cleans one amount column
            df[col] = _to_number(df[col]).round(2)
    except ValueError as exc:
        raise IngestError(f"An amount column has a value that is not a number ({exc}).")

    if df.empty:
        raise IngestError(
            "No valid rows were left after cleaning. "
            "Check that every row has a date and an amount."
        )
    for col in spec["numeric"]:
        if (df[col] < 0).any():
            raise IngestError(f"'{col}' cannot contain negative values.")

    for col, allowed in ENUMS.items():
        if col in df.columns:
            df[col] = df[col].str.strip().str.title()
            bad = sorted(set(df[col]) - set(allowed))
            if bad:
                raise IngestError(
                    f"'{col}' must be one of {', '.join(allowed)} "
                    f"(found: {', '.join(bad)})."
                )

    removed = before - len(df)
    note = f" {removed} incomplete, invalid or duplicate row(s) removed." if removed else ""
    log.append(f"Cleaned: {rows_text(len(df))} ready.{note}")

    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    return json.loads(df.to_json(orient="records"))

# ------------------------------------------------- editing a table on the website
def table_columns(kind):
    """The columns of a table, in the order they are shown."""
    return SPECS[kind]["required"] + SPECS[kind]["optional"]


def check_rows(kind, rows):
    """Check every cell of an edited table the way an upload is checked.

    Returns a list of {"row": n, "column": name, "message": text}; row is the
    position in the table starting at 1 (None = a problem with the whole table).
    An empty list means every value is fine.
    """
    spec = SPECS[kind]
    if not isinstance(rows, list):
        return [{"row": None, "column": None, "message": "No table was received."}]
    if not rows and not spec["skippable"]:
        return [{"row": None, "column": None,
                 "message": f"{spec['label']} needs at least one row."}]
    if len(rows) > MAX_ROWS:
        return [{"row": None, "column": None,
                 "message": f"Too many rows ({len(rows)}). The limit is {MAX_ROWS}."}]

    errors = []

    def problem(number, column, message):
        errors.append({"row": number, "column": column, "message": message})

    for number, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            problem(number, None, "This row could not be read.")
            continue
        for column in spec["required"]:
            value = str(row.get(column) or "").strip()
            if not value:
                problem(number, column, "Required. Please enter a value.")
            elif column == "date":
                if pd.isna(pd.to_datetime(value, format="mixed", errors="coerce")):
                    problem(number, column, "Enter a valid date, like 2026-01-31.")
            elif column in spec["numeric"]:
                try:
                    amount = float(value.replace("₹", "").replace(",", "").strip())
                except ValueError:
                    problem(number, column, "Enter a number, like 2500.")
                    continue
                if amount != amount or amount in (float("inf"), float("-inf")):
                    problem(number, column, "Enter a number, like 2500.")
                elif amount < 0:
                    problem(number, column, "Cannot be negative.")
            elif column in ENUMS and value.title() not in ENUMS[column]:
                problem(number, column, f"Choose one of: {', '.join(ENUMS[column])}.")
        if len(errors) >= 50:  # enough to fix before trying again
            break
    return errors


def clean_rows(kind, rows, log):
    """Cleans an edited table with the same pipeline as an uploaded file.

    Call check_rows first. Returns the cleaned rows (an empty list is allowed
    for the optional tables). Raises IngestError for anything left over.
    """
    if not rows:
        return []
    columns = table_columns(kind)
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(columns)
    for row in rows:
        writer.writerow([str(row.get(column) or "") for column in columns])
    return process_csv(kind, buffer.getvalue().encode("utf-8"), log)