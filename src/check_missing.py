
import yfinance as yf

tickers = [
    "RELIANCE.NS",
    "TATAMOTORS.NS",
    "TMPV.NS",
    "TMCV.NS"
]

for ticker in tickers:
    print(f"\nChecking {ticker}...")

    try:
        df = yf.Ticker(ticker).history(
            period="2y",
            interval="1d",
            auto_adjust=False
        )

        if df.empty:
            print("No historical data returned.")
        else:
            print("Records:", len(df))
            print("First date:", df.index.min())
            print("Last date:", df.index.max())

    except Exception as e:
        print("Error:", e)
