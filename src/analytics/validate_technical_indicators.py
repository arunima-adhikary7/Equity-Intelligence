
import pandas as pd

FILE = "data/processed/technical_indicators.csv"

df = pd.read_csv(FILE)

print("\n========== INDICATOR VALIDATION ==========")

# 1. Check RSI range
valid_rsi = df["RSI_14"].dropna()

print("\n1. RSI validation")
print("Minimum RSI:", valid_rsi.min())
print("Maximum RSI:", valid_rsi.max())

assert valid_rsi.between(0, 100).all(), "RSI outside valid range!"

print("RSI range: PASSED")

# 2. Check Bollinger Band relationships
bb = df.dropna(
    subset=["BB_upper", "BB_middle", "BB_lower"]
)

assert (
    (bb["BB_upper"] >= bb["BB_middle"]) &
    (bb["BB_middle"] >= bb["BB_lower"])
).all(), "Invalid Bollinger Band ordering!"

print("\n2. Bollinger Bands: PASSED")

# 3. Check MACD histogram
macd_difference = (
    df["MACD"] - df["MACD_signal"]
)

assert (
    (macd_difference - df["MACD_histogram"]).abs().max()
    < 1e-8
), "MACD histogram mismatch!"

print("\n3. MACD histogram: PASSED")

# 4. Check duplicate records
assert not df.duplicated(["Date", "Symbol"]).any()

print("\n4. Duplicate records: PASSED")

# 5. Check company count
print("\n5. Company count:", df["Symbol"].nunique())

assert df["Symbol"].nunique() == 10

print("\n========== ALL VALIDATIONS PASSED ==========")
