import math

import pandas as pd
import yfinance as yf

from config import (
    ATR_PERIOD, EARNINGS_WINDOW_DAYS, MARKET_MA, MARKET_TICKER, RSI_PERIOD,
)


# ---------- Data ----------

def download(tickers, **kwargs):
    """Daily candles for many tickers. Always returns (ticker, field) MultiIndex columns."""
    return yf.download(
        tickers=sorted(set(tickers)),
        interval="1d",
        group_by="ticker",
        progress=False,
        auto_adjust=False,
        **kwargs,
    )


def ticker_candles(bulk_data, ticker):
    """One ticker's candles with incomplete rows dropped, or None if it has no data."""
    if bulk_data.empty or ticker not in bulk_data.columns.get_level_values(0):
        return None
    df = bulk_data[ticker].dropna()
    return None if df.empty else df


def earnings_dates(ticker):
    """Past and upcoming earnings dates (as plain dates). Empty for ETFs or if Yahoo has none."""
    try:
        df = yf.Ticker(ticker).get_earnings_dates(limit=60)
    except Exception as e:
        print(f"No earnings dates for {ticker}: {e}")
        return pd.DatetimeIndex([])
    if df is None or df.empty:
        return pd.DatetimeIndex([])
    return pd.DatetimeIndex(df.index.tz_localize(None).normalize()).sort_values()


def has_earnings_soon(dates, scan_date):
    """True if earnings fall on the scan date (after-close reports gap the next morning) or in the holding window."""
    start = pd.Timestamp(scan_date).normalize()
    end = start + pd.Timedelta(days=EARNINGS_WINDOW_DAYS)
    return bool(((dates >= start) & (dates <= end)).any())


# ---------- Indicators ----------

def rsi(close, period):
    """Wilder's RSI."""
    delta = close.diff()
    avg_gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    avg_loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    rs = avg_gain / avg_loss
    return (100 - 100 / (1 + rs)).where(avg_loss > 0, 100.0)


def atr(df, period):
    """Wilder's Average True Range."""
    prev_close = df["Close"].shift()
    true_range = pd.concat([
        df["High"] - df["Low"],
        (df["High"] - prev_close).abs(),
        (df["Low"] - prev_close).abs(),
    ], axis=1).max(axis=1)
    return true_range.ewm(alpha=1 / period, adjust=False).mean()


def add_indicators(df, config):
    """
    Add every column the strategy needs. Each row only uses data up to that day,
    so the backtest can compute this once and read any past row without peeking ahead.
    """
    df = df.copy()
    close = df["Close"]
    df["maShort"] = close.rolling(config["maShort"]).mean()
    df["maLong"] = close.rolling(config["maLong"]).mean()
    df["rsi"] = rsi(close, RSI_PERIOD)
    df["atr"] = atr(df, ATR_PERIOD)
    df["pullbackLow"] = df["Low"].rolling(config["pullbackDays"]).min()
    df["pullbackStartClose"] = close.shift(config["pullbackDays"] - 1)
    return df


def market_uptrend(bulk_data):
    """Series of True/False by date: SPY close above its 200-day MA."""
    spy = ticker_candles(bulk_data, MARKET_TICKER)
    if spy is None:
        return pd.Series(dtype=bool)
    return spy["Close"] > spy["Close"].rolling(MARKET_MA).mean()


# ---------- Strategy ----------

def calc_position_size(entry, stop, config):
    """Whole shares sized by risk, capped so the position never costs more than the balance."""
    risk_per_share = entry - stop
    if risk_per_share <= 0 or entry <= 0:
        return 0
    balance = config["accountBalance"]
    by_risk = math.floor(balance * config["riskPerTrade"] / risk_per_share)
    by_balance = math.floor(balance / entry)
    return max(0, min(by_risk, by_balance))


def setup_from_row(row, config):
    """Check one day's indicator row for a setup. Returns {entry, stop, target, shares, rsi} or None."""
    # Uptrend: close > short MA > long MA (False while the MAs are still NaN)
    if not (row["Close"] > row["maShort"] > row["maLong"]):
        return None

    # Pullback
    if config["rsiMax"] > 0:
        if not row["rsi"] <= config["rsiMax"]:
            return None
    elif not row["Close"] < row["pullbackStartClose"]:
        return None

    entry = round(float(row["Close"]), 2)
    stop = float(row["pullbackLow"])
    if config["atrStopMult"] > 0:
        # Don't let the stop sit inside normal daily noise.
        stop = min(stop, entry - config["atrStopMult"] * float(row["atr"]))
    stop = round(stop, 2)
    target = round(entry + (entry - stop) * config["minRewardRisk"], 2)
    shares = calc_position_size(entry, stop, config)
    if shares < 1:
        return None
    return {"entry": entry, "stop": stop, "target": target, "shares": shares, "rsi": round(float(row["rsi"]), 1)}


def pick_signals(candidates, slots):
    """Keep at most `slots` signals, deepest pullback (lowest RSI) first."""
    if slots <= 0:
        return []
    return sorted(candidates, key=lambda s: s["rsi"])[:slots]


def run_scan(config, slots=None, exclude=()):
    """
    Scan the watchlist as of the latest candle.
    slots: how many new signals are allowed. exclude: tickers that already have an open signal.
    """
    print("Downloading data from Yahoo Finance...")
    # 2y of history so MA periods up to ~400 days have enough candles.
    bulk_data = download(list(config["watchlist"]) + [MARKET_TICKER], period="2y")
    if bulk_data.empty:
        return []

    if config["useMarketFilter"]:
        market = market_uptrend(bulk_data)
        if market.empty or not market.iloc[-1]:
            print("Market filter: SPY is below its 200-day MA, no new signals.")
            return []

    candidates = []
    for ticker in config["watchlist"]:
        if ticker in exclude:
            continue
        try:
            df = ticker_candles(bulk_data, ticker)
            if df is None or len(df) < config["maLong"]:
                continue
            last = add_indicators(df, config).iloc[-1]
            setup = setup_from_row(last, config)
            if not setup:
                continue
            if config["avoidEarnings"] and has_earnings_soon(earnings_dates(ticker), last.name):
                print(f"Skipping {ticker}: earnings inside the holding window")
                continue
            candidates.append({"ticker": ticker, **setup})
        except Exception as e:
            print(f"Error scanning {ticker}: {e}")

    if slots is None:
        slots = config["maxOpenTrades"]
    return pick_signals(candidates, slots)


if __name__ == "__main__":
    from config import DEFAULT_CONFIG
    for signal in run_scan(DEFAULT_CONFIG):
        print(signal)
