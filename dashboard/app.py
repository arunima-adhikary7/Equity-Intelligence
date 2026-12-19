
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px


# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Equity Intelligence Platform",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "database" / "equity.db"


# ==================================================
# 2. DARK THEME CSS
# ==================================================

st.markdown("""
<style>

.stApp {
    background-color: #0B1220;
    color: #E5E7EB;
}

.main .block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1500px;
}

[data-testid="stSidebar"] {
    background-color: #111827;
    border-right: 1px solid #263449;
}

[data-testid="stSidebar"] * {
    color: #E5E7EB;
}

.main-title {
    font-size: 30px;
    font-weight: 750;
    color: #F8FAFC;
    margin-bottom: 4px;
}

.subtitle {
    color: #94A3B8;
    font-size: 14px;
    margin-bottom: 22px;
}

.metric-card {
    background: #151F30;
    padding: 19px;
    border-radius: 12px;
    border: 1px solid #263449;
    min-height: 105px;
}

.metric-label {
    color: #94A3B8;
    font-size: 13px;
    margin-bottom: 9px;
}

.metric-value {
    color: #F8FAFC;
    font-size: 25px;
    font-weight: 700;
}

.positive {
    color: #2DD4BF;
}

.negative {
    color: #F87171;
}

.section-title {
    color: #F8FAFC;
    font-size: 20px;
    font-weight: 700;
    margin-top: 20px;
}

h1, h2, h3, h4 {
    color: #F8FAFC !important;
}

p, label {
    color: #CBD5E1;
}

div[data-testid="stDataFrame"] {
    border: 1px solid #263449;
    border-radius: 8px;
}

.stButton button,
.stDownloadButton button {
    background-color: #0F766E;
    color: white;
    border: none;
    border-radius: 7px;
}

.stButton button:hover,
.stDownloadButton button:hover {
    background-color: #0D9488;
    color: white;
    border: none;
}

hr {
    border-color: #263449;
}

div[data-baseweb="select"] > div {
    background-color: #151F30;
    border-color: #334155;
}

input {
    background-color: #151F30 !important;
    color: #F8FAFC !important;
}

[data-testid="stAlert"] {
    background-color: #151F30;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# 3. DATABASE CONNECTION AND DATA LOADING
# ==================================================

@st.cache_data
def load_data():

    if not DB_PATH.exists():
        return pd.DataFrame()

    conn = sqlite3.connect(DB_PATH)

    query = """
        SELECT
            p.Date,
            p.Symbol,
            p.Open,
            p.High,
            p.Low,
            p.Close,
            p.Volume,

            f.daily_return,
            f.return_7d,
            f.return_30d,
            f.MA_50,
            f.MA_200,
            f.avg_volume_20d,
            f.volume_ratio,
            f.high_52w,
            f.volatility_30d,

            t.RSI_14,
            t.MACD,
            t.MACD_signal,
            t.MACD_histogram,
            t.BB_middle,
            t.BB_upper,
            t.BB_lower

        FROM stock_prices AS p

        INNER JOIN stock_features AS f
            ON p.Date = f.Date
            AND p.Symbol = f.Symbol

        LEFT JOIN technical_indicators AS t
            ON p.Date = t.Date
            AND p.Symbol = t.Symbol

        ORDER BY p.Date, p.Symbol
    """

    try:

        df = pd.read_sql_query(query, conn)

    except Exception as error:

        st.error(f"Database query failed: {error}")
        df = pd.DataFrame()

    finally:

        conn.close()

    if not df.empty:

        df["Date"] = pd.to_datetime(
            df["Date"],
            errors="coerce"
        )

        numeric_columns = [
            "Open", "High", "Low", "Close", "Volume",
            "daily_return", "return_7d", "return_30d",
            "MA_50", "MA_200", "avg_volume_20d",
            "volume_ratio", "high_52w", "volatility_30d",
            "RSI_14", "MACD", "MACD_signal",
            "MACD_histogram", "BB_middle",
            "BB_upper", "BB_lower"
        ]

        for column in numeric_columns:

            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

        df = df.dropna(
            subset=["Date", "Symbol", "Close"]
        )

    return df

# ==================================================
# FUNDAMENTAL DATA LOADER
# ==================================================

@st.cache_data
def load_fundamental_data():

    if not DB_PATH.exists():
        return pd.DataFrame()

    conn = sqlite3.connect(DB_PATH)

    try:

        query = """
            SELECT *
            FROM fundamental_metrics
            ORDER BY Symbol, Period
        """

        fundamental_df = pd.read_sql_query(
            query,
            conn
        )

    except Exception as error:

        st.error(
            f"Fundamental database loading failed: {error}"
        )

        fundamental_df = pd.DataFrame()

    finally:

        conn.close()

    if not fundamental_df.empty:

        fundamental_df["Period"] = pd.to_datetime(
            fundamental_df["Period"],
            errors="coerce"
        )

    return fundamental_df


# ==================================================
# 4. REUSABLE FUNCTIONS
# ==================================================

def metric_card(label, value, color=""):

    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value {color}">{value}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def format_percent(value):

    if pd.isna(value):
        return "N/A"

    return f"{value:+.2f}%"


def format_price(value):

    if pd.isna(value):
        return "N/A"

    return f"₹{value:,.2f}"


def format_ratio(value):

    if pd.isna(value):
        return "N/A"

    return f"{value:.2f}x"


def get_return_color(value):

    if pd.isna(value):
        return ""

    return "positive" if value >= 0 else "negative"


def get_rsi_interpretation(value):

    if pd.isna(value):
        return "Insufficient data"

    if value >= 70:
        return "High RSI: traditionally overbought zone"

    elif value <= 30:
        return "Low RSI: traditionally oversold zone"

    elif value > 50:
        return "Positive momentum"

    else:
        return "Relatively weak momentum"


def get_macd_interpretation(macd, signal):

    if pd.isna(macd) or pd.isna(signal):
        return "Insufficient data"

    if macd > signal:
        return "MACD above signal line"

    elif macd < signal:
        return "MACD below signal line"

    return "MACD and signal line are equal"


def get_bollinger_interpretation(close, upper, lower):

    if pd.isna(close) or pd.isna(upper) or pd.isna(lower):
        return "Insufficient data"

    if close > upper:
        return "Price above upper band"

    elif close < lower:
        return "Price below lower band"

    return "Price inside Bollinger Bands"


# ==================================================
# 5. LOAD DATABASE
# ==================================================

df = load_data()
fundamental_df = load_fundamental_data()
if df.empty:

    st.error(
        "No stock data found. Check database/equity.db "
        "and ensure all three tables exist."
    )

    st.stop()


latest_data = (
    df.sort_values(["Symbol", "Date"])
      .groupby("Symbol")
      .tail(1)
      .copy()
)

latest_date = latest_data["Date"].max()

latest_data["distance_from_52w_high"] = (
    (
        latest_data["Close"] - latest_data["high_52w"]
    )
    / latest_data["high_52w"].where(
        latest_data["high_52w"] != 0
    )
) * 100


# ==================================================
# 6. SIDEBAR NAVIGATION
# ==================================================

st.sidebar.markdown("## EQUITY INTELLIGENCE")

st.sidebar.caption(
    "MARKET RESEARCH & ANALYTICS PLATFORM"
)

st.sidebar.divider()

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "Market Overview",
        "Stock Analysis",
        "Fundamental Analysis",
        "Stock Screener",
        "Data Explorer"
    ]
)

st.sidebar.divider()

st.sidebar.markdown("### DATASET INFORMATION")

st.sidebar.write(
    f"Companies tracked: **{df['Symbol'].nunique()}**"
)

st.sidebar.write(
    f"Historical records: **{len(df):,}**"
)

st.sidebar.write(
    f"Latest date: **{latest_date:%d %b %Y}**"
)

st.sidebar.divider()

st.sidebar.caption("DATA SOURCE")

st.sidebar.write("Yahoo Finance historical data")

if st.sidebar.button("Refresh Data", width="stretch"):

    st.cache_data.clear()
    st.rerun()


# ==================================================
# 7. MARKET OVERVIEW
# ==================================================

if page == "Market Overview":

    st.markdown(
        '<div class="main-title">Market Overview</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">'
        'Indian Equity Market | Market Performance & Analytics'
        '</div>',
        unsafe_allow_html=True
    )

    positive_stocks = (
        latest_data["daily_return"] > 0
    ).sum()

    negative_stocks = (
        latest_data["daily_return"] < 0
    ).sum()

    unchanged_stocks = (
        latest_data["daily_return"] == 0
    ).sum()

    avg_return = latest_data["daily_return"].mean()

    avg_volume = latest_data["Volume"].mean()

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        metric_card(
            "Companies Tracked",
            str(len(latest_data))
        )

    with c2:
        metric_card(
            "Historical Records",
            f"{len(df):,}"
        )

    with c3:
        metric_card(
            "Advancing Stocks",
            str(positive_stocks),
            "positive"
        )

    with c4:
        metric_card(
            "Declining Stocks",
            str(negative_stocks),
            "negative"
        )

    st.markdown("")

    st.markdown("### Market Performance")

    col1, col2 = st.columns([2, 1])

    with col1:

        performance = latest_data.sort_values(
            "daily_return",
            ascending=True
        )

        fig = px.bar(
            performance,
            x="Symbol",
            y="daily_return",
            title="Daily Stock Returns (%)",
            color="daily_return",
            color_continuous_scale=[
                "#F87171",
                "#64748B",
                "#2DD4BF"
            ]
        )

        fig.update_layout(
            template="plotly_dark",
            height=420,
            paper_bgcolor="#0B1220",
            plot_bgcolor="#111C2E",
            xaxis_title="Company",
            yaxis_title="Daily Return (%)",
            coloraxis_showscale=False,
            font=dict(color="#E5E7EB")
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    with col2:

        st.markdown("#### Market Statistics")

        metric_card(
            "Average Daily Return",
            format_percent(avg_return),
            get_return_color(avg_return)
        )

        st.markdown("")

        metric_card(
            "Average Trading Volume",
            f"{avg_volume:,.0f}"
        )

        st.markdown("")

        metric_card(
            "Unchanged Stocks",
            str(unchanged_stocks)
        )

        st.markdown("")

        metric_card(
            "Latest Data Date",
            latest_date.strftime("%d %b %Y")
        )

    st.markdown("### Latest Company Performance")

    display_columns = [
        "Symbol",
        "Close",
        "daily_return",
        "return_7d",
        "return_30d",
        "volume_ratio",
        "distance_from_52w_high"
    ]

    display_df = latest_data[display_columns].copy()

    display_df.columns = [
        "Company",
        "Latest Close (₹)",
        "Daily Return (%)",
        "7-Day Return (%)",
        "30-Day Return (%)",
        "Volume Ratio",
        "Distance from 52W High (%)"
    ]

    st.dataframe(
        display_df.round(2),
        width="stretch",
        hide_index=True
    )


# ==================================================
# 8. STOCK ANALYSIS
# ==================================================

elif page == "Stock Analysis":

    st.markdown(
        '<div class="main-title">Stock Analysis</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">'
        'Individual Company Performance & Technical Indicators'
        '</div>',
        unsafe_allow_html=True
    )

    symbols = sorted(df["Symbol"].unique())

    selected_symbol = st.selectbox(
        "Select Company",
        symbols
    )

    stock = (
        df[df["Symbol"] == selected_symbol]
        .sort_values("Date")
        .copy()
    )

    latest = stock.iloc[-1]

    st.markdown(f"### {selected_symbol}")

    # --------------------------------------------------
    # KPI CARDS
    # --------------------------------------------------

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        metric_card(
            "Latest Close",
            format_price(latest["Close"])
        )

    with c2:
        metric_card(
            "Daily Return",
            format_percent(latest["daily_return"]),
            get_return_color(latest["daily_return"])
        )

    with c3:
        metric_card(
            "30-Day Return",
            format_percent(latest["return_30d"]),
            get_return_color(latest["return_30d"])
        )

    with c4:
        metric_card(
            "Volume Ratio",
            format_ratio(latest["volume_ratio"])
        )

    st.markdown("")

    # --------------------------------------------------
    # PRICE AND MOVING AVERAGES
    # --------------------------------------------------

    st.markdown("### Price, Moving Averages & Bollinger Bands")

    fig = go.Figure()

    # Bollinger upper band

    fig.add_trace(
        go.Scatter(
            x=stock["Date"],
            y=stock["BB_upper"],
            name="Bollinger Upper",
            line=dict(
                color="rgba(245,158,11,0.8)",
                width=1,
                dash="dash"
            )
        )
    )

    # Bollinger lower band with shaded area

    fig.add_trace(
        go.Scatter(
            x=stock["Date"],
            y=stock["BB_lower"],
            name="Bollinger Lower",
            line=dict(
                color="rgba(245,158,11,0.8)",
                width=1,
                dash="dash"
            ),
            fill="tonexty",
            fillcolor="rgba(245,158,11,0.08)"
        )
    )

    # Closing price

    fig.add_trace(
        go.Scatter(
            x=stock["Date"],
            y=stock["Close"],
            name="Closing Price",
            line=dict(
                color="#38BDF8",
                width=2.5
            )
        )
    )

    # MA50

    fig.add_trace(
        go.Scatter(
            x=stock["Date"],
            y=stock["MA_50"],
            name="50-Day Moving Average",
            line=dict(
                color="#2DD4BF",
                width=1.8
            )
        )
    )

    # MA200

    fig.add_trace(
        go.Scatter(
            x=stock["Date"],
            y=stock["MA_200"],
            name="200-Day Moving Average",
            line=dict(
                color="#A78BFA",
                width=1.8
            )
        )
    )

    fig.update_layout(
        template="plotly_dark",
        height=500,
        paper_bgcolor="#0B1220",
        plot_bgcolor="#111C2E",
        hovermode="x unified",
        xaxis_title="Date",
        yaxis_title="Price (₹)",
        font=dict(color="#E5E7EB"),
        legend=dict(
            orientation="h",
            y=1.15
        )
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

    st.caption(
        "Bollinger Bands use a 20-session moving average "
        "and two standard deviations."
    )

    # --------------------------------------------------
    # TRADING VOLUME
    # --------------------------------------------------

    st.markdown("### Trading Volume")

    volume_fig = px.bar(
        stock.tail(100),
        x="Date",
        y="Volume",
        title="Trading Volume - Last 100 Sessions"
    )

    volume_fig.update_traces(
        marker_color="#38BDF8"
    )

    volume_fig.update_layout(
        template="plotly_dark",
        height=350,
        paper_bgcolor="#0B1220",
        plot_bgcolor="#111C2E",
        font=dict(color="#E5E7EB")
    )

    st.plotly_chart(
        volume_fig,
        width="stretch"
    )

    # --------------------------------------------------
    # EXISTING TECHNICAL INDICATORS
    # --------------------------------------------------

    st.markdown("### Technical Indicators")

    a, b, c, d = st.columns(4)

    with a:
        metric_card(
            "MA 50",
            format_price(latest["MA_50"])
        )

    with b:
        metric_card(
            "MA 200",
            format_price(latest["MA_200"])
        )

    with c:
        metric_card(
            "52-Week High",
            format_price(latest["high_52w"])
        )

    with d:
        distance = (
            (
                latest["Close"] - latest["high_52w"]
            ) / latest["high_52w"] * 100
            if pd.notna(latest["high_52w"])
            and latest["high_52w"] != 0
            else float("nan")
        )

        metric_card(
            "Distance from High",
            format_percent(distance)
        )

    # --------------------------------------------------
    # RSI INDICATOR
    # --------------------------------------------------

    st.markdown("---")
    st.markdown("### Relative Strength Index (RSI)")

    rsi_value = latest["RSI_14"]

    rsi_col1, rsi_col2 = st.columns([1, 2])

    with rsi_col1:

        metric_card(
            "Current RSI (14)",
            f"{rsi_value:.2f}" if pd.notna(rsi_value) else "N/A"
        )

        st.markdown("")

        st.info(
            get_rsi_interpretation(rsi_value)
        )

    with rsi_col2:

        rsi_fig = go.Figure()

        rsi_fig.add_trace(
            go.Scatter(
                x=stock["Date"],
                y=stock["RSI_14"],
                name="RSI",
                line=dict(
                    color="#38BDF8",
                    width=2
                )
            )
        )

        rsi_fig.add_hline(
            y=70,
            line_dash="dash",
            line_color="#F87171",
            annotation_text="Overbought reference: 70"
        )

        rsi_fig.add_hline(
            y=30,
            line_dash="dash",
            line_color="#2DD4BF",
            annotation_text="Oversold reference: 30"
        )

        rsi_fig.add_hline(
            y=50,
            line_dash="dot",
            line_color="#64748B"
        )

        rsi_fig.update_layout(
            template="plotly_dark",
            height=350,
            paper_bgcolor="#0B1220",
            plot_bgcolor="#111C2E",
            yaxis=dict(
                title="RSI",
                range=[0, 100]
            ),
            xaxis_title="Date",
            hovermode="x unified",
            font=dict(color="#E5E7EB")
        )

        st.plotly_chart(
            rsi_fig,
            width="stretch"
        )

    st.caption(
        "RSI values above 70 are conventionally considered "
        "overbought, while values below 30 are considered "
        "oversold. These are reference thresholds, not trade signals."
    )

    # --------------------------------------------------
    # MACD INDICATOR
    # --------------------------------------------------

    st.markdown("---")
    st.markdown("### Moving Average Convergence Divergence (MACD)")

    macd_col1, macd_col2 = st.columns(2)

    with macd_col1:

        metric_card(
            "MACD",
            f"{latest['MACD']:.2f}"
            if pd.notna(latest["MACD"]) else "N/A"
        )

    with macd_col2:

        metric_card(
            "Signal Line",
            f"{latest['MACD_signal']:.2f}"
            if pd.notna(latest["MACD_signal"]) else "N/A"
        )

    st.markdown("")

    st.info(
        get_macd_interpretation(
            latest["MACD"],
            latest["MACD_signal"]
        )
    )

    macd_fig = go.Figure()

    macd_fig.add_trace(
        go.Bar(
            x=stock["Date"],
            y=stock["MACD_histogram"],
            name="MACD Histogram",
            marker_color="#64748B"
        )
    )

    macd_fig.add_trace(
        go.Scatter(
            x=stock["Date"],
            y=stock["MACD"],
            name="MACD",
            line=dict(
                color="#38BDF8",
                width=2
            )
        )
    )

    macd_fig.add_trace(
        go.Scatter(
            x=stock["Date"],
            y=stock["MACD_signal"],
            name="Signal Line",
            line=dict(
                color="#F59E0B",
                width=2
            )
        )
    )

    macd_fig.add_hline(
        y=0,
        line_dash="dash",
        line_color="#64748B"
    )

    macd_fig.update_layout(
        template="plotly_dark",
        height=400,
        paper_bgcolor="#0B1220",
        plot_bgcolor="#111C2E",
        hovermode="x unified",
        xaxis_title="Date",
        yaxis_title="MACD Value",
        font=dict(color="#E5E7EB"),
        legend=dict(
            orientation="h",
            y=1.12
        )
    )

    st.plotly_chart(
        macd_fig,
        width="stretch"
    )

    # --------------------------------------------------
    # BOLLINGER BAND INTERPRETATION
    # --------------------------------------------------

    st.markdown("---")
    st.markdown("### Bollinger Band Analysis")

    bb1, bb2, bb3 = st.columns(3)

    with bb1:
        metric_card(
            "Upper Band",
            format_price(latest["BB_upper"])
        )

    with bb2:
        metric_card(
            "Middle Band",
            format_price(latest["BB_middle"])
        )

    with bb3:
        metric_card(
            "Lower Band",
            format_price(latest["BB_lower"])
        )

    st.markdown("")

    st.info(
        get_bollinger_interpretation(
            latest["Close"],
            latest["BB_upper"],
            latest["BB_lower"]
        )
    )

    # --------------------------------------------------
    # TECHNICAL SUMMARY
    # --------------------------------------------------

    st.markdown("---")
    st.markdown("### Technical Analysis Summary")

    summary_data = pd.DataFrame({
        "Indicator": [
            "RSI (14)",
            "MACD",
            "MACD Signal",
            "MACD Histogram",
            "Bollinger Upper",
            "Bollinger Middle",
            "Bollinger Lower"
        ],
        "Latest Value": [
            latest["RSI_14"],
            latest["MACD"],
            latest["MACD_signal"],
            latest["MACD_histogram"],
            latest["BB_upper"],
            latest["BB_middle"],
            latest["BB_lower"]
        ]
    })

    st.dataframe(
        summary_data,
        width="stretch",
        hide_index=True
    )

    # --------------------------------------------------
    # HISTORICAL DATA
    # --------------------------------------------------

    st.markdown("### Recent Historical Records")

    st.dataframe(
        stock.tail(20).sort_values(
            "Date",
            ascending=False
        ),
        width="stretch",
        hide_index=True
    )


  
# ==================================================
# FUNDAMENTAL ANALYSIS DASHBOARD
# ==================================================

elif page == "Fundamental Analysis":

    st.markdown(
        '<div class="main-title">Fundamental Analysis</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">'
        'Annual financial performance, profitability, '
        'growth and balance-sheet analysis of Indian equities.'
        '</div>',
        unsafe_allow_html=True
    )

    if fundamental_df.empty:

        st.error(
            "No fundamental data found. "
            "Check the fundamental_metrics table."
        )

        st.stop()

    # --------------------------------------------------
    # COMPANY SELECTION
    # --------------------------------------------------

    symbols = sorted(
        fundamental_df["Symbol"].dropna().unique()
    )

    selected_symbol = st.selectbox(
        "Select Company",
        symbols
    )

    company_data = fundamental_df[
        fundamental_df["Symbol"] == selected_symbol
    ].copy()

    company_data = company_data.sort_values("Period")

    latest = company_data.iloc[-1]
    if pd.isna(latest["Period"]):
       st.error("No valid financial reporting period found.")
       st.stop()

    # --------------------------------------------------
    # FORMATTING FUNCTIONS
    # --------------------------------------------------

    def format_crore(value):

        if pd.isna(value):
            return "N/A"

        return f"₹{value / 10000000:,.2f} Cr"

    def format_ratio_value(value):

        if pd.isna(value):
            return "N/A"

        return f"{value:.2f}x"

    def format_percentage(value):

        if pd.isna(value):
            return "N/A"

        return f"{value:+.2f}%"

    # --------------------------------------------------
    # COMPANY PROFILE
    # --------------------------------------------------

    st.markdown("### Company Profile")

    profile_col1, profile_col2, profile_col3 = st.columns(3)

    with profile_col1:

        st.markdown("**Sector**")
        st.write(latest.get("sector", "N/A"))

    with profile_col2:

        st.markdown("**Industry**")
        st.write(latest.get("industry", "N/A"))

    with profile_col3:

        st.markdown("**Financial Reporting Currency**")
        st.write(latest.get("Normalized_Currency", "N/A"))

    # --------------------------------------------------
    # KEY FINANCIAL METRICS
    # --------------------------------------------------

    st.markdown("### Latest Financial Performance")

    col1, col2, col3, col4 = st.columns(4)

    with col1:

        metric_card(
            "Operating Revenue",
            format_crore(latest.get("Revenue"))
        )

    with col2:

        metric_card(
            "Continuing Net Income",
            format_crore(
                latest.get("Net_Income_Continuing")
            )
        )

    with col3:

        metric_card(
            "Revenue Growth",
            format_percentage(
                latest.get("Revenue_Growth_Pct")
            )
        )

    with col4:

        metric_card(
            "Return on Equity",
            format_percentage(
                latest.get("ROE_Pct")
            )
        )

    st.caption(
        f"Latest available reporting period: "
        f"{latest['Period'].strftime('%d %b %Y')}"
    )

    st.divider()

    # --------------------------------------------------
    # REVENUE AND PROFIT TRENDS
    # --------------------------------------------------

    st.markdown("### Financial Performance Trends")

    chart_data = company_data.copy()

    chart_data["Revenue_Cr"] = (
        pd.to_numeric(
            chart_data["Revenue"],
            errors="coerce"
        ) / 10000000
    )

    chart_data["Continuing_Net_Income_Cr"] = (
        pd.to_numeric(
            chart_data["Net_Income_Continuing"],
            errors="coerce"
        ) / 10000000
    )

    chart_data["Financial_Year"] = (
        chart_data["Period"].dt.strftime("%Y-%m-%d")
    )

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:

        revenue_fig = px.line(
            chart_data,
            x="Financial_Year",
            y="Revenue_Cr",
            markers=True,
            title="Annual Operating Revenue",
            labels={
                "Financial_Year": "Financial Period",
                "Revenue_Cr": "Revenue (₹ Crore)"
            }
        )

        revenue_fig.update_layout(
            template="plotly_dark",
            height=380,
            paper_bgcolor="#0B1220",
            plot_bgcolor="#111C2E",
            font=dict(color="#E5E7EB")
        )

        st.plotly_chart(
            revenue_fig,
            width="stretch"
        )

    with chart_col2:

        profit_fig = px.bar(
            chart_data,
            x="Financial_Year",
            y="Continuing_Net_Income_Cr",
            title="Annual Continuing Net Income",
            labels={
                "Financial_Year": "Financial Period",
                "Continuing_Net_Income_Cr": "Net Income (₹ Crore)"
            }
        )

        profit_fig.update_layout(
            template="plotly_dark",
            height=380,
            paper_bgcolor="#0B1220",
            plot_bgcolor="#111C2E",
            font=dict(color="#E5E7EB")
        )

        st.plotly_chart(
            profit_fig,
            width="stretch"
        )

    st.divider()

    # --------------------------------------------------
    # PROFITABILITY ANALYSIS
    # --------------------------------------------------

    st.markdown("### Profitability Analysis")

    profitability_columns = [
        "Period",
        "Operating_Margin_Pct",
        "Net_Profit_Margin_Pct",
        "ROE_Pct",
        "ROA_Pct"
    ]

    available_profitability = [
        col for col in profitability_columns
        if col in company_data.columns
    ]

    profitability_data = company_data[
        available_profitability
    ].copy()

    profitability_data["Period"] = (
        profitability_data["Period"].dt.strftime("%Y")
    )

    st.dataframe(
        profitability_data.round(2),
        width="stretch",
        hide_index=True
    )

    # --------------------------------------------------
    # FINANCIAL HEALTH
    # --------------------------------------------------

    st.markdown("### Financial Health")

    health_col1, health_col2, health_col3 = st.columns(3)

    with health_col1:

        metric_card(
            "Total Assets",
            format_crore(latest.get("Total_Assets"))
        )

    with health_col2:

        metric_card(
            "Total Equity",
            format_crore(latest.get("Equity"))
        )

    with health_col3:

        metric_card(
            "Total Debt",
            format_crore(latest.get("Total_Debt"))
        )

    st.markdown("#### Debt-to-Equity")

    st.metric(
        "Debt-to-Equity Ratio",
        format_ratio_value(
            latest.get("Debt_To_Equity")
        )
    )

    st.info(
        "Debt-to-equity ratios should not be compared "
        "directly between banks and non-banking companies. "
        "Their balance-sheet structures are fundamentally different."
    )

    st.divider()

    # --------------------------------------------------
    # GROWTH ANALYSIS
    # --------------------------------------------------

    st.markdown("### Growth Analysis")

    growth_columns = [
        "Period",
        "Revenue_Growth_Pct",
        "Net_Profit_Growth_Pct",
        "Profit_Trend"
    ]

    available_growth = [
        col for col in growth_columns
        if col in company_data.columns
    ]

    growth_data = company_data[
        available_growth
    ].copy()

    growth_data["Period"] = (
        growth_data["Period"].dt.strftime("%Y")
    )

    st.dataframe(
        growth_data.round(2),
        width="stretch",
        hide_index=True
    )

    # --------------------------------------------------
    # DATA QUALITY AND COMPARABILITY
    # --------------------------------------------------

    st.markdown("### Research Notes & Data Quality")

    comparability_flag = latest.get(
        "Comparability_Flag"
    )

    if pd.notna(comparability_flag):

        if "Review:" in str(comparability_flag):

            st.warning(str(comparability_flag))

        else:

            st.info(str(comparability_flag))

    st.caption(
        "Financial statement values are normalized to INR "
        "using historical exchange rates where required. "
        "Missing financial values are not treated as zero."
    )

    st.caption(
        "Historical financial figures are sourced from Yahoo Finance "
        "and have not been independently audited. Current valuation "
        "profile fields are snapshots, not historical valuations."
    )

    # --------------------------------------------------
    # DOWNLOAD FINANCIAL DATA
    # --------------------------------------------------

    st.markdown("### Export Financial Data")

    download_data = company_data.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="Download Company Financial Data",
        data=download_data,
        file_name=f"{selected_symbol}_fundamental_analysis.csv",
        mime="text/csv"
    )

    st.caption(
        "For research and educational purposes only. "
        "This dashboard presents historical financial data "
        "and does not provide investment recommendations."
    )

# ==================================================
# 9. ADVANCED STOCK SCREENER
# ==================================================

elif page == "Stock Screener":

    st.markdown(
        '<div class="main-title">Advanced Stock Screener</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">'
        'Multi-factor Technical Screening & Equity Research'
        '</div>',
        unsafe_allow_html=True
    )

    screener = latest_data.copy()

    # --------------------------------------------------
    # SCREENING CONFIGURATION
    # --------------------------------------------------

    st.markdown("### Screening Parameters")

    st.caption(
        "Customize the thresholds used to evaluate companies."
    )

    col1, col2 = st.columns(2)

    with col1:

        min_return = st.slider(
            "Minimum 30-Day Return (%)",
            min_value=-20.0,
            max_value=30.0,
            value=5.0,
            step=1.0
        )

        min_volume_ratio = st.slider(
            "Minimum Volume Ratio",
            min_value=0.5,
            max_value=5.0,
            value=1.5,
            step=0.1
        )

        min_rsi = st.slider(
            "Minimum RSI",
            min_value=0,
            max_value=100,
            value=40,
            step=5
        )

        max_rsi = st.slider(
            "Maximum RSI",
            min_value=0,
            max_value=100,
            value=70,
            step=5
        )

    with col2:

        min_distance = st.slider(
            "Minimum Distance from 52-Week High (%)",
            min_value=-50,
            max_value=0,
            value=-10,
            step=1
        )

        max_volatility = st.slider(
            "Maximum Annualized Volatility (%)",
            min_value=5,
            max_value=100,
            value=50,
            step=5
        )

        min_daily_return = st.slider(
            "Minimum Daily Return (%)",
            min_value=-10.0,
            max_value=10.0,
            value=0.0,
            step=0.5
        )

        min_score = st.slider(
            "Minimum Screening Score",
            min_value=1,
            max_value=8,
            value=4,
            step=1
        )

    if min_rsi > max_rsi:

        st.error(
            "Minimum RSI cannot be greater than Maximum RSI."
        )

        st.stop()

    st.divider()

    # --------------------------------------------------
    # EIGHT SCREENING CONDITIONS
    # --------------------------------------------------

    screener["positive_daily_return"] = (
        screener["daily_return"] >= min_daily_return
    )

    screener["strong_30d_return"] = (
        screener["return_30d"] >= min_return
    )

    screener["high_volume"] = (
        screener["volume_ratio"] >= min_volume_ratio
    )

    screener["bullish_ma_trend"] = (
        screener["MA_50"] > screener["MA_200"]
    )

    screener["healthy_rsi"] = (
        screener["RSI_14"].between(
            min_rsi,
            max_rsi,
            inclusive="both"
        )
    )

    screener["positive_macd"] = (
        screener["MACD"] > screener["MACD_signal"]
    )

    screener["near_52w_high"] = (
        screener["distance_from_52w_high"] >= min_distance
    )

    screener["controlled_volatility"] = (
        screener["volatility_30d"] <= max_volatility
    )

    condition_columns = [
        "positive_daily_return",
        "strong_30d_return",
        "high_volume",
        "bullish_ma_trend",
        "healthy_rsi",
        "positive_macd",
        "near_52w_high",
        "controlled_volatility"
    ]

    # Missing indicator values should not receive points.

    screener["screening_score"] = (
        screener[condition_columns]
        .fillna(False)
        .astype(int)
        .sum(axis=1)
    )

    screener["qualified"] = (
        screener["screening_score"] >= min_score
    )

    screener = screener.sort_values(
        ["screening_score", "return_30d"],
        ascending=[False, False]
    )

    # --------------------------------------------------
    # SUMMARY METRICS
    # --------------------------------------------------

    st.markdown("### Screening Summary")

    qualified_count = screener["qualified"].sum()

    avg_score = screener["screening_score"].mean()

    top_score = screener["screening_score"].max()

    c1, c2, c3, c4 = st.columns(4)

    with c1:

        metric_card(
            "Companies Screened",
            str(len(screener))
        )

    with c2:

        metric_card(
            "Qualified Companies",
            str(qualified_count),
            "positive"
        )

    with c3:

        metric_card(
            "Average Score",
            f"{avg_score:.2f}/8"
        )

    with c4:

        metric_card(
            "Highest Score",
            f"{top_score}/8"
        )

    st.markdown("")

    # --------------------------------------------------
    # SCREENING RESULTS
    # --------------------------------------------------

    st.markdown("### Company Screening Results")

    screener_display = screener[
        [
            "Symbol",
            "Close",
            "daily_return",
            "return_30d",
            "volume_ratio",
            "RSI_14",
            "MACD",
            "MACD_signal",
            "volatility_30d",
            "distance_from_52w_high",
            "screening_score",
            "qualified"
        ]
    ].copy()

    screener_display.columns = [
        "Company",
        "Close (₹)",
        "Daily Return (%)",
        "30-Day Return (%)",
        "Volume Ratio",
        "RSI",
        "MACD",
        "MACD Signal",
        "Volatility (%)",
        "Distance from 52W High (%)",
        "Score (/8)",
        "Qualified"
    ]

    st.dataframe(
        screener_display.round(2),
       width="stretch",
        hide_index=True
    )

    # --------------------------------------------------
    # SCORE COMPARISON
    # --------------------------------------------------

    st.markdown("### Technical Screening Score")

    score_fig = px.bar(
        screener,
        x="Symbol",
        y="screening_score",
        color="screening_score",
        text="screening_score",
        color_continuous_scale=[
            "#F87171",
            "#F59E0B",
            "#2DD4BF"
        ],
        range_y=[0, 8],
        title="Company Score Comparison"
    )

    score_fig.update_layout(
        template="plotly_dark",
        height=400,
        paper_bgcolor="#0B1220",
        plot_bgcolor="#111C2E",
        coloraxis_showscale=False,
        xaxis_title="Company",
        yaxis_title="Screening Score",
        font=dict(color="#E5E7EB")
    )

    st.plotly_chart(
        score_fig,
        width="stretch"
    )

    # --------------------------------------------------
    # CONDITION-WISE ANALYSIS
    # --------------------------------------------------

    st.markdown("### Condition-Wise Analysis")

    condition_labels = {
        "positive_daily_return": "Positive Daily Return",
        "strong_30d_return": "30-Day Return Threshold",
        "high_volume": "High Trading Volume",
        "bullish_ma_trend": "MA50 Above MA200",
        "healthy_rsi": "RSI Within Selected Range",
        "positive_macd": "MACD Above Signal",
        "near_52w_high": "Near 52-Week High",
        "controlled_volatility": "Volatility Within Limit"
    }

    condition_summary = pd.DataFrame({
        "Condition": [
            condition_labels[column]
            for column in condition_columns
        ],
        "Companies Passing": [
            int(
                screener[column]
                .fillna(False)
                .sum()
            )
            for column in condition_columns
        ]
    })

    condition_fig = px.bar(
        condition_summary,
        x="Condition",
        y="Companies Passing",
        text="Companies Passing",
        title="Companies Passing Each Screening Condition"
    )

    condition_fig.update_layout(
        template="plotly_dark",
        height=400,
        paper_bgcolor="#0B1220",
        plot_bgcolor="#111C2E",
        xaxis_title="Screening Condition",
        yaxis_title="Number of Companies",
        font=dict(color="#E5E7EB")
    )

    st.plotly_chart(
        condition_fig,
        width="stretch"
    )

    # --------------------------------------------------
    # QUALIFIED COMPANIES
    # --------------------------------------------------

    st.markdown("### Qualified Companies")

    qualified_df = screener[
        screener["qualified"]
    ].copy()

    if qualified_df.empty:

        st.info(
            "No companies currently meet the selected "
            "minimum screening score. Try adjusting "
            "the screening parameters."
        )

    else:

        st.dataframe(
            qualified_df[
                [
                    "Symbol",
                    "Close",
                    "return_30d",
                    "RSI_14",
                    "MACD",
                    "volatility_30d",
                    "screening_score"
                ]
            ].round(2),
            width="stretch",
            hide_index=True
        )

        qualified_csv = qualified_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            label="Download Qualified Companies",
            data=qualified_csv,
            file_name="qualified_equity_companies.csv",
            mime="text/csv"
        )

    st.divider()

    st.caption(
        "Research tool only. Screening scores are rule-based "
        "descriptions of historical technical conditions. "
        "They do not predict future returns or constitute "
        "investment recommendations."
    )

# ==================================================
# 11. FOOTER
# ==================================================

st.divider()

st.markdown(
    """
    <div style="
        text-align:center;
        color:#64748B;
        font-size:12px;
        padding:10px;
    ">
        EQUITY INTELLIGENCE PLATFORM
        <br>
        Historical Market Data | Technical Analytics | Stock Screening
        <br>
        For Research and Educational Purposes
    </div>
    """,
    unsafe_allow_html=True
)
