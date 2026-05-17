# ProfitPilot200

A personal trading calculation dashboard designed around a $200 daily profit target with strict risk control. It does **not** guarantee profits. It helps you calculate position size, risk/reward, technical setup quality, and daily progress.

## What it does
- Pulls live/recent market data with yfinance
- Tracks a $200 daily profit goal
- Calculates position size based on account size, risk percentage, entry, stop, and target
- Scores trade setups using trend, RSI, MACD, volume, VWAP, and ATR
- Shows suggested entry/stop/target zones
- Includes a paper trade journal saved locally to CSV
- Includes a daily guardrail so you can stop when target or max loss is hit

## Install

```bash
cd ProfitPilot200
python -m venv .venv
```

Windows:
```bash
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Mac/Linux:
```bash
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Important
This is educational software, not financial advice. Real trading can lose money quickly. Start with paper trading.
