import pandas as pd
import src.financial_metrics as fm

# EXPENSES 
#1 
def expense_by_category(expenses):
    m_exp = fm.monthly_expenses_column(expenses)
    return m_exp.groupby('category')['monthly_expenses'].sum()

#2
def expense_by_type(expenses):
    m_exp = fm.monthly_expenses_column(expenses)
    return m_exp.groupby('expense_type')['monthly_expenses'].sum()

#3
def expense_percentage_by_category(expenses):
    m_exp = fm.monthly_expenses_column(expenses).groupby('category')['monthly_expenses'].sum()
    return m_exp/fm.total_monthly_expenses(expenses)*100

#4
def highest_expense_category(expenses):
    category = expense_by_category(expenses).idxmax()
    amt = expense_by_category(expenses).max()
    return category, amt

# INCOME
#5
def income_by_source(income):
    return income.groupby("source")['amount'].sum()

#6
def income_prcentage_by_source(income):
    return income_by_source(income)/fm.total_income(income)*100

#7
def highest_income_source(income):
    category = income_by_source(income).idxmax()
    amt = income_by_source(income).max()
    return category, amt

#8
def income_source_count(income):
    return len(income['source'].unique())

#9
def income_concentration(income): #percentage of large amt of income source
    value = income_prcentage_by_source(income).max()
    category = income_prcentage_by_source(income).idxmax()
    return category, value

# ASSETS
#10
def asset_by_type(assets):
    return assets.groupby("asset_type")['value'].sum()

#11
def asset_percentage_by_type(assets):
    return asset_by_type(assets)/fm.total_assets(assets)*100

#1
def highest_asset_type(assets):
    category = asset_by_type(assets).idxmax()
    amt = asset_by_type(assets).max()
    return category, amt

#13
def asset_type_count(assets):
    return len(assets['asset_type'].unique())

#14
def asset_concentration(assets):
    return asset_percentage_by_type(assets).max()

# LIABILITY
#15
def loan_by_type(liabilities):
    return liabilities.groupby("loan_type")['outstanding_amount'].sum()

#16
def loan_percentage_by_type(liabilities):
    return loan_by_type(liabilities)/fm.total_loan_amount(liabilities)*100

#17
def highest_debt_type(liabilities):
    name = loan_by_type(liabilities).idxmax()
    amt = loan_by_type(liabilities).max()
    return name, amt

# CROSS DOMAIN ANALYTICS
#18
def emi_to_income_ratio(liabilities, income):
    return fm.total_monthly_emi(liabilities)/fm.total_income(income)*100

#19
def debt_to_asset_ratio(liabilities, assets):
    debt = fm.total_loan_amount(liabilities)
    owned = fm.total_assets(assets)
    if owned == 0:  # nothing to divide by: no debt is 0%, any debt is unlimited
        return 0.0 if debt == 0 else float("inf")
    return debt/owned*100

#20
def net_worth_position(assets, liabilities):
    net_worth = fm.net_worth(assets, liabilities)
    if net_worth > 0:
        status = "Positive"
    elif net_worth <0:
        status = "Negative"
    else:
        status = "Neutral"
        
    return net_worth, status

#21
def savings_health(income, expenses, liabilities):
    savings_rate = fm.monthly_savings_rate(income, expenses, liabilities)
    if savings_rate >= 30:
        status = "Excellent"
    elif savings_rate >= 20:
        status = "Good"
    elif savings_rate >= 10:
        status = "Needs Improvement"
    else:
        status = "Poor"

    return savings_rate, status

#22
def emi_burden_health(income, liabilities):
    ratio = emi_to_income_ratio(liabilities, income)
    if ratio <= 20:
        status = "Healthy"
    elif ratio <= 35:
        status = "Moderate"
    else:
        status = "High"

    return ratio, status

#23
def debt_position(assets, liabilities):
    ratio = debt_to_asset_ratio(liabilities, assets)
    if ratio == 0:
        status = "No Debt"
    elif ratio < 30:
        status = "Low Debt"
    elif ratio <= 50:
        status = "Moderate"
    elif ratio <= 100:
        status = "High Debt"
    else:
        status = "Very High Debt"

    return ratio, status

#24 SPECIAL FEATURE
# Points for each label (the info panel on the Wealth Scores page explains these)
SAVINGS_POINTS = {"Excellent": 40, "Good": 30, "Needs Improvement": 20, "Poor": 10}
DEBT_POINTS = {"No Debt": 40, "Low Debt": 30, "Moderate": 20, "High Debt": 10, "Very High Debt": 5}
NET_WORTH_POINTS = {"Positive": 20, "Neutral": 10, "Negative": 5}


def health_score_parts(income, expenses, assets, liabilities):
    """The three labels and the points each one earns."""
    savings_label = savings_health(income, expenses, liabilities)[1]
    debt_label = debt_position(assets, liabilities)[1]
    worth_label = net_worth_position(assets, liabilities)[1]
    return {
        "savings": (savings_label, SAVINGS_POINTS[savings_label]),
        "debt": (debt_label, DEBT_POINTS[debt_label]),
        "net_worth": (worth_label, NET_WORTH_POINTS[worth_label]),
    }


def score_status(score):
    if score >= 80:
        return "Excellent condition"
    if score >= 60:
        return "Good condition"
    if score >= 40:
        return "Needs improvement"
    if score >= 20:
        return "Poor condition"
    return "Critical"


def financial_health_score(income, expenses, assets, liabilities):
    parts = health_score_parts(income, expenses, assets, liabilities)
    final_score = float(sum(points for _, points in parts.values()))
    return final_score, score_status(final_score)