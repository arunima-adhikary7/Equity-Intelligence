
import pandas as pd
import numpy as np


def calculate_rsi(data, period=14):
    """
    Calculate RSI using Wilder's standard smoothing method.
    """

    delta = data["Close"].diff()

    gains = delta.clip(lower=0)
    losses = -delta.clip(upper=0)

    rsi = pd.Series(float("nan"), index=data.index)

    if len(data) <= period:
        return rsi

    # Initial average gain and loss: simple average of first 14 changes.
    avg_gain = gains.iloc[1:period + 1].mean()
    avg_loss = losses.iloc[1:period + 1].mean()

    def calculate_value(gain, loss):
        if loss == 0 and gain == 0:
            return 50.0
        if loss == 0:
            return 100.0

        rs = gain / loss
        return 100 - (100 / (1 + rs))

    # First RSI value.
    rsi.iloc[period] = calculate_value(avg_gain, avg_loss)

    # Subsequent values use Wilder's recursive smoothing.
    for i in range(period + 1, len(data)):

        avg_gain = (
            (avg_gain * (period - 1) + gains.iloc[i]) / period
        )

        avg_loss = (
            (avg_loss * (period - 1) + losses.iloc[i]) / period
        )

        rsi.iloc[i] = calculate_value(avg_gain, avg_loss)

    return rsi

def calculate_macd(data):
    """
    Calculate MACD, signal line and histogram.
    """

    ema_12 = data["Close"].ewm(
        span=12,
        adjust=False
    ).mean()

    ema_26 = data["Close"].ewm(
        span=26,
        adjust=False
    ).mean()

    macd = ema_12 - ema_26

    signal = macd.ewm(
        span=9,
        adjust=False
    ).mean()

    histogram = macd - signal

    return macd, signal, histogram


def calculate_bollinger_bands(data, period=20):
    """
    Calculate Bollinger Bands.
    """

    middle = data["Close"].rolling(
        window=period
    ).mean()

    standard_deviation = data["Close"].rolling(
        window=period
    ).std()

    upper = middle + (2 * standard_deviation)

    lower = middle - (2 * standard_deviation)

    return middle, upper, lower


def calculate_all_indicators(data):
    """
    Calculate technical indicators for one stock.
    """

    data = data.copy()

    data = data.sort_values("Date").reset_index(drop=True)

    data["RSI_14"] = calculate_rsi(data)

    (
        data["MACD"],
        data["MACD_signal"],
        data["MACD_histogram"]
    ) = calculate_macd(data)

    (
        data["BB_middle"],
        data["BB_upper"],
        data["BB_lower"]
    ) = calculate_bollinger_bands(data)

    return data


def process_all_stocks(data):
    """
    Calculate indicators independently for every stock.
    """

    results = []

    for symbol, group in data.groupby("Symbol"):

        print(f"Calculating indicators for {symbol}...")

        result = calculate_all_indicators(group)

        results.append(result)

    return pd.concat(results, ignore_index=True)


if __name__ == "__main__":

    input_file = "data/processed/cleaned_stocks.csv"

    output_file = "data/processed/technical_indicators.csv"

    df = pd.read_csv(input_file)

    df["Date"] = pd.to_datetime(df["Date"])

    result = process_all_stocks(df)

    result.to_csv(output_file, index=False)

    print("\n========== TECHNICAL ANALYSIS COMPLETE ==========")

    print("Total records:", len(result))

    print("\nLatest indicators:")

    print(
        result.groupby("Symbol").tail(1)[
            [
                "Symbol",
                "Date",
                "Close",
                "RSI_14",
                "MACD",
                "MACD_signal",
                "BB_upper",
                "BB_lower"
            ]
        ].to_string(index=False)
    )

    print("\nSaved to:", output_file)
