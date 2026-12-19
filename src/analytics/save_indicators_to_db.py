
import pandas as pd
import sqlite3
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parents[2]

CSV_FILE = BASE_DIR / "data" / "processed" / "technical_indicators.csv"
DB_FILE = BASE_DIR / "database" / "equity.db"

TABLE_NAME = "technical_indicators"


def save_indicators():

    print("\n========== DATABASE INTEGRATION ==========")

    # 1. Check input files
    if not CSV_FILE.exists():
        raise FileNotFoundError(f"CSV not found: {CSV_FILE}")

    if not DB_FILE.exists():
        raise FileNotFoundError(f"Database not found: {DB_FILE}")

    # 2. Load technical indicators
    df = pd.read_csv(CSV_FILE)

    df["Date"] = pd.to_datetime(df["Date"])

    print("CSV records:", len(df))
    print("Companies:", df["Symbol"].nunique())

    # 3. Validate data before saving
    required_columns = [
        "Date",
        "Symbol",
        "Close",
        "RSI_14",
        "MACD",
        "MACD_signal",
        "MACD_histogram",
        "BB_middle",
        "BB_upper",
        "BB_lower"
    ]

    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing columns: {missing_columns}"
        )

    if df.duplicated(["Date", "Symbol"]).any():
        raise ValueError("Duplicate Date/Symbol records found!")

    if not df["RSI_14"].dropna().between(0, 100).all():
        raise ValueError("Invalid RSI values found!")

    # 4. Save to SQLite
    connection = sqlite3.connect(DB_FILE)

    try:
        df.to_sql(
            TABLE_NAME,
            connection,
            if_exists="replace",
            index=False
        )

        # 5. Verify saved records
        cursor = connection.cursor()

        cursor.execute(
            f"SELECT COUNT(*) FROM {TABLE_NAME}"
        )

        saved_records = cursor.fetchone()[0]

        cursor.execute(
            f"SELECT COUNT(DISTINCT Symbol) FROM {TABLE_NAME}"
        )

        saved_companies = cursor.fetchone()[0]

        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )

        tables = cursor.fetchall()

        print("\nSaved records:", saved_records)
        print("Saved companies:", saved_companies)

        print("\nDatabase tables:")

        for table in tables:
            print("-", table[0])

        if saved_records != len(df):
            raise RuntimeError("Record count verification failed!")

        if saved_companies != df["Symbol"].nunique():
            raise RuntimeError("Company count verification failed!")

        print("\nTechnical indicators saved successfully!")

    finally:
        connection.close()


if __name__ == "__main__":
    save_indicators()
