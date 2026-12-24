"""Data for the Expense, Income, Assets, Loans and Wealth Scores pages.

All the maths comes from the V1 modules (financial_metrics and analytics).
This file only gathers the numbers and picks the colour for each label.
"""
import math

import pandas as pd

import src.analytics as anl
import src.financial_metrics as fm

TOP_SLICES = 5  # the doughnut shows the biggest 5 slices, the rest become "Others"

# Columns each Supabase table must give us
INCOME_COLS = ["source", "amount"]
EXPENSE_COLS = ["category", "amount", "frequency", "expense_type"]
ASSET_COLS = ["asset_type", "value"]
LIABILITY_COLS = ["loan_type", "outstanding_amount", "monthly_emi"]

# For each page: the tables it needs. The FIRST table is the main one:
# if the user has no rows in it, the page shows its "no data yet" message.
TABLES = {
    "expense": {"expenses": EXPENSE_COLS, "income": INCOME_COLS, "liabilities": LIABILITY_COLS},
    "income": {"income": INCOME_COLS, "liabilities": LIABILITY_COLS},
    "assets": {"assets": ASSET_COLS, "liabilities": LIABILITY_COLS},
    "loans": {"liabilities": LIABILITY_COLS, "assets": ASSET_COLS},
    "wealth": {
        "income": INCOME_COLS,
        "expenses": EXPENSE_COLS,
        "assets": ASSET_COLS,
        "liabilities": LIABILITY_COLS,
    },
}

# Colour of each label: green = healthy, yellow = watch, red = at risk
TONES = {
    "excellent": "green", "good": "green", "healthy": "green", "no debt": "green",
    "low debt": "green", "positive": "green",
    "needs improvement": "yellow", "moderate": "yellow", "neutral": "yellow",
    "poor": "red", "high": "red", "high debt": "red", "very high debt": "red",
    "negative": "red",
    # overall wealth score
    "excellent condition": "green", "good condition": "green",
    "poor condition": "red", "critical": "red",
}


def tone(label):
    return TONES.get(label.lower(), "yellow")


# ---------------------------------------------------------------- helpers
def _frame(rows, columns, numeric):
    """Rows -> DataFrame. Keeps the columns even when there are no rows."""
    df = pd.DataFrame(rows, columns=columns)
    for column in numeric:
        df[column] = pd.to_numeric(df[column])
    return df


def _income(tables):
    return _frame(tables["income"], INCOME_COLS, ["amount"])


def _expenses(tables):
    return _frame(tables["expenses"], EXPENSE_COLS, ["amount"])


def _assets(tables):
    return _frame(tables["assets"], ASSET_COLS, ["value"])


def _liabilities(tables):
    return _frame(tables["liabilities"], LIABILITY_COLS, ["outstanding_amount", "monthly_emi"])


def _finite(value):
    """JSON cannot carry infinity, so an impossible ratio is sent as None."""
    value = float(value)
    return round(value, 4) if math.isfinite(value) else None


def _series(series):
    return {
        "labels": [str(label) for label in series.index],
        "values": [round(float(value), 2) for value in series],
    }


def _slices(share):
    share = share.sort_values(ascending=False)
    if len(share) > TOP_SLICES + 1:
        others = pd.Series({"Others": share.iloc[TOP_SLICES:].sum()})
        share = pd.concat([share.iloc[:TOP_SLICES], others])
    return share


def _inr(value):
    """12345678.5 -> ₹1,23,45,678.5 (Indian digit grouping, real minus sign)."""
    value = float(value)
    sign = "\u2212" if value < 0 else ""
    whole, _, frac = f"{abs(value):.2f}".partition(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        whole = ",".join(([head] if head else []) + parts + [tail])
    frac = frac.rstrip("0")
    return f"{sign}\u20b9{whole}" + (f".{frac}" if frac else "")


def _info(meaning, formula, values):
    """The small pop-up on a card: what it means, the formula, and YOUR numbers.
    The result and the coloured label are taken from the card itself."""
    return {"meaning": meaning, "formula": formula, "values": values}


def _card(label, kind, value, status=None, info=None):
    """kind: money | percent | number | text (the browser formats it).
    A card with a `status` also shows a coloured label next to its title.
    A card with `info` gets the small "i" button."""
    card = {"label": label, "kind": kind, "value": value}
    if status:
        card["status"] = {"label": status, "tone": tone(status)}
    if info:
        card["info"] = info
    return card


def _status_card(label, kind, value, status, info=None):
    return _card(label, kind, _finite(value), status, info)


def _names(names, limit=5):
    names = [str(n) for n in names]
    text = ", ".join(names[:limit])
    return text + (f" and {len(names) - limit} more" if len(names) > limit else "")


def _concentration_info(biggest, total, what):
    return _info(
        f"How much of your {what} sits in your single biggest item.",
        "Biggest item \u00f7 Total \u00d7 100",
        f"{_inr(biggest)} \u00f7 {_inr(total)} \u00d7 100",
    )


def _emi_burden_card(income, liabilities):
    ratio, status = anl.emi_burden_health(income, liabilities)
    info = _info(
        "How much of your income goes to loan EMIs every month.",
        "Monthly EMI \u00f7 Total income \u00d7 100",
        f"{_inr(fm.total_monthly_emi(liabilities))} \u00f7 {_inr(fm.total_income(income))} \u00d7 100",
    )
    return _status_card("EMI burden", "percent", ratio, status, info)


def _savings_card(income, expenses, liabilities):
    """Savings health needs income. Without it the card stays blank."""
    if fm.total_income(income) <= 0:
        return _card("Savings health", "text", "-")
    rate, status = anl.savings_health(income, expenses, liabilities)
    info = _info(
        "The share of your income you keep after expenses and EMIs.",
        "(Income \u2212 Monthly expenses \u2212 Monthly EMI) \u00f7 Income \u00d7 100",
        f"({_inr(fm.total_income(income))} \u2212 {_inr(fm.total_monthly_expenses(expenses))}"
        f" \u2212 {_inr(fm.total_monthly_emi(liabilities))}) \u00f7 {_inr(fm.total_income(income))} \u00d7 100",
    )
    return _status_card("Savings health", "percent", rate, status, info)


def _debt_card(assets, liabilities):
    ratio, status = anl.debt_position(assets, liabilities)
    info = _info(
        "How big your debt is compared with what you own.",
        "Total debt \u00f7 Total assets \u00d7 100",
        f"{_inr(fm.total_loan_amount(liabilities))} \u00f7 {_inr(fm.total_assets(assets))} \u00d7 100",
    )
    return _status_card("Debt position", "percent", ratio, status, info)


def _net_worth_card(assets, liabilities):
    worth, status = anl.net_worth_position(assets, liabilities)
    info = _info(
        "What you would own after paying off every loan.",
        "Total assets \u2212 Total debt",
        f"{_inr(fm.total_assets(assets))} \u2212 {_inr(fm.total_loan_amount(liabilities))}",
    )
    return _status_card("Net worth", "money", worth, status, info)


def _report(total, cards, by_group, share):
    return {
        "empty": False,
        "total": round(float(total), 2),
        "cards": cards,
        "bars": _series(by_group.sort_values(ascending=False)),
        "distribution": _series(_slices(share)),
    }


# ---------------------------------------------------------------- pages
def _expense_page(tables):
    expenses = _expenses(tables)
    total = fm.total_monthly_expenses(expenses)
    if total <= 0:
        return {"empty": True}
    income = _income(tables)
    liabilities = _liabilities(tables)

    by_category = anl.expense_by_category(expenses).sort_values(ascending=False)
    by_type = anl.expense_by_type(expenses).sort_values(ascending=False)
    share = anl.expense_percentage_by_category(expenses)
    top_name = share.idxmax()
    by_freq = expenses.groupby("frequency")["amount"].sum()
    daily, weekly, monthly = (float(by_freq.get(f, 0)) for f in ("Daily", "Weekly", "Monthly"))
    cards = [
        _card("Total monthly expense", "money", total, info=_info(
            "Every expense converted to a one-month amount.",
            "Daily \u00d7 30 + Weekly \u00d7 4.33 + Monthly \u00d7 1",
            f"{_inr(daily)} \u00d7 30 + {_inr(weekly)} \u00d7 4.33 + {_inr(monthly)} \u00d7 1",
        )),
        _card("Expense categories", "number", len(by_category), info=_info(
            "How many different kinds of expense you have.",
            "Count of different categories",
            _names(by_category.index),
        )),
        _card(f"Concentration ({top_name})", "percent", share.max(),
              info=_concentration_info(by_category.max(), total, "monthly spending")),
        _savings_card(income, expenses, liabilities),
    ]
    return {
        "empty": False,
        "total": round(total, 2),
        "cards": cards,
        "by_category": _series(by_category),
        "by_type": _series(by_type),
        "distribution": _series(_slices(share)),
    }


def _income_page(tables):
    income = _income(tables)
    total = fm.total_income(income)
    if total <= 0:
        return {"empty": True}
    top_source, _ = anl.highest_income_source(income)
    top_name, top_pct = anl.income_concentration(income)
    by_source = anl.income_by_source(income)
    cards = [
        _card("Total income", "money", total, info=_info(
            "All the income you have added.",
            "Sum of all your income rows",
            f"{len(income)} row{'' if len(income) == 1 else 's'} add up to {_inr(total)}",
        )),
        _card("Highest source", "text", top_source, info=_info(
            "The income source that brings in the most.",
            "Source with the largest total",
            f"{top_source}: {_inr(by_source.max())}",
        )),
        _emi_burden_card(income, _liabilities(tables)),
        _card(f"Concentration ({top_name})", "percent", top_pct,
              info=_concentration_info(by_source.max(), total, "income")),
    ]
    return _report(
        total, cards, anl.income_by_source(income), anl.income_prcentage_by_source(income)
    )


def _assets_page(tables):
    assets = _assets(tables)
    total = fm.total_assets(assets)
    if total <= 0:
        return {"empty": True}
    top_type, _ = anl.highest_asset_type(assets)
    by_type = anl.asset_by_type(assets)
    cards = [
        _card("Total assets", "money", total, info=_info(
            "The current value of everything you own.",
            "Sum of all your asset values",
            f"{len(assets)} row{'' if len(assets) == 1 else 's'} add up to {_inr(total)}",
        )),
        _card("Highest asset type", "text", top_type, info=_info(
            "The kind of asset worth the most.",
            "Asset type with the largest total",
            f"{top_type}: {_inr(by_type.max())}",
        )),
        _net_worth_card(assets, _liabilities(tables)),
        _card(f"Concentration ({top_type})", "percent", anl.asset_concentration(assets),
              info=_concentration_info(by_type.max(), total, "assets")),
    ]
    return _report(
        total, cards, anl.asset_by_type(assets), anl.asset_percentage_by_type(assets)
    )


def _loans_page(tables):
    liabilities = _liabilities(tables)
    total = fm.total_loan_amount(liabilities)
    if total <= 0:
        return {"empty": True}
    top_type, _ = anl.highest_debt_type(liabilities)
    by_type = anl.loan_by_type(liabilities)
    cards = [
        _card("Outstanding debt", "money", total, info=_info(
            "How much you still owe on all loans.",
            "Sum of all outstanding amounts",
            f"{len(liabilities)} loan{'' if len(liabilities) == 1 else 's'} add up to {_inr(total)}",
        )),
        _card("Monthly EMI", "money", fm.total_monthly_emi(liabilities), info=_info(
            "What you pay towards loans every month.",
            "Sum of all monthly EMIs",
            f"{len(liabilities)} loan{'' if len(liabilities) == 1 else 's'} add up to "
            f"{_inr(fm.total_monthly_emi(liabilities))}",
        )),
        _debt_card(_assets(tables), liabilities),
        _card("Highest debt type", "text", top_type, info=_info(
            "The kind of loan you owe the most on.",
            "Loan type with the largest total",
            f"{top_type}: {_inr(by_type.max())}",
        )),
    ]
    return _report(
        total, cards, anl.loan_by_type(liabilities), anl.loan_percentage_by_type(liabilities)
    )


def _wealth_page(tables):
    income = _income(tables)
    if fm.total_income(income) <= 0:  # every ratio on this page divides by income
        return {"empty": True}
    expenses, assets, liabilities = _expenses(tables), _assets(tables), _liabilities(tables)

    savings_rate, savings_label = anl.savings_health(income, expenses, liabilities)
    emi_ratio, emi_label = anl.emi_burden_health(income, liabilities)
    debt_ratio, debt_label = anl.debt_position(assets, liabilities)
    worth, worth_label = anl.net_worth_position(assets, liabilities)
    score, overall = anl.financial_health_score(income, expenses, assets, liabilities)
    parts = anl.health_score_parts(income, expenses, assets, liabilities)

    def row(key, value, label):
        return {"key": key, "value": _finite(value), "label": label, "tone": tone(label)}

    def part(name, key, maximum):
        label, points = parts[key]
        return {"name": name, "label": label, "points": points, "max": maximum, "tone": tone(label)}

    return {
        "empty": False,
        "numbers": [
            {"label": "Total income", "kind": "money", "value": fm.total_income(income)},
            {"label": "Monthly expenses", "kind": "money", "value": fm.total_monthly_expenses(expenses)},
            {"label": "Monthly EMI", "kind": "money", "value": fm.total_monthly_emi(liabilities)},
            {"label": "Monthly cash flow", "kind": "money",
             "value": fm.total_monthly_cash_flow(income, expenses, liabilities)},
            {"label": "Total assets", "kind": "money", "value": fm.total_assets(assets)},
            {"label": "Total debt", "kind": "money", "value": fm.total_loan_amount(liabilities)},
            {"label": "Net worth", "kind": "money", "value": worth},
            {"label": "Savings rate", "kind": "percent", "value": savings_rate},
        ],
        "status": [
            row("savings", savings_rate, savings_label),
            row("emi", emi_ratio, emi_label),
            row("debt", debt_ratio, debt_label),
            row("net_worth", worth, worth_label),
        ],
        "score": {"value": score, "label": overall, "tone": tone(overall)},
        "parts": [
            part("Savings health", "savings", 40),
            part("Debt position", "debt", 40),
            part("Net worth", "net_worth", 20),
        ],
    }


BUILDERS = {
    "expense": _expense_page,
    "income": _income_page,
    "assets": _assets_page,
    "loans": _loans_page,
    "wealth": _wealth_page,
}


def build_report(kind, tables):
    """`tables` maps each table name in TABLES[kind] to a list of row dicts."""
    first = next(iter(TABLES[kind]))
    if not tables.get(first):
        return {"empty": True}
    return BUILDERS[kind](tables)