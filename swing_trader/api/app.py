import datetime
import json
import os
import sqlite3
import sys
import threading
from contextlib import asynccontextmanager
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, model_validator

from backtest import run_backtest
from config import DEFAULT_CONFIG
from resolver import resolve_scan_results
from scanner import run_scan

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "trades.db")
MARKET_TZ = ZoneInfo("America/New_York")


def market_today():
    """Today's date in New York, so dates match the trading day no matter where the server runs."""
    return datetime.datetime.now(MARKET_TZ).date().isoformat()


# ---------- Database ----------

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS config (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        CREATE TABLE IF NOT EXISTS balance_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            balance REAL
        );
        CREATE TABLE IF NOT EXISTS scan_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            ticker TEXT,
            entry REAL,
            stop REAL,
            target REAL,
            shares REAL,
            outcome TEXT,
            profit_loss REAL,
            exit_date TEXT,
            exit_price REAL
        );
    """)
    # Columns added after the first version of the table
    columns = {row[1] for row in conn.execute("PRAGMA table_info(scan_results)")}
    if "fill_price" not in columns:
        conn.execute("ALTER TABLE scan_results ADD COLUMN fill_price REAL")
    conn.commit()
    conn.close()


def load_config():
    """Defaults, overridden by saved values (cast back to the default's type)."""
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT key, value FROM config").fetchall()
    conn.close()
    loaded = dict(DEFAULT_CONFIG)
    for key, value in rows:
        default = DEFAULT_CONFIG.get(key)
        if isinstance(default, bool):            # check bool first: bool is a subclass of int
            loaded[key] = value == "True"
        elif isinstance(default, (int, float)):
            loaded[key] = type(default)(float(value))
    return loaded


def open_tickers():
    """Tickers of signals that haven't resolved yet (each one takes a slot)."""
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT ticker FROM scan_results WHERE outcome IS NULL").fetchall()
    conn.close()
    return [r[0] for r in rows]


def save_scan_results(signals, date):
    """Save one scan per day; a second scan on the same day is ignored."""
    conn = sqlite3.connect(DB_PATH)
    existing = conn.execute("SELECT COUNT(*) FROM scan_results WHERE date = ?", (date,)).fetchone()[0]
    if existing == 0:
        conn.executemany(
            "INSERT INTO scan_results (date, ticker, entry, stop, target, shares) VALUES (?, ?, ?, ?, ?, ?)",
            [(date, s["ticker"], s["entry"], s["stop"], s["target"], s["shares"]) for s in signals],
        )
        conn.commit()
    conn.close()


# ---------- Jobs ----------

def scan_and_save():
    still_open = open_tickers()
    signals = run_scan(config, slots=config["maxOpenTrades"] - len(still_open), exclude=set(still_open))
    if signals:
        save_scan_results(signals, market_today())
    return signals


_backtest_cache = {"key": None, "result": None}
_backtest_lock = threading.Lock()


def cached_backtest():
    """Backtests download 2 years of data, so reuse the result until the day or settings change."""
    key = (market_today(), json.dumps(config, sort_keys=True))
    with _backtest_lock:
        if _backtest_cache["key"] != key:
            _backtest_cache["result"] = run_backtest(dict(config))
            _backtest_cache["key"] = key
        return _backtest_cache["result"]


# ---------- App ----------

init_db()
config = load_config()


@asynccontextmanager
async def lifespan(app):
    scheduler = BackgroundScheduler(timezone=MARKET_TZ)
    # 16:30 ET gives Yahoo time to publish the final daily candle after the 16:00 close.
    scheduler.add_job(scan_and_save, "cron", day_of_week="mon,wed", hour=16, minute=30)
    scheduler.add_job(resolve_scan_results, "cron", day_of_week="mon-fri", hour=17, minute=0, args=[DB_PATH])
    scheduler.start()
    yield
    scheduler.shutdown()


app = FastAPI(title="SwingSight API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ConfigUpdate(BaseModel):
    accountBalance: float = Field(gt=0)
    riskPerTrade: float = Field(gt=0, le=1)          # fraction, e.g. 0.05 = 5%
    minRewardRisk: float = Field(gt=0)
    maxOpenTrades: int = Field(ge=1)
    pullbackDays: int = Field(ge=2, le=60)
    maShort: int = Field(default=50, ge=2)
    maLong: int = Field(default=200, le=400)          # scanner downloads ~500 trading days
    rsiMax: float = Field(default=10.0, ge=0, le=100)  # 0 = old pullback rule
    atrStopMult: float = Field(default=1.0, ge=0, le=5)  # 0 = off
    useMarketFilter: bool = True
    avoidEarnings: bool = True

    @model_validator(mode="after")
    def short_below_long(self):
        if self.maShort >= self.maLong:
            raise ValueError("maShort must be smaller than maLong")
        return self


@app.post("/api/scans")
def trigger_scan():
    return scan_and_save()


@app.get("/api/scan-results")
def get_scan_results():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT date, ticker, entry, stop, target, shares, outcome, profit_loss, exit_date, exit_price, fill_price "
        "FROM scan_results ORDER BY date DESC, id ASC"
    ).fetchall()
    conn.close()
    return [
        {
            "date": r[0], "ticker": r[1], "entry": r[2], "stop": r[3],
            "target": r[4], "shares": r[5], "outcome": r[6],
            "profitLoss": r[7], "exitDate": r[8], "exitPrice": r[9], "fillPrice": r[10],
        }
        for r in rows
    ]


@app.post("/api/resolve")
def trigger_resolve():
    resolve_scan_results(DB_PATH)
    return {"status": "done"}


@app.get("/api/backtests")
def get_backtests():
    return cached_backtest()


@app.get("/api/config")
def get_config():
    return config


@app.post("/api/config")
def update_config(data: ConfigUpdate):
    """Save settings. A balance change is also recorded in the balance history."""
    new_values = data.model_dump()
    balance_changed = new_values["accountBalance"] != config["accountBalance"]

    conn = sqlite3.connect(DB_PATH)
    conn.executemany(
        "INSERT OR REPLACE INTO config (key, value) VALUES (?, ?)",
        [(k, str(v)) for k, v in new_values.items()],
    )
    if balance_changed:
        conn.execute(
            "INSERT INTO balance_history (date, balance) VALUES (?, ?)",
            (market_today(), new_values["accountBalance"]),
        )
    conn.commit()
    conn.close()

    config.update(new_values)
    return config


@app.get("/api/balance")
def get_balance():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT date, balance FROM balance_history ORDER BY id").fetchall()
    conn.close()
    return [{"date": row[0], "balance": row[1]} for row in rows]
