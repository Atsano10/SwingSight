import sqlite3

import pandas as pd
import yfinance as yf

from config import TRADE_EXPIRATION_DAYS
from scanner import download, ticker_candles


def check_outcome(candles, signal_date, stop, target, shares, expiration_days=TRADE_EXPIRATION_DAYS):
    """
    Simulate the trade on the candles after signal_date. Returns a dict with outcome
    WIN / LOSS / EXPIRED, or None if the trade is still open.

    - Scans run after the close, so you buy at the NEXT day's open (fillPrice).
    - If one candle touches both stop and target we count it as a LOSS (a daily
      candle can't tell us which came first).
    - If price gaps past a level at the open, we exit at the open, since that's the
      price you would actually have gotten.
    """
    future = candles[candles.index > pd.Timestamp(signal_date)].head(expiration_days)
    if future.empty:
        return None
    fill_price = round(float(future["Open"].iloc[0]), 2)

    for dt, candle in future.iterrows():
        if candle["Low"] <= stop:
            exit_price, outcome = min(stop, float(candle["Open"])), "LOSS"
            break
        if candle["High"] >= target:
            exit_price, outcome = max(target, float(candle["Open"])), "WIN"
            break
    else:
        if len(future) < expiration_days:
            return None
        dt = future.index[-1]
        exit_price, outcome = float(future["Close"].iloc[-1]), "EXPIRED"

    exit_price = round(exit_price, 2)
    return {
        "outcome": outcome,
        "fillPrice": fill_price,
        "exitDate": str(dt.date()),
        "exitPrice": exit_price,
        "profitLoss": round((exit_price - fill_price) * shares, 2),
    }


def split_factor(ticker, since):
    """
    Yahoo rewrites old prices after a stock split (e.g. after an 8:1 split, a $1,960
    close shows up as $245). Our saved entry/stop/target/shares are in the prices of the
    signal date, so return the factor to multiply today's candles by to match them.
    """
    splits = yf.Ticker(ticker).splits
    if splits.empty:
        return 1.0
    split_dates = splits.index.tz_localize(None).normalize()
    later = splits[split_dates > pd.Timestamp(since)]
    return float(later.prod()) if not later.empty else 1.0


def resolve_scan_results(db_path):
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            "SELECT id, date, ticker, stop, target, shares FROM scan_results WHERE outcome IS NULL"
        ).fetchall()
        if not rows:
            return

        # Download from the oldest open signal so every signal's follow-up candles are included.
        oldest = min(r[1] for r in rows)
        bulk_data = download({r[2] for r in rows}, start=oldest)

        for id_, date, ticker, stop, target, shares in rows:
            try:
                candles = ticker_candles(bulk_data, ticker)
                if candles is None:
                    continue
                factor = split_factor(ticker, date)
                if factor != 1.0:
                    candles = candles[["Open", "High", "Low", "Close"]] * factor
                result = check_outcome(candles, date, stop, target, shares)
                if result:
                    conn.execute(
                        "UPDATE scan_results SET outcome=?, fill_price=?, profit_loss=?, exit_date=?, exit_price=? WHERE id=?",
                        (result["outcome"], result["fillPrice"], result["profitLoss"],
                         result["exitDate"], result["exitPrice"], id_),
                    )
            except Exception as e:
                print(f"Error resolving {ticker}: {e}")
        conn.commit()
    finally:
        conn.close()
