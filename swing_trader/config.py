# Single source of truth for strategy defaults.
# The API loads these, then overrides them with whatever the user saved in the DB.

DEFAULT_CONFIG = {
    "accountBalance": 2000.0,
    "riskPerTrade": 0.05,     # 5% of balance risked per trade
    "minRewardRisk": 2.0,     # 2:1 reward/risk ratio
    "maxOpenTrades": 5,       # Max signals open at once
    "pullbackDays": 7,        # Stop goes under the lowest low of this many days
    "maShort": 50,            # Short moving average
    "maLong": 200,            # Long moving average

    # Signal filters (see the 2026-12-23 strategy research)
    "rsiMax": 10.0,           # Pullback = RSI(2) at or below this. 0 = old rule (close < close pullbackDays ago)
    "atrStopMult": 1.0,       # Stop at least this many ATR(14) below entry. 0 = off
    "useMarketFilter": True,  # Only buy when SPY closes above its 200-day MA
    "avoidEarnings": True,    # Skip a ticker if it reports earnings during the holding window

    "watchlist": [
        "AAPL", "MSFT", "GOOGL", "AMZN", "META",
        "NVDA", "AMD", "XOM", "CVX", "TSLA",
        "DIS", "NFLX", "SPY", "COST", "QBTS",
        "SNDK", "AVGO", "SNOW", "TSM", "NOK",
        "VST",
    ],
}

TRADE_EXPIRATION_DAYS = 21    # Trading days before an open trade expires
EARNINGS_WINDOW_DAYS = 31     # Calendar days covering the 21-trading-day holding window

RSI_PERIOD = 2
ATR_PERIOD = 14
MARKET_TICKER = "SPY"
MARKET_MA = 200

# Backtest: replay the live Mon/Wed scans over this many months.
BACKTEST_MONTHS = 120
