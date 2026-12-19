
import pandas as pd
from pathlib import Path

# Project paths
project_dir = Path(__file__).resolve().parent.parent

raw_file = project_dir / "data" / "raw" / "all_stocks.csv"
processed_dir = project_dir / "data" / "processed"

processed_dir.mkdir(parents=True, exist_ok=True)

# Load raw dataset
df = pd.read_csv(raw_file)

print("Original dataset shape:", df.shape)

# 1. Standardize column names
df.columns = df.columns.str.strip()

# 2. Clean company symbols
df["Symbol"] = df["Symbol"].str.strip().str.upper()

# 3. Convert Date into datetime
df["Date"] = (
    pd.to_datetime(df["Date"], errors="coerce", utc=True)
    .dt.tz_convert("Asia/Kolkata")
    .dt.tz_localize(None)
)

# 4. Convert financial columns into numeric values
numeric_columns = [
    "Open", "High", "Low", "Close",
    "Adj Close", "Volume",
    "Dividends", "Stock Splits"
]

for column in numeric_columns:
    df[column] = pd.to_numeric(df[column], errors="coerce")

# 5. Remove rows missing essential values
required_columns = [
    "Date", "Symbol", "Open",
    "High", "Low", "Close", "Volume"
]

before_missing = len(df)
df = df.dropna(subset=required_columns)
missing_removed = before_missing - len(df)

# 6. Remove duplicate company-date records
before_duplicates = len(df)

df = df.drop_duplicates(
    subset=["Date", "Symbol"],
    keep="last"
)

duplicates_removed = before_duplicates - len(df)

# 7. Identify invalid price and volume records
invalid_price = (
    (df["Open"] <= 0) |
    (df["High"] <= 0) |
    (df["Low"] <= 0) |
    (df["Close"] <= 0) |
    (df["High"] < df["Low"]) |
    (df["High"] < df[["Open", "Close"]].max(axis=1)) |
    (df["Low"] > df[["Open", "Close"]].min(axis=1)) |
    (df["Volume"] < 0)
)

invalid_records = df[invalid_price].copy()

# Save invalid records for investigation
invalid_records.to_csv(
    processed_dir / "invalid_records.csv",
    index=False
)

# Keep only valid records
clean_df = df[~invalid_price].copy()

# 8. Sort data by company and date
clean_df = clean_df.sort_values(
    by=["Symbol", "Date"]
).reset_index(drop=True)

# 9. Save cleaned dataset
clean_file = processed_dir / "cleaned_stocks.csv"

clean_df.to_csv(clean_file, index=False)

# 10. Print data quality report
print("\n========== DATA CLEANING REPORT ==========")

print("Original records:", 4960)
print("Records after cleaning:", len(clean_df))
print("Missing essential rows removed:", missing_removed)
print("Duplicate rows removed:", duplicates_removed)
print("Invalid records identified:", len(invalid_records))

print("\nCompanies:", clean_df["Symbol"].nunique())
print("\nRecords per company:")
print(clean_df.groupby("Symbol").size())

print("\nRemaining missing values:")
print(clean_df[required_columns].isnull().sum())

print("\nZero-volume records:", (clean_df["Volume"] == 0).sum())

print("\nCleaned dataset saved at:")
print(clean_file)

print("\nData cleaning completed!")
