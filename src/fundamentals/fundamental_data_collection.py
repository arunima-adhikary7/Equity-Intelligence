
import os
import time
import pandas as pd
import yfinance as yf
from datetime import datetime

# ==================================================
# CONFIGURATION
# ==================================================

TICKERS = [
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

OUTPUT_DIR = "data/raw/fundamentals"

os.makedirs(OUTPUT_DIR, exist_ok=True)

# Financial metrics to collect from Yahoo Finance
INFO_FIELDS = [
    "longName",
    "sector",
    "industry",
    "marketCap",
    "trailingPE",
    "forwardPE",
    "priceToBook",
    "trailingEps",
    "bookValue",
    "returnOnEquity",
    "returnOnAssets",
    "debtToEquity",
    "revenueGrowth",
    "earningsGrowth",
    "profitMargins",
    "operatingMargins",
    "grossMargins",
    "dividendYield",
    "currency",
    "financialCurrency"
]

# ==================================================
# COLLECT FINANCIAL STATEMENTS
# ==================================================

def collect_statement(ticker, statement_name, statement_type, errors):
    """
    Collect annual or quarterly financial statement data.
    Convert Yahoo Finance's wide format into long format.
    """

    try:
        statement = getattr(ticker, statement_name)

        if statement is None or statement.empty:
            print(f"  No data: {statement_name}")
            return []

        records = []

        for period_date in statement.columns:
            for metric in statement.index:
                value = statement.loc[metric, period_date]

                if pd.isna(value):
                    continue

                records.append({
                    "Symbol": ticker.ticker,
                    "Statement": statement_type,
                    "Period": pd.Timestamp(period_date).date(),
                    "Metric": str(metric),
                    "Value": float(value)
                })

        print(f"  {statement_type}: {len(records)} records")
        return records

    except Exception as error:
        message = f"{ticker.ticker} | {statement_type} | {error}"
        print(f"  Collection failed: {message}")
        errors.append(message)
        return []


# ==================================================
# COLLECT COMPANY INFORMATION
# ==================================================

def collect_company_info(ticker, errors):
    try:
        info = ticker.info or {}

        record = {
            "Symbol": ticker.ticker,
            "Retrieved_At": datetime.now().isoformat(timespec="seconds")
        }

        for field in INFO_FIELDS:
            record[field] = info.get(field)

        available = sum(
            record.get(field) is not None
            for field in INFO_FIELDS
        )

        print(f"  Company information: {available}/{len(INFO_FIELDS)} fields")
        return record

    except Exception as error:
        message = f"{ticker.ticker} | Company information | {error}"
        print(f"  Information collection failed: {message}")
        errors.append(message)
        return None


# ==================================================
# MAIN PIPELINE
# ==================================================

def main():

    print("\n======================================")
    print(" FUNDAMENTAL DATA COLLECTION")
    print("======================================")

    annual_records = []
    quarterly_records = []
    company_records = []
    errors = []

    for symbol in TICKERS:

        print(f"\nProcessing {symbol}...")

        try:
            stock = yf.Ticker(symbol)

            # Annual financial statements
            for attribute, label in [
                ("income_stmt", "income_statement"),
                ("balance_sheet", "balance_sheet"),
                ("cashflow", "cash_flow")
            ]:
                annual_records.extend(
                    collect_statement(stock, attribute, label, errors)
                )

            # Quarterly financial statements
            for attribute, label in [
                ("quarterly_income_stmt", "income_statement"),
                ("quarterly_balance_sheet", "balance_sheet"),
                ("quarterly_cashflow", "cash_flow")
            ]:
                quarterly_records.extend(
                    collect_statement(stock, attribute, label, errors)
                )

            # Company-level financial metrics
            company_info = collect_company_info(stock, errors)

            if company_info:
                company_records.append(company_info)

            # Small delay between companies
            time.sleep(1)

        except Exception as error:
            message = f"{symbol} | General error | {error}"
            print(f"  ERROR: {message}")
            errors.append(message)

    # ==================================================
    # SAVE DATA
    # ==================================================

    annual_df = pd.DataFrame(annual_records)
    quarterly_df = pd.DataFrame(quarterly_records)
    company_df = pd.DataFrame(company_records)

    annual_path = os.path.join(
        OUTPUT_DIR, "annual_financials.csv"
    )

    quarterly_path = os.path.join(
        OUTPUT_DIR, "quarterly_financials.csv"
    )

    company_path = os.path.join(
        OUTPUT_DIR, "company_fundamentals.csv"
    )

    errors_path = os.path.join(
        OUTPUT_DIR, "collection_errors.txt"
    )

    annual_df.to_csv(annual_path, index=False)
    quarterly_df.to_csv(quarterly_path, index=False)
    company_df.to_csv(company_path, index=False)

    with open(errors_path, "w", encoding="utf-8") as file:
        file.write("\n".join(errors))

    # ==================================================
    # SUMMARY
    # ==================================================

    print("\n======================================")
    print(" COLLECTION SUMMARY")
    print("======================================")

    print(f"Companies processed: {len(TICKERS)}")
    print(f"Annual records: {len(annual_df)}")
    print(f"Quarterly records: {len(quarterly_df)}")
    print(f"Company information records: {len(company_df)}")
    print(f"Collection errors: {len(errors)}")

    print("\nSaved files:")
    print(annual_path)
    print(quarterly_path)
    print(company_path)
    print(errors_path)

    print("\nFundamental data collection finished.")


if __name__ == "__main__":
    main()
