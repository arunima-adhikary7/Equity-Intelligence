
import pandas as pd
from pathlib import Path

# Project paths
project_dir = Path(__file__).resolve().parent.parent

input_file = project_dir / "data" / "processed" / "cleaned_stocks.csv"

output_dir = project_dir / "data" / "processed"
output_file = output_dir / "stock_features.csv"

# Load cleaned dataset
df = pd.read_csv(input_file)

# Convert Date
df["Date"] = pd.to_datetime(df["Date"])

# Sort data company-wise
df = df.sort_values(
    by=["Symbol", "Date"]
).reset_index(drop=True)

# Calculate features separately for each company
def calculate_features(group):

    group = group.copy()

    # 1. Daily percentage return
    group["daily_return"] = (
        group["Close"].pct_change() * 100
    )

    # 2. 7-day return
    group["return_7d"] = (
        group["Close"].pct_change(7) * 100
    )

    # 3. 30-day return
    group["return_30d"] = (
        group["Close"].pct_change(30) * 100
    )

    # 4. Moving averages
    group["MA_50"] = (
        group["Close"].rolling(window=50).mean()
    )

    group["MA_200"] = (
        group["Close"].rolling(window=200).mean()
    )

    # 5. Previous 20-session average volume
    group["avg_volume_20d"] = (
        group["Volume"]
        .shift(1)
        .rolling(window=20)
        .mean()
    )

    # 6. Volume ratio
    group["volume_ratio"] = (
        group["Volume"] / group["avg_volume_20d"]
    )

    # 7. Rolling 252-session high
    group["high_52w"] = (
        group["High"]
        .rolling(window=252, min_periods=252)
        .max()
    )

    # 8. Rolling 30-session volatility
    group["volatility_30d"] = (
        group["daily_return"]
        .rolling(window=30)
        .std()
        * (252 ** 0.5)
    )

    return group


# Apply calculations independently to each stock
# Apply calculations independently to each company
results = []

for symbol, group in df.groupby("Symbol"):

    print(f"Calculating features for {symbol}...")

    featured_group = calculate_features(group)

    results.append(featured_group)

# Combine all companies into one DataFrame
df = pd.concat(results, ignore_index=True)

# Save feature dataset
df.to_csv(output_file, index=False)

print("\n========== FEATURE ENGINEERING REPORT ==========")

print("Total records:", len(df))
print("Companies:", df["Symbol"].nunique())

print("\nNew financial features:")
print([
    "daily_return",
    "return_7d",
    "return_30d",
    "MA_50",
    "MA_200",
    "avg_volume_20d",
    "volume_ratio",
    "high_52w",
    "volatility_30d"
])

print("\nSample feature data:")
print(
    df[
        [
            "Date",
            "Symbol",
            "Close",
            "daily_return",
            "return_30d",
            "MA_50",
            "MA_200",
            "volume_ratio",
            "volatility_30d"
        ]
    ].tail(10)
)

print("\nFeature dataset saved at:")
print(output_file)

print("\nFeature engineering completed!")
