
import pandas as pd
import os

BASE_DIR = "data/raw/fundamentals"

FILES = {
    "Annual Financials": "annual_financials.csv",
    "Quarterly Financials": "quarterly_financials.csv",
    "Company Fundamentals": "company_fundamentals.csv"
}

EXPECTED_COMPANIES = 10


def validate_file(name, filename):

    path = os.path.join(BASE_DIR, filename)

    print("\n" + "=" * 55)
    print(f"VALIDATING: {name}")
    print("=" * 55)

    df = pd.read_csv(path)

    print(f"Rows: {len(df)}")
    print(f"Columns: {len(df.columns)}")
    print(f"Column names: {list(df.columns)}")

    if "Symbol" in df.columns:
        print(f"Unique companies: {df['Symbol'].nunique()}")
        print(f"Company count check: "
              f"{'PASSED' if df['Symbol'].nunique() == EXPECTED_COMPANIES else 'CHECK REQUIRED'}")

    missing = df.isnull().sum()

    print("\nMissing values:")
    print(missing[missing > 0] if missing.any() else "No missing values")

    if "Symbol" in df.columns and "Period" in df.columns:
        if "Metric" in df.columns and "Statement" in df.columns:
            duplicate_columns = [
                "Symbol", "Statement", "Period", "Metric"
            ]
            duplicates = df.duplicated(subset=duplicate_columns).sum()

            print(f"\nDuplicate financial records: {duplicates}")

        elif "Retrieved_At" in df.columns:
            duplicates = df["Symbol"].duplicated().sum()
            print(f"\nDuplicate company records: {duplicates}")

    if "Period" in df.columns:
        dates = pd.to_datetime(df["Period"], errors="coerce")

        print(f"\nEarliest period: {dates.min()}")
        print(f"Latest period: {dates.max()}")
        print(f"Invalid period values: {dates.isna().sum()}")

    if "Metric" in df.columns:
        print("\nTop 15 available financial metrics:")
        print(df["Metric"].value_counts().head(15))

    print("\nValidation completed.")


def main():

    for name, filename in FILES.items():
        validate_file(name, filename)


if __name__ == "__main__":
    main()
