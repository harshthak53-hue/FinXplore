# Data cleaning and Pre-processing
import pandas as pd

#1 format messy column into our model column names
def clean_column_names(raw_data):
    cleaned_data = raw_data.copy()
    cleaned_data.columns = (
        cleaned_data.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )
    return cleaned_data

#2 handle missing values
def clean_missing_values(raw_data):
    cleaned_data = raw_data.copy()
    return cleaned_data.dropna()

#3 handle numeric incorrect values
def clean_numeric_column(raw_data, column):
    cleaned_data = raw_data.copy()
    
    cleaned_data[column] = (
        cleaned_data[column]
        .astype(str)
        .str.replace("₹", "", regex=False)
        .str.replace(",", "", regex=False)
        .str.strip()
        .astype(float)
    )
    return cleaned_data

#4 handle all types of date formats
def clean_dates(raw_data, column):
    cleaned_data = raw_data.copy()

    cleaned_data[column] = pd.to_datetime(
        cleaned_data[column],
        format="mixed",
        errors="coerce" # if cant convert into date-time then convert into mising value
    )
    return cleaned_data

#5 handle duplicate values
def remove_duplicates(raw_data):
    cleaned_data = raw_data.copy()
    
    return cleaned_data.drop_duplicates()

#6 MASTER CLEANING
def clean_data(raw_data):
    cleaned_data = clean_column_names(raw_data)
    cleaned_data = clean_missing_values(cleaned_data)
    if "loan_type" in cleaned_data.columns:
        cleaned_data = clean_numeric_column(cleaned_data, "monthly_emi")
    elif "asset_type" in cleaned_data:
        cleaned_data = clean_numeric_column(cleaned_data, "value")
    else:
        cleaned_data = clean_numeric_column(cleaned_data, "amount")
    cleaned_data = clean_dates(cleaned_data, "date")
    cleaned_data = remove_duplicates(cleaned_data)
    cleaned_data = clean_missing_values(cleaned_data)

    return cleaned_data