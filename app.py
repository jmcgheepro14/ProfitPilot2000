import os
from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from market_engine import fetch_data, add_indicators, score_setup
from risk_engine import calculate_position, shares_needed_for_profit, profit_from_trade

APP_TITLE = "ProfitPilot200"
JOURNAL_FILE = "trade_journal.csv"

st.set_page_config(page_title=APP_TITLE, layout="wide")
st.title("ProfitPilot200 — $200 Daily Trade Calculator")
st.caption("Built for small daily gains, strict risk, and paper-trading discipline. No profit is guaranteed.")

with st.sidebar:
    st.header("Daily Plan")
    daily_goal = st.number_input("Daily profit goal", min_value=1.0, value=200.0, step=25.0)
    account_size = st.number_input("Trading account size", min_value=100.0, value=5000.0, step=100.0)
    risk_pct = st.slider("Risk per trade (%)", min_value=0.1, max_value=5.0, value=1.0, step=0.1)
    max_daily_loss = st.number_input("Max daily loss", min_value=1.0, value=150.0, step=25.0)
    ticker = st.text_input("Ticker", value="AAPL").upper().strip()
    interval = st.selectbox("Chart interval", ["1m", "2m", "5m", "15m", "30m", "60m", "1d"], index=2)
    period = st.selectbox("Lookback", ["1d", "5d", "1mo", "3mo", "6mo", "1y"], index=1)
    refresh = st.button("Refresh Data")

@st.cache_data(ttl=60)
def load_market_data(symbol, period_value, interval_value):
    return fetch_data(symbol, period=period_value, interval=interval_value)

raw = load_market_data(ticker, period, interval)
if raw.empty:
    st.error("No market data came back. Try another ticker or a wider lookback.")
    st.stop()

df = add_indicators(raw)
setup = score_setup(df)
latest_price = float(df["Close"].iloc[-1])

col1, col2, col3, col4 = st.columns(4)
col1.metric("Latest Price", f"${latest_price:,.2f}")
col2.metric("Setup Score", f"{setup['score']}/100")
col3.metric("Bias", setup["bias"])
col4.metric("ATR", f"${setup['levels'].get('atr', 0):.2f}")

fig = go.Figure()
fig.add_trace(go.Candlestick(x=df.index, open=df["Open"], high=df["High"], low=df["Low"], close=df["Close"], name="Price"))
for line in ["EMA_9", "EMA_21", "EMA_50", "VWAP"]:
    fig.add_trace(go.Scatter(x=df.index, y=df[line], mode="lines", name=line))
fig.update_layout(height=520, xaxis_rangeslider_visible=False, margin=dict(l=10, r=10, t=30, b=10))
st.plotly_chart(fig, use_container_width=True)

left, right = st.columns([1, 1])

with left:
    st.subheader("Signal Read")
    for reason in setup["reasons"]:
        st.write("• " + reason)

    st.subheader("Auto Levels")
    levels = setup["levels"]
    st.write(f"Suggested entry: ${levels['entry']:.2f}")
    st.write(f"Suggested stop: ${levels['stop']:.2f}")
    st.write(f"Suggested target: ${levels['target']:.2f}")

with right:
    st.subheader("Trade Calculator")
    direction = st.selectbox("Direction", ["Long", "Short"])
    entry = st.number_input("Entry", min_value=0.01, value=float(levels["entry"]), step=0.01, format="%.2f")
    stop = st.number_input("Stop", min_value=0.01, value=float(levels["stop"]), step=0.01, format="%.2f")
    target = st.number_input("Target", min_value=0.01, value=float(levels["target"]), step=0.01, format="%.2f")

    pos = calculate_position(account_size, risk_pct, entry, stop, target)
    needed = shares_needed_for_profit(daily_goal, entry, target)

    st.metric("Suggested Shares by Risk", f"{pos.shares:,}")
    st.metric("Capital Required", f"${pos.capital_required:,.2f}")
    st.metric("Risk on Trade", f"${pos.dollar_risk:,.2f}")
    st.metric("Potential Profit", f"${pos.potential_profit:,.2f}")
    st.metric("Reward/Risk", f"{pos.reward_to_risk:.2f}:1")
    st.info(f"To hit ${daily_goal:,.0f} on this move, you would need about {needed:,} shares. Only take it if that fits your risk limit.")

st.divider()
st.subheader("Daily Journal")

if os.path.exists(JOURNAL_FILE):
    journal = pd.read_csv(JOURNAL_FILE)
else:
    journal = pd.DataFrame(columns=["date", "ticker", "direction", "shares", "entry", "exit", "profit", "notes"])

today = datetime.now().strftime("%Y-%m-%d")
today_journal = journal[journal["date"] == today] if not journal.empty else journal
realized_today = float(today_journal["profit"].sum()) if not today_journal.empty else 0.0
remaining = daily_goal - realized_today

j1, j2, j3 = st.columns(3)
j1.metric("Realized Today", f"${realized_today:,.2f}")
j2.metric("Remaining to Goal", f"${max(remaining, 0):,.2f}")
j3.metric("Daily Stop", "HIT" if realized_today <= -abs(max_daily_loss) else "OK")

if realized_today >= daily_goal:
    st.success("Daily goal hit. Best move is usually to stop trading and protect the win.")
elif realized_today <= -abs(max_daily_loss):
    st.error("Daily loss limit hit. Stop trading for the day.")
else:
    st.warning("Goal not hit yet. Only take high-quality setups with defined stops.")

with st.form("journal_form"):
    c1, c2, c3, c4 = st.columns(4)
    j_ticker = c1.text_input("Trade ticker", value=ticker).upper().strip()
    j_direction = c2.selectbox("Trade direction", ["Long", "Short"], key="journal_dir")
    j_shares = c3.number_input("Shares", min_value=1, value=max(pos.shares, 1), step=1)
    j_entry = c4.number_input("Trade entry", min_value=0.01, value=entry, step=0.01, format="%.2f")

    c5, c6 = st.columns([1, 3])
    j_exit = c5.number_input("Exit", min_value=0.01, value=target, step=0.01, format="%.2f")
    notes = c6.text_input("Notes", value="Followed setup and risk plan")
    submitted = st.form_submit_button("Save Paper Trade")

    if submitted:
        pnl = profit_from_trade(j_shares, j_entry, j_exit, j_direction)
        new_row = pd.DataFrame([{
            "date": today,
            "ticker": j_ticker,
            "direction": j_direction,
            "shares": j_shares,
            "entry": j_entry,
            "exit": j_exit,
            "profit": pnl,
            "notes": notes,
        }])
        journal = pd.concat([journal, new_row], ignore_index=True)
        journal.to_csv(JOURNAL_FILE, index=False)
        st.success(f"Saved trade. P/L: ${pnl:,.2f}")

if not journal.empty:
    st.dataframe(journal.sort_values("date", ascending=False), use_container_width=True)

st.caption("Use paper trading first. This tool calculates risk and setup quality; it does not place trades or guarantee outcomes.")
