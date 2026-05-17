import numpy as np
import pandas as pd
import yfinance as yf


def fetch_data(ticker: str, period: str = "5d", interval: str = "5m") -> pd.DataFrame:
    ticker = ticker.strip().upper()
    if not ticker:
        return pd.DataFrame()
    df = yf.download(ticker, period=period, interval=interval, progress=False, auto_adjust=True)
    if df.empty:
        return df
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [c[0] for c in df.columns]
    df = df.dropna().copy()
    return df


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    out = df.copy()
    close = out["Close"]
    high = out["High"]
    low = out["Low"]
    volume = out["Volume"]

    out["EMA_9"] = close.ewm(span=9, adjust=False).mean()
    out["EMA_21"] = close.ewm(span=21, adjust=False).mean()
    out["EMA_50"] = close.ewm(span=50, adjust=False).mean()

    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)
    out["RSI"] = 100 - (100 / (1 + rs))

    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    out["MACD"] = ema12 - ema26
    out["MACD_SIGNAL"] = out["MACD"].ewm(span=9, adjust=False).mean()

    tr1 = high - low
    tr2 = (high - close.shift()).abs()
    tr3 = (low - close.shift()).abs()
    out["ATR"] = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1).rolling(14).mean()

    typical = (high + low + close) / 3
    out["VWAP"] = (typical * volume).cumsum() / volume.replace(0, np.nan).cumsum()
    out["VOL_AVG_20"] = volume.rolling(20).mean()
    return out.dropna()


def score_setup(df: pd.DataFrame) -> dict:
    if df.empty or len(df) < 60:
        return {"score": 0, "bias": "No trade", "reasons": ["Not enough data yet."], "levels": {}}

    last = df.iloc[-1]
    prev = df.iloc[-2]
    price = float(last["Close"])
    atr = float(last["ATR"])
    score = 0
    reasons = []

    if last["EMA_9"] > last["EMA_21"] > last["EMA_50"]:
        score += 25
        reasons.append("Trend is stacked bullish: EMA 9 > EMA 21 > EMA 50.")
    elif last["EMA_9"] < last["EMA_21"] < last["EMA_50"]:
        score -= 25
        reasons.append("Trend is stacked bearish: EMA 9 < EMA 21 < EMA 50.")
    else:
        reasons.append("Trend is mixed, so setup quality is weaker.")

    if 45 <= last["RSI"] <= 68:
        score += 15
        reasons.append("RSI is in a healthy bullish range without being too extended.")
    elif last["RSI"] > 75:
        score -= 10
        reasons.append("RSI is stretched, so chasing is risky.")
    elif last["RSI"] < 35:
        score -= 10
        reasons.append("RSI is weak; wait for confirmation.")

    if last["MACD"] > last["MACD_SIGNAL"] and prev["MACD"] <= prev["MACD_SIGNAL"]:
        score += 20
        reasons.append("Fresh MACD bullish crossover.")
    elif last["MACD"] > last["MACD_SIGNAL"]:
        score += 10
        reasons.append("MACD is bullish.")
    else:
        score -= 5
        reasons.append("MACD is not confirming bullish momentum.")

    if price > last["VWAP"]:
        score += 15
        reasons.append("Price is above VWAP, which favors long setups intraday.")
    else:
        score -= 10
        reasons.append("Price is below VWAP, so long setups need caution.")

    if last["Volume"] > last["VOL_AVG_20"]:
        score += 15
        reasons.append("Volume is above its 20-bar average.")
    else:
        reasons.append("Volume is not strongly confirming the move.")

    score = max(-100, min(100, score))
    if score >= 60:
        bias = "Long watchlist"
    elif score <= -45:
        bias = "Avoid long / possible short bias"
    else:
        bias = "Wait"

    stop = max(price - atr, 0.01)
    target = price + (2 * atr)
    levels = {
        "entry": price,
        "stop": stop,
        "target": target,
        "atr": atr,
    }
    return {"score": score, "bias": bias, "reasons": reasons, "levels": levels}
