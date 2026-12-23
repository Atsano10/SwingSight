# SwingSight

A full-stack swing trading signal generator with automated scanning, backtesting, and portfolio tracking.

## Overview

SwingSight scans a watchlist of stocks using technical analysis to identify swing trade setups. It runs on a schedule, tracks trade outcomes automatically, and provides a web dashboard for monitoring signals and portfolio performance.

**Strategy logic:**
- Uptrend: price > 50-day MA > 200-day MA
- Pullback: RSI(2) at or below 10 (deep short-term dip)
- Market filter: no new buys while SPY is below its 200-day MA
- Earnings filter: skip tickers that report earnings during the holding window
- Stop at the lowest low of the last 7 days, but at least 1× ATR(14) below entry; target at 2× the risk
- Whole-share position sizing based on risk per trade, capped at the account balance; max open trades enforced (lowest RSI first), one open signal per ticker
- Signals are bought at the next day's open; exits: target hit (WIN), stop hit (LOSS), or 21-day expiration (EXPIRED)

All filters can be changed or turned off in the settings modal.

---

## Tech Stack

| Layer | Technologies |
|---|---|
| Frontend | React 19, Vite, React Router, Recharts |
| Auth | Supabase (email/password + Google OAuth) |
| Backend | FastAPI, APScheduler, yfinance, pandas |
| Database | SQLite (trade signals, config, balance history) |

---

## Features

- **Automated scanning** — runs every Monday & Wednesday at 4:30 PM ET via APScheduler
- **Backtesting engine** — replays your saved settings on every Mon/Wed scan over the last 10 years, with win rate, profit factor and max drawdown
- **Trade resolution** — weekday job at 5 PM ET that closes open trades and records WIN/LOSS/EXPIRED outcomes
- **Configurable strategy** — adjust account balance, risk %, reward:risk ratio, MA periods, and pullback window from the UI
- **Portfolio chart** — line chart of account balance over time
- **Protected routes** — all pages require authentication

---

## Project Structure

```
SwingSight/
├── frontend/                  # React + Vite app
│   └── src/
│       ├── pages/             # Login, Signup, Signals, Analysis
│       ├── components/        # TradeTable, ConfigGraph, ProtectedRoute
│       ├── context/           # Supabase auth context
│       └── lib/               # Supabase client
└── swing_trader/              # Python backend
    ├── api/
    │   └── app.py             # FastAPI routes + scheduler
    ├── scanner.py             # Live signal detection
    ├── backtest.py            # Historical simulation engine
    ├── resolver.py            # Trade outcome resolution
    ├── config.py              # Default strategy settings + backtest window
    └── data/
        └── trades.db          # SQLite database (created on first run, not committed)
```

---

## Getting Started

### Prerequisites

- Node.js 18+
- Python 3.11+
- A [Supabase](https://supabase.com) project (for auth)

### Backend

```bash
cd swing_trader
pip install -r requirements.txt
uvicorn api.app:app --reload
```

The API will be available at `http://localhost:8000`.

### Frontend

Create `frontend/.env`:

```env
VITE_SUPABASE_URL=your_supabase_project_url
VITE_SUPABASE_ANON_KEY=your_supabase_anon_key
VITE_API_URL=http://localhost:8000
```

Then:

```bash
cd frontend
npm install
npm run dev
```

The app will be available at `http://localhost:5173`.

---

## API Endpoints

| Method | Route | Description |
|---|---|---|
| `POST` | `/api/scans` | Run a live scan now and save today's signals |
| `GET` | `/api/scan-results` | Fetch all historical scan results |
| `POST` | `/api/resolve` | Trigger outcome resolution for pending trades |
| `GET` | `/api/backtests` | Run and return backtest results |
| `GET` | `/api/config` | Get current strategy configuration |
| `POST` | `/api/config` | Update strategy parameters (records a balance point if the balance changed) |
| `GET` | `/api/balance` | Get balance history |

---

## Default Configuration

| Parameter | Value |
|---|---|
| Account balance | $2,000 |
| Risk per trade | 5% |
| Reward:risk ratio | 2.0 |
| Short MA | 50-day |
| Long MA | 200-day |
| Pullback (RSI(2) max) | 10 |
| Stop window / ATR floor | 7 days / 1× ATR(14) |
| Market filter (SPY > 200 MA) | On |
| Skip earnings | On |
| Trade expiration | 21 days |

The watchlist includes 21 large-cap and sector tickers: AAPL, MSFT, GOOGL, AMZN, META, NVDA, AMD, XOM, CVX, TSLA, DIS, NFLX, SPY, COST, QBTS, SNDK, AVGO, SNOW, TSM, NOK, VST.

---

## License 

MIT

---
