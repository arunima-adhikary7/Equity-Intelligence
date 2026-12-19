
import pandas as pd
from pathlib import Path
from sqlalchemy import create_engine, text

# Project paths
project_dir = Path(__file__).resolve().parent.parent

input_file = (
    project_dir / "data" / "processed" / "stock_features.csv"
)

database_dir = project_dir / "database"
database_dir.mkdir(parents=True, exist_ok=True)

database_file = database_dir / "equity.db"

# Create SQLite database connection
engine = create_engine(
    f"sqlite:///{database_file}"
)

# Load feature dataset
df = pd.read_csv(input_file)

df["Date"] = pd.to_datetime(df["Date"])

# Select historical price columns
price_columns = [
    "Date",
    "Symbol",
    "Open",
    "High",
    "Low",
    "Close",
    "Adj Close",
    "Volume",
    "Dividends",
    "Stock Splits"
]

stock_prices = df[price_columns].copy()

# Select financial feature columns
feature_columns = [
    "Date",
    "Symbol",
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

stock_features = df[feature_columns].copy()

# Store tables in SQLite
stock_prices.to_sql(
    "stock_prices",
    engine,
    if_exists="replace",
    index=False
)

stock_features.to_sql(
    "stock_features",
    engine,
    if_exists="replace",
    index=False
)

print("\n========== DATABASE CREATION ==========")

print("Database created at:", database_file)

# Verify database tables
with engine.connect() as connection:

    # Count price records
    price_count = connection.execute(
        text("SELECT COUNT(*) FROM stock_prices")
    ).scalar()

    # Count feature records
    feature_count = connection.execute(
        text("SELECT COUNT(*) FROM stock_features")
    ).scalar()

    print("\nStock price records:", price_count)
    print("Stock feature records:", feature_count)

    # List available companies
    result = connection.execute(
        text("""
            SELECT DISTINCT Symbol
            FROM stock_prices
            ORDER BY Symbol
        """)
    )

    print("\nCompanies in database:")

    for row in result:
        print(row[0])

    sample = pd.read_sql_query(
    """
    SELECT
        p.Date,
        p.Symbol,
        p.Close,
        f.daily_return,
        f.MA_50
    FROM stock_prices AS p
    JOIN stock_features AS f
        ON p.Date = f.Date
        AND p.Symbol = f.Symbol
    WHERE p.Symbol = 'RELIANCE.NS'
    ORDER BY p.Date DESC
    LIMIT 5
    """,
    connection
)


    print("\nLatest Reliance records:")
    print(sample)

print("\nDatabase creation completed successfully!")
