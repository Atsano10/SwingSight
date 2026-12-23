import pandas as pd

from config import BACKTEST_MONTHS, DEFAULT_CONFIG, MARKET_TICKER
from resolver import check_outcome
from scanner import (
    add_indicators, download, earnings_dates, has_earnings_soon,
    market_uptrend, pick_signals, setup_from_row, ticker_candles,
)


def run_backtest(config, months=BACKTEST_MONTHS):
    """
    Replay the live process: scan every Monday and Wednesday over the last `months`,
    with the same filters, sizing, max-open-trades rule, and next-day-open fills.
    """
    window_start = pd.Timestamp.today().normalize() - pd.DateOffset(months=months)
    # Extra history before the window so the long MA is ready on day one.
    data_start = window_start - pd.DateOffset(years=2)

    print(f"Downloading data from Yahoo Finance since {data_start.date()}...")
    bulk_data = download(list(config["watchlist"]) + [MARKET_TICKER], start=data_start.date().isoformat())
    if bulk_data.empty:
        return []

    # Indicators computed once per ticker; each row only uses past data, so no peeking ahead.
    candles, indicators, earnings = {}, {}, {}
    for ticker in config["watchlist"]:
        df = ticker_candles(bulk_data, ticker)
        if df is None:
            continue
        candles[ticker] = df
        indicators[ticker] = add_indicators(df, config)
        if config["avoidEarnings"]:
            earnings[ticker] = earnings_dates(ticker)

    market = market_uptrend(bulk_data)
    trading_days = ticker_candles(bulk_data, MARKET_TICKER).index
    scan_dates = [d for d in trading_days if d >= window_start and d.weekday() in (0, 2)]  # Mon, Wed

    trades = []
    for scan_date in scan_dates:
        if config["useMarketFilter"] and not market.get(scan_date, False):
            continue

        # A trade takes a slot from its signal date until it exits (or forever if still open).
        open_trades = [t for t in trades if t["exitDate"] is None or pd.Timestamp(t["exitDate"]) > scan_date]
        slots = config["maxOpenTrades"] - len(open_trades)
        if slots <= 0:
            continue
        open_tickers = {t["ticker"] for t in open_trades}

        candidates = []
        for ticker, ind in indicators.items():
            if ticker in open_tickers or scan_date not in ind.index:
                continue
            setup = setup_from_row(ind.loc[scan_date], config)
            if not setup:
                continue
            if config["avoidEarnings"] and has_earnings_soon(earnings[ticker], scan_date):
                continue
            candidates.append({"ticker": ticker, "entryDate": str(scan_date.date()), **setup})

        for trade in pick_signals(candidates, slots):
            result = check_outcome(
                candles[trade["ticker"]], scan_date, trade["stop"], trade["target"], trade["shares"],
            ) or {"outcome": "OPEN", "fillPrice": None, "exitDate": None, "exitPrice": None, "profitLoss": 0}
            trades.append({**trade, **result})

    trades.sort(key=lambda t: t["entryDate"], reverse=True)
    return trades


def summarize(trades):
    df = pd.DataFrame([t for t in trades if t["outcome"] != "OPEN"])
    if df.empty:
        return "No closed trades."
    pl = df.sort_values("exitDate")["profitLoss"]
    equity = pl.cumsum()
    max_dd = (equity.cummax().clip(lower=0) - equity).max()
    gains, losses = pl[pl > 0].sum(), -pl[pl < 0].sum()
    counts = df["outcome"].value_counts()
    return (
        f"Trades: {len(df)}  " + "  ".join(f"{k}: {counts.get(k, 0)}" for k in ["WIN", "LOSS", "EXPIRED"]) + "\n"
        f"Win rate: {(pl > 0).mean():.1%}  Avg/trade: ${pl.mean():.2f}  "
        f"Profit factor: {gains / losses if losses else float('inf'):.2f}\n"
        f"Total P/L: ${pl.sum():.2f}  Max drawdown: ${max_dd:.2f}"
    )


if __name__ == "__main__":
    results = run_backtest(DEFAULT_CONFIG)
    print(summarize(results))
