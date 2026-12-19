
import pandas as pd
import numpy as np
from pathlib import Path

project_dir = Path(__file__).resolve().parent.parent

file_path = (
    project_dir / "data" / "processed" / "stock_features.csv"
)

df = pd.read_csv(file_path)

features = [
    "daily_return",
    "return_7d",
    "return_30d",
    "MA_50",
    "MA_200",
    "avg_volume_20d",
    "volume_ratio",
    "high_52w",
    "volatility_30d"
]

print("\n========== FEATURE VALIDATION ==========")

# 1. Dataset dimensions
print("\nDataset shape:", df.shape)

# 2. Company count
print("Companies:", df["Symbol"].nunique())

# 3. Duplicate records
duplicates = df.duplicated(
    subset=["Date", "Symbol"]
).sum()

print("Duplicate records:", duplicates)

# 4. Missing values in calculated features
print("\nMissing feature values:")
print(df[features].isnull().sum())

# 5. Infinite values
infinite_counts = np.isinf(
    df[features].select_dtypes(include="number")
).sum()

print("\nInfinite values:")
print(infinite_counts)

# 6. Verify daily return calculation
df = df.sort_values(
    ["Symbol", "Date"]
).reset_index(drop=True)

df["expected_daily_return"] = (
    df.groupby("Symbol")["Close"].pct_change() * 100
)

difference = (
    df["daily_return"] - df["expected_daily_return"]
).abs()

print(
    "\nMaximum daily return calculation difference:",
    difference.max()
)

# 7. Records per company
print("\nRecords per company:")
print(df.groupby("Symbol").size())

# 8. Final status
print("\n========== VALIDATION SUMMARY ==========")

if duplicates == 0 and difference.dropna().max() < 0.000001:
    print("Basic validation checks passed.")
else:
    print("Please investigate validation failures.")

print("\nValidation completed!")
