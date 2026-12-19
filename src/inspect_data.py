
import pandas as pd
from pathlib import Path

# Locate the combined dataset
project_dir = Path(__file__).resolve().parent.parent
file_path = project_dir / "data" / "raw" / "all_stocks.csv"

# Load dataset
df = pd.read_csv(file_path)

# 1. Display first 5 rows
print("\n--- FIRST 5 ROWS ---")
print(df.head())

# 2. Dataset dimensions
print("\n--- DATASET SHAPE ---")
print(df.shape)

# 3. Column names
print("\n--- COLUMNS ---")
print(df.columns.tolist())

# 4. Data types
print("\n--- DATA TYPES ---")
print(df.dtypes)

# 5. Missing values
print("\n--- MISSING VALUES ---")
print(df.isnull().sum())

# 6. Number of companies
print("\n--- COMPANIES ---")
print(df["Symbol"].unique())

# 7. Statistical summary
print("\n--- STATISTICAL SUMMARY ---")
print(df.describe())

# 8. Records per company
print("\n--- RECORDS PER COMPANY ---")
print(df.groupby("Symbol").size())
