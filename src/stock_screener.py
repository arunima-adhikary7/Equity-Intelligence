
import pandas as pd
from pathlib import Path
from sqlalchemy import create_engine

# Database connection
project_dir = Path(__file__).resolve().parent.parent
database_file = project_dir / "database" / "equity.db"

engine = create_engine(f"sqlite:///{database_file}")


def run_stock_screener():

    query = """
    SELECT
        p.Date,
        p.Symbol,
        p.Close,
        f.daily_return,
        f.return_30d,
        f.MA_50,
        f.MA_200,
        f.volume_ratio,
        f.high_52w
    FROM stock_prices AS p
    JOIN stock_features AS f
        ON p.Date = f.Date
        AND p.Symbol = f.Symbol
    WHERE p.Date = (
        SELECT MAX(Date)
        FROM stock_prices AS latest
        WHERE latest.Symbol = p.Symbol
    )
    """

    df = pd.read_sql_query(query, engine)
        # Calculate distance from 52-week high
    df["distance_from_52w_high"] = (
        (df["Close"] - df["high_52w"])
        / df["high_52w"]
    ) * 100

    # Identify stocks trading within 5% of their 52-week high
    df["near_52w_high"] = df["distance_from_52w_high"] >= -5

    # Check individual screening conditions
    df["positive_daily_return"] = df["daily_return"] > 0

    df["strong_30d_return"] = df["return_30d"] > 5

    df["high_volume"] = df["volume_ratio"] > 1.5

    df["bullish_ma_trend"] = df["MA_50"] > df["MA_200"]

    # Calculate score out of 4
    conditions = [
        "positive_daily_return",
        "strong_30d_return",
        "high_volume",
        "bullish_ma_trend"
    ]

    df["screening_score"] = df[conditions].sum(axis=1)

    # Strict screening: all four conditions must pass
    df["qualified"] = df["screening_score"] == 4

    # Sort by score, highest first
    df = df.sort_values(
        by=["screening_score", "return_30d"],
        ascending=[False, False]
    )

    # Display report
    display_columns = [
    "Symbol",
    "Close",
    "daily_return",
    "return_30d",
    "volume_ratio",
    "distance_from_52w_high",
    "near_52w_high",
    "positive_daily_return",
    "strong_30d_return",
    "high_volume",
    "bullish_ma_trend",
    "screening_score",
    "qualified"
]
    print("\n========== EQUITY SCREENING REPORT ==========")

    print(df[display_columns].to_string(index=False))

    print("\n========== SCREENING SUMMARY ==========")

    print("Companies analyzed:", len(df))
    print("Companies passing all conditions:", df["qualified"].sum())

    print("\nCompanies by screening score:")

    print(df["screening_score"].value_counts().sort_index(ascending=False))


if __name__ == "__main__":
    run_stock_screener()
