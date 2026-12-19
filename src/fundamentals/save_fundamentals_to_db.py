
import sqlite3
from pathlib import Path

import pandas as pd

# ==================================================
# CONFIGURATION
# ==================================================

ROOT_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    ROOT_DIR
    / "data"
    / "processed"
    / "fundamentals"
    / "annual_fundamental_metrics.csv"
)

DATABASE_FILE = ROOT_DIR / "database" / "equity.db"

TABLE_NAME = "fundamental_metrics"


# ==================================================
# LOAD PROCESSED FUNDAMENTAL DATA
# ==================================================

def load_fundamental_data():

    print("\n========== FUNDAMENTAL DATABASE UPDATE ==========")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Fundamental CSV not found: {INPUT_FILE}"
        )

    df = pd.read_csv(INPUT_FILE)

    print("\nCSV loaded successfully")
    print("Records:", len(df))
    print("Companies:", df["Symbol"].nunique())
    print("Columns:", len(df.columns))

    required_columns = [
        "Symbol",
        "Period",
        "Revenue",
        "Net_Income_Continuing",
        "Financial_Currency",
        "Normalized_Currency",
    ]

    missing = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    if df.duplicated(subset=["Symbol", "Period"]).any():
        raise ValueError(
            "Duplicate company-period records found."
        )

    return df


# ==================================================
# SAVE TO SQLITE
# ==================================================

def save_to_database(df):

    DATABASE_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with sqlite3.connect(DATABASE_FILE) as conn:

        # Replace only the fundamental_metrics table.
        # Existing stock tables remain untouched.

        df.to_sql(
            TABLE_NAME,
            conn,
            if_exists="replace",
            index=False
        )

        conn.execute(
            """
            CREATE INDEX idx_fundamental_symbol_period
            ON fundamental_metrics (Symbol, Period)
            """
        )

        conn.commit()

        # Verify saved records

        saved_count = conn.execute(
            "SELECT COUNT(*) FROM fundamental_metrics"
        ).fetchone()[0]

        company_count = conn.execute(
            "SELECT COUNT(DISTINCT Symbol) FROM fundamental_metrics"
        ).fetchone()[0]

        print("\nDATABASE UPDATE SUCCESSFUL")
        print("Database:", DATABASE_FILE)
        print("Table:", TABLE_NAME)
        print("Saved records:", saved_count)
        print("Companies:", company_count)

        if saved_count != len(df):
            raise RuntimeError(
                "Database record count does not match CSV."
            )

        if company_count != df["Symbol"].nunique():
            raise RuntimeError(
                "Company count verification failed."
            )


# ==================================================
# MAIN
# ==================================================

if __name__ == "__main__":

    fundamental_df = load_fundamental_data()

    save_to_database(fundamental_df)

    print("\nFundamental data integration completed.")
