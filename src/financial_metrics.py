import pandas as pd

#1-5 some total functions
def total_income(income):
    return float(income['amount'].sum())

def total_expenses(expenses):
    return float(expenses['amount'].sum())

def total_assets(assets):
    return float(assets['value'].sum())

def total_loan_amount(liabilities):
    return float(liabilities['outstanding_amount'].sum())

def total_monthly_emi(liabilities):
    return float(liabilities['monthly_emi'].sum())

#6 calculate and add monthly expenpense column to DataFrame 

def monthly_expenses_column(expenses):
    multipliers = {
        "Daily": 30,
        "Weekly": 4.33,
        "Monthly": 1
    }
    mp = expenses["frequency"].map(multipliers)
    monthly_expenses = expenses.copy()

    monthly_expenses["monthly_expenses"] = (
        monthly_expenses["amount"] * mp
    )
    return monthly_expenses

#7 total amount of monthly expenses
def total_monthly_expenses(expenses):
    t_exp = monthly_expenses_column(expenses)
    return float(t_exp['monthly_expenses'].sum())

#8 cash flow - monthly
def total_monthly_cash_flow(income, expenses, liabilities):
    cash_flow = total_income(income) - total_monthly_expenses(expenses) - total_monthly_emi(liabilities)
    return cash_flow

#9 savings rate - monthly
def monthly_savings_rate(income, expenses, liabilities):
    savings_rate = (total_monthly_cash_flow(income, expenses, liabilities) / total_income(income)) * 100
    return savings_rate

#10 net worth
def net_worth(assets, liabilities):
    net_worth = total_assets(assets) - total_loan_amount(liabilities)
    return net_worth

#11 FIXED - Monthly total of Expenses
def total_monthly_fixed_expenses(expenses):
    tm_fix = monthly_expenses_column(expenses[expenses['expense_type'] == "Fixed"])
    return float(tm_fix['monthly_expenses'].sum())

#12 VARIABLE - Monthly total of expenses
def total_monthly_variable_expenses(expenses):
    tm_var = monthly_expenses_column(expenses[expenses['expense_type'] == "Variable"])
    return float(tm_var['monthly_expenses'].sum())