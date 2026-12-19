
import yfinance as yf
import pandas as pd
from pathlib import Path

# 10 NSE-listed companies
tickers = [
    "RELIANCE.NS",
    "TCS.NS",
    "INFY.NS",
    "HDFCBANK.NS",
    "ICICIBANK.NS",
    "WIPRO.NS",
    "ITC.NS",
    "TMPV.NS",
    "LT.NS",
    "BHARTIARTL.NS"
]

# Create output directory
project_dir = Path(__file__).resolve().parent.parent
output_dir = project_dir / "data" / "raw"
output_dir.mkdir(parents=True, exist_ok=True)

all_data = []

for ticker in tickers:
    try:
        print(f"\nDownloading {ticker}...")

        df = yf.Ticker(ticker).history(
            period="2y",
            interval="1d",
            auto_adjust=False,
            actions=True
        )

        if df.empty:
            print(f"No data available for {ticker}")
            continue

        df = df.reset_index()
        df["Symbol"] = ticker

        # Save individual company dataset
        filename = ticker.replace(".", "_") + ".csv"
        df.to_csv(output_dir / filename, index=False)

        all_data.append(df)

        print(f"Successfully downloaded {len(df)} records.")

    except Exception as e:
        print(f"Error downloading {ticker}: {e}")

# Combine all company datasets
if all_data:
    combined_df = pd.concat(all_data, ignore_index=True)

    combined_df.to_csv(
        output_dir / "all_stocks.csv",
        index=False
    )

    print("\n================================")
    print("DATA COLLECTION COMPLETED")
    print("================================")
    print("Total records:", len(combined_df))
    print("Companies downloaded:", combined_df["Symbol"].nunique())
    print("Combined dataset:", output_dir / "all_stocks.csv")
    print(combined_df.head())
else:
    print("No stock data was downloaded.")
