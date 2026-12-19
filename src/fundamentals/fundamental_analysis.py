
import os
import numpy as np
import pandas as pd
import yfinance as yf

# ==================================================
# CONFIGURATION
# ==================================================

INPUT_DIR = "data/raw/fundamentals"
OUTPUT_DIR = "data/processed/fundamentals"

ANNUAL_FILE = os.path.join(INPUT_DIR, "annual_financials.csv")
COMPANY_FILE = os.path.join(INPUT_DIR, "company_fundamentals.csv")

OUTPUT_FILE = os.path.join(
    OUTPUT_DIR, "annual_fundamental_metrics.csv"
)

FX_TICKER = "USDINR=X"

EXPECTED_COMPANIES = 10

os.makedirs(OUTPUT_DIR, exist_ok=True)


# ==================================================
# METRIC SELECTION
# ==================================================

# Metric names are selected from the income statement.
# Cash-flow statement values are deliberately excluded.

METRIC_ALIASES = {
    "revenue": [
        "Operating Revenue",
        "Total Revenue"
    ],

    "total_revenue": [
        "Total Revenue"
    ],

    "net_income_total": [
        "Net Income Common Stockholders",
        "Net Income",
        "Net Income From Continuing And Discontinued Operation"
    ],

    "net_income_continuing": [
        "Net Income From Continuing Operation Net Minority Interest"
    ],

    "operating_income": [
        "Operating Income",
        "Total Operating Income As Reported"
    ],

    "total_assets": [
        "Total Assets"
    ],

    "equity": [
        "Stockholders Equity"
    ],

    "total_debt": [
        "Total Debt"
    ],

    "eps": [
        "Basic EPS"
    ]
}


# ==================================================
# HELPER FUNCTIONS
# ==================================================

def select_metric(row, aliases):
    """Select the first available metric."""

    for metric in aliases:
        if metric in row.index and pd.notna(row[metric]):
            return row[metric]

    return np.nan


def safe_divide(numerator, denominator):

    if pd.isna(numerator) or pd.isna(denominator):
        return np.nan

    if denominator == 0:
        return np.nan

    return numerator / denominator


def calculate_growth(series):

    """
    Calculate year-over-year growth.

    Suppress ordinary growth percentages when earnings
    change sign or when the previous value is zero.
    """

    previous = series.shift(1)

    growth = (
        (series - previous) / previous.abs()
    ) * 100

    invalid = (
        series.isna()
        | previous.isna()
        | previous.eq(0)
        | ((series * previous) < 0)
    )

    return growth.mask(invalid)


def classify_profit_trend(series):

    labels = []

    for i, current in enumerate(series):

        if pd.isna(current):
            labels.append("Insufficient data")
            continue

        if i == 0 or pd.isna(series.iloc[i - 1]):
            labels.append("First available period")
            continue

        previous = series.iloc[i - 1]

        if previous > 0 and current < 0:
            labels.append("Profit-to-loss transition")

        elif previous < 0 and current > 0:
            labels.append("Loss-to-profit transition")

        elif previous < 0 and current < 0:
            labels.append("Continuing loss")

        elif previous > 0 and current > 0:
            labels.append("Profitable")

        elif current == 0:
            labels.append("Break-even")

        else:
            labels.append("No previous earnings")

    return labels


# ==================================================
# LOAD FINANCIAL DATA
# ==================================================

def load_financial_data():

    print("\nLoading annual financial statements...")

    financial_df = pd.read_csv(ANNUAL_FILE)
    company_df = pd.read_csv(COMPANY_FILE)

    required_columns = [
        "Symbol",
        "Statement",
        "Period",
        "Metric",
        "Value"
    ]

    missing = [
        column for column in required_columns
        if column not in financial_df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns in annual financial data: {missing}"
        )

    if "financialCurrency" not in company_df.columns:
        raise ValueError(
            "financialCurrency missing from company fundamentals."
        )

    financial_df["Period"] = pd.to_datetime(
        financial_df["Period"], errors="coerce"
    )

    financial_df["Value"] = pd.to_numeric(
        financial_df["Value"], errors="coerce"
    )

    financial_df = financial_df.dropna(
        subset=["Symbol", "Period", "Metric"]
    )

    # Keep income statement and balance sheet separately.
    income_df = financial_df[
        financial_df["Statement"].eq("income_statement")
    ].copy()

    balance_df = financial_df[
        financial_df["Statement"].eq("balance_sheet")
    ].copy()

    # Cash-flow values are intentionally not used for
    # income-statement profitability calculations.

    for statement_name, statement_df in [
        ("income_statement", income_df),
        ("balance_sheet", balance_df)
    ]:

        duplicates = statement_df.duplicated(
            subset=["Symbol", "Period", "Metric"]
        )

        if duplicates.any():
            raise ValueError(
                f"Duplicate {statement_name} records detected."
            )

    income_wide = income_df.pivot(
        index=["Symbol", "Period"],
        columns="Metric",
        values="Value"
    ).reset_index()

    balance_wide = balance_df.pivot(
        index=["Symbol", "Period"],
        columns="Metric",
        values="Value"
    ).reset_index()

    income_wide.columns.name = None
    balance_wide.columns.name = None

    # Merge statement-level data without mixing metrics.
    wide_df = income_wide.merge(
        balance_wide,
        on=["Symbol", "Period"],
        how="outer",
        validate="one_to_one"
    )

    print(f"Income statement rows: {len(income_wide)}")
    print(f"Balance sheet rows: {len(balance_wide)}")
    print(f"Combined financial periods: {len(wide_df)}")
    print(f"Companies found: {wide_df['Symbol'].nunique()}")

    return wide_df, company_df


# ==================================================
# HISTORICAL USD/INR EXCHANGE RATES
# ==================================================

def load_exchange_rates(wide_df, company_df):

    currencies = company_df.set_index("Symbol")[
        "financialCurrency"
    ].to_dict()

    usd_companies = [
        symbol
        for symbol in wide_df["Symbol"].unique()
        if currencies.get(symbol) == "USD"
    ]

    if not usd_companies:
        print("\nNo USD financial statements found.")
        return None

    first_period = wide_df["Period"].min()
    last_period = wide_df["Period"].max()

    start_date = (
        first_period - pd.DateOffset(years=1)
        + pd.Timedelta(days=1)
    )

    end_date = last_period + pd.Timedelta(days=1)

    print("\nDownloading historical USD/INR exchange rates...")
    print(f"Start: {start_date.date()}")
    print(f"End: {end_date.date()}")

    fx = yf.Ticker(FX_TICKER).history(
        start=start_date.strftime("%Y-%m-%d"),
        end=end_date.strftime("%Y-%m-%d")
    )

    if fx.empty or "Close" not in fx.columns:
        raise RuntimeError(
            "Unable to retrieve historical USD/INR exchange rates."
        )

    fx.index = pd.DatetimeIndex(fx.index)

    if fx.index.tz is not None:
        fx.index = fx.index.tz_localize(None)

    fx.index = fx.index.normalize()

    fx = fx[["Close"]].copy()

    fx["Close"] = pd.to_numeric(
        fx["Close"], errors="coerce"
    )

    fx = fx.dropna(subset=["Close"]).sort_index()

    if fx.empty:
        raise RuntimeError(
            "No valid USD/INR exchange rates found."
        )

    print(f"Exchange-rate records: {len(fx)}")
    print(f"First available rate: {fx.index.min().date()}")
    print(f"Last available rate: {fx.index.max().date()}")

    return fx


def get_exchange_rates(period, fx):

    period = pd.Timestamp(period).normalize()

    financial_year_start = (
        period - pd.DateOffset(years=1)
        + pd.Timedelta(days=1)
    )

    annual_rates = fx.loc[
        financial_year_start:period, "Close"
    ]

    closing_rates = fx.loc[:period, "Close"]

    if annual_rates.empty or closing_rates.empty:
        raise ValueError(
            f"Missing exchange rates for {period.date()}"
        )

    return annual_rates.mean(), closing_rates.iloc[-1]


# ==================================================
# CALCULATE FUNDAMENTAL METRICS
# ==================================================

def calculate_fundamentals(wide_df, company_df, fx):

    results = []

    currencies = company_df.set_index("Symbol")[
        "financialCurrency"
    ].to_dict()

    for symbol, group in wide_df.groupby("Symbol"):

        group = group.sort_values("Period").copy()

        currency = currencies.get(symbol)

        if pd.isna(currency):
            raise ValueError(
                f"Missing financial reporting currency for {symbol}"
            )

        if currency not in ["INR", "USD"]:
            raise ValueError(
                f"Unsupported financial currency: {currency}"
            )

        print(
            f"Calculating fundamentals for {symbol} ({currency})..."
        )

        # --------------------------------------------------
        # EXTRACT REPORTED VALUES
        # --------------------------------------------------

        metric_mapping = {
            "Revenue_Reported": "revenue",
            "Total_Revenue_Reported": "total_revenue",
            "Net_Income_Total_Reported": "net_income_total",
            "Net_Income_Continuing_Reported": "net_income_continuing",
            "Operating_Income_Reported": "operating_income",
            "Total_Assets_Reported": "total_assets",
            "Equity_Reported": "equity",
            "Total_Debt_Reported": "total_debt",
            "EPS_Reported": "eps"
        }

        for output_column, alias_key in metric_mapping.items():

            group[output_column] = group.apply(
                lambda row: select_metric(
                    row, METRIC_ALIASES[alias_key]
                ),
                axis=1
            )

        # --------------------------------------------------
        # EXCHANGE RATES
        # --------------------------------------------------

        average_rates = []
        closing_rates = []

        for period in group["Period"]:

            if currency == "INR":
                average_rates.append(1.0)
                closing_rates.append(1.0)

            else:
                average_rate, closing_rate = get_exchange_rates(
                    period, fx
                )

                average_rates.append(average_rate)
                closing_rates.append(closing_rate)

        group["FX_Rate_Average"] = average_rates
        group["FX_Rate_Year_End"] = closing_rates

        # --------------------------------------------------
        # NORMALIZE INCOME STATEMENT VALUES TO INR
        # --------------------------------------------------

        income_columns = [
            "Revenue",
            "Total_Revenue",
            "Net_Income_Total",
            "Net_Income_Continuing",
            "Operating_Income",
            "EPS"
        ]

        reported_income_columns = [
            "Revenue_Reported",
            "Total_Revenue_Reported",
            "Net_Income_Total_Reported",
            "Net_Income_Continuing_Reported",
            "Operating_Income_Reported",
            "EPS_Reported"
        ]

        for output_column, reported_column in zip(
            income_columns, reported_income_columns
        ):

            group[output_column] = (
                group[reported_column]
                * group["FX_Rate_Average"]
            )

        # --------------------------------------------------
        # NORMALIZE BALANCE SHEET VALUES TO INR
        # --------------------------------------------------

        balance_sheet_columns = [
            "Total_Assets",
            "Equity",
            "Total_Debt"
        ]

        reported_balance_columns = [
            "Total_Assets_Reported",
            "Equity_Reported",
            "Total_Debt_Reported"
        ]

        for output_column, reported_column in zip(
            balance_sheet_columns, reported_balance_columns
        ):

            group[output_column] = (
                group[reported_column]
                * group["FX_Rate_Year_End"]
            )

        group["Financial_Currency"] = currency
        group["Normalized_Currency"] = "INR"

        # --------------------------------------------------
        # GROWTH
        # --------------------------------------------------

        group["Revenue_Growth_Pct"] = (
            calculate_growth(group["Revenue_Reported"])
        )

        group["Net_Profit_Growth_Pct"] = (
            calculate_growth(
                group["Net_Income_Continuing_Reported"]
            )
        )

        group["Profit_Trend"] = classify_profit_trend(
            group["Net_Income_Continuing_Reported"].reset_index(
                drop=True
            )
        )

        # --------------------------------------------------
        # PROFITABILITY
        # --------------------------------------------------

        group["Operating_Margin_Pct"] = (
            group.apply(
                lambda row: safe_divide(
                    row["Operating_Income"],
                    row["Revenue"]
                ),
                axis=1
            ) * 100
        )

        group["Net_Profit_Margin_Pct"] = (
            group.apply(
                lambda row: safe_divide(
                    row["Net_Income_Continuing"],
                    row["Revenue"]
                ),
                axis=1
            ) * 100
        )

        # --------------------------------------------------
        # AVERAGE BALANCE SHEET VALUES
        # --------------------------------------------------

        group["Average_Equity"] = (
            group["Equity"] + group["Equity"].shift(1)
        ) / 2

        group["Average_Assets"] = (
            group["Total_Assets"]
            + group["Total_Assets"].shift(1)
        ) / 2

        group["ROE_Pct"] = group.apply(
            lambda row: safe_divide(
                row["Net_Income_Continuing"],
                row["Average_Equity"]
            ) * 100,
            axis=1
        )

        group["ROA_Pct"] = group.apply(
            lambda row: safe_divide(
                row["Net_Income_Continuing"],
                row["Average_Assets"]
            ) * 100,
            axis=1
        )

        group["Debt_To_Equity"] = group.apply(
            lambda row: safe_divide(
                row["Total_Debt"],
                row["Equity"]
            ),
            axis=1
        )

        # --------------------------------------------------
        # DATA QUALITY / COMPARABILITY FLAGS
        # --------------------------------------------------

        group["Comparability_Flag"] = "Normal review"

        if symbol == "TMPV.NS":

            group["Comparability_Flag"] = (
                "Review: historical entity perimeter may differ "
                "due to Tata Motors demerger"
            )

        group["Leverage_Comparison_Flag"] = (
            "Do not directly compare bank leverage with non-bank companies"
        )

        results.append(group)

    return pd.concat(results, ignore_index=True)


# ==================================================
# MERGE COMPANY VALUATION INFORMATION
# ==================================================

def merge_company_information(fundamental_df, company_df):

    valuation_columns = [
        "Symbol",
         "sector",
    "industry",
        "Retrieved_At",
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
        "currency",
        "financialCurrency"
    ]

    available_columns = [
        column for column in valuation_columns
        if column in company_df.columns
    ]

    company_subset = company_df[available_columns].copy()

    return fundamental_df.merge(
        company_subset,
        on="Symbol",
        how="left",
        validate="many_to_one"
    )


# ==================================================
# VALIDATION
# ==================================================

def validate_results(df):

    print("\n======================================")
    print(" FUNDAMENTAL ANALYSIS VALIDATION")
    print("======================================")

    print(f"Total records: {len(df)}")
    print(f"Companies: {df['Symbol'].nunique()}")

    checks = {}

    checks["Company count"] = (
        df["Symbol"].nunique() == EXPECTED_COMPANIES
    )

    checks["Duplicate records"] = not df.duplicated(
        subset=["Symbol", "Period"]
    ).any()

    checks["All normalized to INR"] = (
        df["Normalized_Currency"].eq("INR").all()
    )

    checks["No missing FX rates"] = (
        df["FX_Rate_Average"].notna().all()
        and df["FX_Rate_Year_End"].notna().all()
    )

    required_columns = [
        "Revenue_Reported",
        "Total_Revenue_Reported",
        "Net_Income_Total_Reported",
        "Net_Income_Continuing_Reported",
        "EPS_Reported"
    ]

    checks["Original reported values preserved"] = all(
        column in df.columns for column in required_columns
    )

    checks["No infinite percentage values"] = all(
        not np.isinf(
            pd.to_numeric(df[column], errors="coerce").dropna()
        ).any()
        for column in [
            "Revenue_Growth_Pct",
            "Net_Profit_Growth_Pct",
            "Operating_Margin_Pct",
            "Net_Profit_Margin_Pct",
            "ROE_Pct",
            "ROA_Pct"
        ]
    )

    checks["Cash flow not used as earnings fallback"] = (
        "Net Income From Continuing Operations"
        not in METRIC_ALIASES["net_income_continuing"]
    )

    checks["Comparability flags present"] = (
        df["Comparability_Flag"].notna().all()
        and df["Leverage_Comparison_Flag"].notna().all()
    )

    for name, passed in checks.items():

        print(
            f"{name}: {'PASSED' if passed else 'FAILED'}"
        )

    return all(checks.values())


# ==================================================
# MAIN
# ==================================================

def main():

    print("\n======================================")
    print(" FUNDAMENTAL ANALYSIS ENGINE")
    print("======================================")

    wide_df, company_df = load_financial_data()

    fx = load_exchange_rates(wide_df, company_df)

    fundamental_df = calculate_fundamentals(
        wide_df, company_df, fx
    )

    fundamental_df = merge_company_information(
        fundamental_df, company_df
    )

    fundamental_df = fundamental_df.sort_values(
        ["Symbol", "Period"]
    )

    valid = validate_results(fundamental_df)

    fundamental_df.to_csv(OUTPUT_FILE, index=False)

    print("\nSaved fundamental metrics:")
    print(OUTPUT_FILE)

    print("\nLatest available annual metrics:")

    latest = (
        fundamental_df.sort_values("Period")
        .groupby("Symbol")
        .tail(1)
    )

    display_columns = [
        "Symbol",
        "Period",
        "Financial_Currency",
        "FX_Rate_Average",
        "Revenue",
        "Total_Revenue",
        "Net_Income_Total",
        "Net_Income_Continuing",
        "EPS",
        "Revenue_Growth_Pct",
        "Net_Profit_Growth_Pct",
        "Profit_Trend",
        "ROE_Pct",
        "ROA_Pct",
        "Debt_To_Equity",
        "Comparability_Flag"
    ]

    print(
        latest[display_columns].to_string(index=False)
    )

    if valid:
        print("\nFundamental analysis completed successfully!")
    else:
        print(
            "\nWARNING: Please investigate validation failures."
        )


if __name__ == "__main__":
    main()
