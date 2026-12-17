from __future__ import annotations

import json
import random
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Any, Iterator

from . import config

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS habits (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    icon TEXT,
    color TEXT,
    routine_slot TEXT DEFAULT 'Morning',
    target_value REAL DEFAULT 1,
    unit TEXT DEFAULT 'check',
    active_days TEXT DEFAULT '0,1,2,3,4,5,6',
    archived INTEGER DEFAULT 0,
    sort_order INTEGER DEFAULT 0,
    is_demo INTEGER DEFAULT 0,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS habit_logs (
    id TEXT PRIMARY KEY,
    habit_id TEXT NOT NULL,
    log_date TEXT NOT NULL,
    value REAL NOT NULL DEFAULT 0,
    completed INTEGER NOT NULL DEFAULT 0,
    is_demo INTEGER DEFAULT 0,
    updated_at TEXT,
    UNIQUE(habit_id, log_date)
);

CREATE TABLE IF NOT EXISTS todos (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    due_date TEXT,
    priority TEXT DEFAULT 'normal',
    completed INTEGER DEFAULT 0,
    completed_at TEXT,
    is_demo INTEGER DEFAULT 0,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS daily_checkins (
    log_date TEXT PRIMARY KEY,
    mood INTEGER,
    energy INTEGER,
    focus INTEGER,
    sleep_hours REAL,
    quick_note TEXT,
    is_demo INTEGER DEFAULT 0,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS broker_connections (
    id TEXT PRIMARY KEY,
    platform TEXT NOT NULL,
    label TEXT,
    environment TEXT,
    server TEXT,
    base_url TEXT,
    email TEXT,
    account_id TEXT,
    acc_num TEXT,
    auth_secret TEXT,
    starting_balance REAL DEFAULT 10000,
    current_balance REAL,
    daily_loss_limit_pct REAL DEFAULT 5.0,
    max_drawdown_pct REAL DEFAULT 10.0,
    auto_sync INTEGER DEFAULT 0,
    last_synced_at TEXT,
    status TEXT
);

CREATE TABLE IF NOT EXISTS trades (
    id TEXT PRIMARY KEY,
    external_id TEXT UNIQUE,
    connection_id TEXT,
    platform TEXT,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL,
    status TEXT DEFAULT 'CLOSED',
    entry_time TEXT NOT NULL,
    exit_time TEXT,
    entry_price REAL,
    exit_price REAL,
    stop_loss REAL,
    take_profit REAL,
    lot_size REAL,
    gross_pnl REAL DEFAULT 0,
    fees REAL DEFAULT 0,
    net_pnl REAL NOT NULL DEFAULT 0,
    r_multiple REAL,
    session TEXT,
    setup_tag TEXT,
    emotion TEXT,
    rules_checked TEXT DEFAULT '[]',
    discipline_score REAL,
    screenshot_before TEXT,
    screenshot_after TEXT,
    notes TEXT,
    news_flag TEXT,
    is_demo INTEGER DEFAULT 0,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS finance_accounts (
    id TEXT PRIMARY KEY,
    source TEXT DEFAULT 'tarsi',
    name TEXT NOT NULL,
    account_type TEXT DEFAULT 'checking',
    balance REAL NOT NULL DEFAULT 0,
    currency TEXT DEFAULT 'USD',
    is_demo INTEGER DEFAULT 0,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS transactions (
    id TEXT PRIMARY KEY,
    external_hash TEXT UNIQUE,
    source TEXT NOT NULL,
    tx_date TEXT NOT NULL,
    amount REAL NOT NULL,
    tx_type TEXT NOT NULL,
    category TEXT NOT NULL,
    merchant TEXT,
    account_name TEXT,
    notes TEXT,
    is_demo INTEGER DEFAULT 0,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS financial_goals (
    id TEXT PRIMARY KEY,
    source TEXT DEFAULT 'manual',
    title TEXT NOT NULL,
    category TEXT,
    target_amount REAL NOT NULL,
    current_amount REAL NOT NULL DEFAULT 0,
    deadline TEXT,
    notes TEXT,
    is_demo INTEGER DEFAULT 0,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS economic_events (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    country TEXT NOT NULL,
    event_time_iso TEXT NOT NULL,
    event_epoch INTEGER NOT NULL,
    impact TEXT NOT NULL,
    forecast TEXT,
    previous TEXT,
    actual TEXT,
    is_demo INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS sent_notifications (
    alert_key TEXT PRIMARY KEY,
    sent_at TEXT
);

CREATE TABLE IF NOT EXISTS journal_entries (
    id TEXT PRIMARY KEY,
    entry_date TEXT UNIQUE NOT NULL,
    title TEXT,
    morning_thesis TEXT,
    market_bias TEXT,
    evening_debrief TEXT,
    key_lesson TEXT,
    tags TEXT DEFAULT '[]',
    is_demo INTEGER DEFAULT 0,
    updated_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_habit_logs_date ON habit_logs(log_date);
CREATE INDEX IF NOT EXISTS idx_trades_entry_time ON trades(entry_time);
CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(tx_date);
CREATE INDEX IF NOT EXISTS idx_economic_events_epoch ON economic_events(event_epoch);
"""

DEFAULT_SETTINGS: dict[str, Any] = {
    "watched_currencies": ["USD", "EUR", "GBP", "JPY"],
    "watched_impacts": ["High", "Medium"],
    "alert_lead_minutes": [30, 5],
    "macos_notifications": True,
    "browser_notifications": True,
    "prop_daily_loss_limit_pct": 5.0,
    "prop_max_drawdown_pct": 10.0,
    "trading_rules": [
        "Higher-timeframe bias confirmed",
        "No High-Impact news within 15m",
        "Risk <= 1.0% of equity",
        "Clean liquidity sweep / BOS entry",
        "Hard Stop Loss placed at entry",
    ],
    "llm_config": {
        "enabled": False,
        "provider": "gemini",
        "model": "gemini-2.5-pro",
        "api_key_set": False,
        "api_key_hint": "",
        "system_prompt": (
            "You are an institutional trading & performance coach analyzing "
            "habit execution, financial discipline, and trade journal notes."
        ),
    },
    "last_news_sync_epoch": 0,
    "last_news_sync_status": "never",
}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def local_today_str() -> str:
    return datetime.now().strftime("%Y-%m-%d")


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    """Open a thread-safe SQLite connection with WAL mode and foreign keys."""
    config.ensure_directories()
    conn = sqlite3.connect(str(config.DB_PATH), timeout=15.0)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(seed_demo: bool = True) -> None:
    """Create schema, ensure default settings, and seed initial demo data once."""
    config.ensure_directories()
    with get_conn() as conn:
        conn.executescript(SCHEMA_SQL)
        now = utc_now_iso()
        for key, value in DEFAULT_SETTINGS.items():
            conn.execute(
                """
                INSERT OR IGNORE INTO app_settings (key, value, updated_at)
                VALUES (?, ?, ?)
                """,
                (key, json.dumps(value), now),
            )
        initialized = conn.execute(
            "SELECT value FROM app_settings WHERE key = 'demo_initialized'"
        ).fetchone()

    if seed_demo and initialized is None:
        seed_demo_data()


def get_setting(key: str, default: Any = None) -> Any:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT value FROM app_settings WHERE key = ?", (key,)
        ).fetchone()
    if row is None or row["value"] is None:
        return default
    try:
        return json.loads(row["value"])
    except (ValueError, TypeError):
        return row["value"]


def set_setting(key: str, value: Any) -> None:
    now = utc_now_iso()
    serialized = json.dumps(value)
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO app_settings (key, value, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET
                value = excluded.value,
                updated_at = excluded.updated_at
            """,
            (key, serialized, now),
        )


def get_all_settings() -> dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute("SELECT key, value FROM app_settings").fetchall()
    result: dict[str, Any] = {}
    for row in rows:
        try:
            result[row["key"]] = json.loads(row["value"])
        except (ValueError, TypeError):
            result[row["key"]] = row["value"]
    return result


def clear_demo_data() -> dict[str, int]:
    """Delete all seeded demo rows while preserving real user records."""
    tables = (
        "habit_logs",
        "habits",
        "todos",
        "daily_checkins",
        "trades",
        "finance_accounts",
        "transactions",
        "financial_goals",
        "economic_events",
        "journal_entries",
    )
    deleted: dict[str, int] = {}
    with get_conn() as conn:
        for table in tables:
            cur = conn.execute(f"DELETE FROM {table} WHERE is_demo = 1")
            deleted[table] = cur.rowcount
        conn.execute(
            "DELETE FROM broker_connections WHERE id LIKE 'demo-%'"
        )
        conn.execute(
            """
            INSERT INTO app_settings (key, value, updated_at)
            VALUES ('demo_initialized', 'true', ?), ('demo_active', 'false', ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
            """,
            (utc_now_iso(), utc_now_iso()),
        )
    return deleted


def reseed_demo_data() -> None:
    """Clear existing demo data and generate a fresh 45-day executive dataset."""
    clear_demo_data()
    seed_demo_data()


def seed_demo_data() -> None:
    """Populate realistic 45-day multi-domain demo data marked with is_demo = 1."""
    rng = random.Random(42)
    now_dt = datetime.now()
    now_iso = utc_now_iso()

    habits = [
        ("demo-hab-1", "Morning Sunlight & Mobility", "sun", "#34D399", "Morning", 1, "check", 1),
        ("demo-hab-2", "Pre-Market Session Prep", "chart", "#38BDF8", "Morning", 1, "check", 2),
        ("demo-hab-3", "Deep Work Focus Block", "bolt", "#A78BFA", "Morning", 4, "hrs", 3),
        ("demo-hab-4", "Strength / Zone 2 Training", "dumbbell", "#F59E0B", "Afternoon", 1, "check", 4),
        ("demo-hab-5", "Hydration Protocol", "drop", "#22D3EE", "Anytime", 3, "L", 5),
        ("demo-hab-6", "Zero Impulse / Screen Cutoff", "moon", "#818CF8", "Evening", 1, "check", 6),
    ]

    with get_conn() as conn:
        for hid, title, icon, color, slot, target, unit, order in habits:
            conn.execute(
                """
                INSERT OR IGNORE INTO habits
                (id, title, icon, color, routine_slot, target_value, unit, active_days, archived, sort_order, is_demo, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, '0,1,2,3,4,5,6', 0, ?, 1, ?)
                """,
                (hid, title, icon, color, slot, target, unit, order, now_iso),
            )

        # 45 days of habits & check-ins
        day_quality: dict[str, float] = {}
        day_sleep: dict[str, float] = {}
        for offset in range(44, -1, -1):
            day_dt = now_dt - timedelta(days=offset)
            day_str = day_dt.strftime("%Y-%m-%d")
            # Simulate realistic discipline waves with higher consistency recently
            base_prob = 0.86 if offset < 14 else (0.76 if offset % 5 != 0 else 0.42)
            completed_count = 0
            for hid, _, _, _, _, target, _, _ in habits:
                if offset == 0:
                    # Leave a couple open for today so the user can test ticking them
                    done = hid in ("demo-hab-1", "demo-hab-2")
                else:
                    done = rng.random() < base_prob
                val = target if done else (round(target * 0.5, 1) if target > 1 and rng.random() < 0.5 else 0)
                if done:
                    completed_count += 1
                conn.execute(
                    """
                    INSERT OR IGNORE INTO habit_logs
                    (id, habit_id, log_date, value, completed, is_demo, updated_at)
                    VALUES (?, ?, ?, ?, ?, 1, ?)
                    """,
                    (f"demo-hl-{day_str}-{hid}", hid, day_str, val, 1 if done else 0, now_iso),
                )

            comp_ratio = completed_count / len(habits)
            day_quality[day_str] = comp_ratio
            sleep_hrs = round(7.6 if comp_ratio >= 0.75 else 6.1 + rng.uniform(-0.4, 0.5), 1)
            day_sleep[day_str] = sleep_hrs
            mood = 5 if comp_ratio >= 0.83 else (4 if comp_ratio >= 0.6 else 3)
            energy = 9 if sleep_hrs >= 7.3 else 6
            focus = 9 if comp_ratio >= 0.75 else 6
            conn.execute(
                """
                INSERT OR IGNORE INTO daily_checkins
                (log_date, mood, energy, focus, sleep_hours, quick_note, is_demo, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (
                    day_str,
                    mood,
                    energy,
                    focus,
                    sleep_hrs,
                    "Executed morning protocol cleanly." if comp_ratio >= 0.75 else "Lower energy day — kept risk tight.",
                    now_iso,
                ),
            )

        # Today's quick todos
        today_str = now_dt.strftime("%Y-%m-%d")
        todos = [
            ("demo-todo-1", "Review London / NY liquidity levels before 13:00", today_str, "high", 1),
            ("demo-todo-2", "Sync Tarsi Cloud weekly spending snapshot", today_str, "normal", 0),
            ("demo-todo-3", "Audit journal screenshots & tag setups", today_str, "normal", 0),
        ]
        for tid, title, due, prio, comp in todos:
            conn.execute(
                """
                INSERT OR IGNORE INTO todos
                (id, title, due_date, priority, completed, completed_at, is_demo, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (tid, title, due, prio, comp, now_iso if comp else None, now_iso),
            )

        # Demo broker connection (Prop Firm Funded Account)
        conn.execute(
            """
            INSERT OR IGNORE INTO broker_connections
            (id, platform, label, environment, server, base_url, email, account_id, acc_num, auth_secret, starting_balance, current_balance, daily_loss_limit_pct, max_drawdown_pct, auto_sync, last_synced_at, status)
            VALUES ('demo-tl-1', 'tradelocker', 'Prop Funded $100K (Demo Feed)', 'demo', 'FundedServer', 'https://demo.tradelocker.com/backend-api', '', 'demo-acc-100k', '1', '', 100000, 108420, 5.0, 10.0, 0, ?, 'demo')
            """,
            (now_iso,),
        )

        # 34 realistic trades across 45 days correlated with habit discipline
        symbols = ["XAUUSD", "EURUSD", "GBPUSD", "NAS100", "USDJPY"]
        setups = ["London Sweep BOS", "NY Continuation", "Asian Range Reversal", "FVG Retest"]
        sessions = ["London", "New York", "New York", "London"]
        rules_full = json.dumps(DEFAULT_SETTINGS["trading_rules"])
        rules_partial = json.dumps(DEFAULT_SETTINGS["trading_rules"][:3])

        trade_idx = 0
        for offset in range(42, 0, -1):
            day_dt = now_dt - timedelta(days=offset)
            if day_dt.weekday() >= 5:
                continue
            if rng.random() > 0.72:
                continue
            trade_idx += 1
            day_str = day_dt.strftime("%Y-%m-%d")
            high_disc = day_quality.get(day_str, 0.7) >= 0.75
            win = rng.random() < (0.72 if high_disc else 0.35)
            sym = symbols[trade_idx % len(symbols)]
            side = "BUY" if trade_idx % 2 == 0 else "SELL"
            session = sessions[trade_idx % len(sessions)]
            setup = setups[trade_idx % len(setups)]
            r_mult = round(rng.uniform(1.5, 3.2), 2) if win else round(-rng.uniform(0.7, 1.1), 2)
            risk_usd = 500.0 if high_disc else 650.0
            gross = round(r_mult * risk_usd, 2)
            fees = -14.0
            net = round(gross + fees, 2)
            emotion = rng.choice(["Composed", "Patient", "Focused"]) if high_disc else rng.choice(["FOMO", "Hesitant", "Revenge"])
            disc_score = 100.0 if high_disc else 60.0
            rules_json = rules_full if high_disc else rules_partial
            entry_hour = 8 if session == "London" else 14
            entry_dt = day_dt.replace(hour=entry_hour, minute=15, second=0, microsecond=0)
            exit_dt = entry_dt + timedelta(minutes=rng.randint(35, 165))
            news_flag = "USD CPI m/m (High)" if trade_idx % 11 == 0 else ""

            conn.execute(
                """
                INSERT OR IGNORE INTO trades
                (id, external_id, connection_id, platform, symbol, side, status, entry_time, exit_time, entry_price, exit_price, stop_loss, take_profit, lot_size, gross_pnl, fees, net_pnl, r_multiple, session, setup_tag, emotion, rules_checked, discipline_score, notes, news_flag, is_demo, updated_at)
                VALUES (?, ?, 'demo-tl-1', 'tradelocker', ?, ?, 'CLOSED', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (
                    f"demo-tr-{trade_idx}",
                    f"demo-ext-tr-{trade_idx}",
                    sym,
                    side,
                    entry_dt.strftime("%Y-%m-%dT%H:%M:%S"),
                    exit_dt.strftime("%Y-%m-%dT%H:%M:%S"),
                    2650.0 if sym == "XAUUSD" else 1.085,
                    2665.0 if sym == "XAUUSD" else 1.091,
                    2642.0 if sym == "XAUUSD" else 1.082,
                    2670.0 if sym == "XAUUSD" else 1.094,
                    1.0,
                    gross,
                    fees,
                    net,
                    r_mult,
                    session,
                    setup,
                    emotion,
                    rules_json,
                    disc_score,
                    "Clean execution on key HTF level." if win else "Stopped cleanly at invalidation; respected hard SL.",
                    news_flag,
                    now_iso,
                ),
            )

        # Demo Tarsi Accounts, Transactions, and Goals
        accounts = [
            ("demo-acc-cash", "tarsi", "Operating Checking", "checking", 18450.0, "USD"),
            ("demo-acc-hysa", "tarsi", "Treasury / HYSA Reserve", "savings", 42500.0, "USD"),
            ("demo-acc-broker", "manual", "Prop / Trading Equity", "trading", 108420.0, "USD"),
        ]
        for aid, src, name, atype, bal, cur in accounts:
            conn.execute(
                """
                INSERT OR IGNORE INTO finance_accounts
                (id, source, name, account_type, balance, currency, is_demo, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (aid, src, name, atype, bal, cur, now_iso),
            )

        tx_templates = [
            ("income", "Prop Payout", "FundingPips Payout", 3400.0, "tarsi"),
            ("expense", "Housing & Utilities", "Apartment Lease", -1850.0, "tarsi"),
            ("expense", "Nutrition & Groceries", "Whole Foods Market", -210.0, "tarsi"),
            ("expense", "Training & Health", "Equinox / Gym", -240.0, "tarsi"),
            ("expense", "Trading Ops", "TradingView + Data Feed", -68.0, "manual"),
            ("expense", "Dining & Social", "Coffee & Meetings", -84.0, "tarsi"),
            ("expense", "Software & AI", "Cloud & Dev Tools", -49.0, "manual"),
            ("income", "Consulting / Salary", "Primary Retainer", 4800.0, "tarsi"),
        ]
        for i in range(28):
            tx_dt = (now_dt - timedelta(days=i * 1)).strftime("%Y-%m-%d")
            tx_type, cat, merch, amt, src = tx_templates[i % len(tx_templates)]
            if tx_type == "income" and i not in (2, 16, 26):
                continue
            tx_hash = f"demo-tx-{i}-{tx_dt}"
            conn.execute(
                """
                INSERT OR IGNORE INTO transactions
                (id, external_hash, source, tx_date, amount, tx_type, category, merchant, account_name, notes, is_demo, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Operating Checking', 'Synced sample ledger entry', 1, ?)
                """,
                (f"demo-tx-{i}", tx_hash, src, tx_dt, amt, tx_type, cat, merch, now_iso),
            )

        goals = [
            ("demo-goal-1", "tarsi", "6-Month Liquid Runway", "Reserve", 50000.0, 42500.0, "2027-03-01", "Treasury HYSA target"),
            ("demo-goal-2", "manual", "Personal Live Trading Capital", "Trading", 25000.0, 14200.0, "2027-06-01", "Funded from prop payouts"),
            ("demo-goal-3", "tarsi", "Mac Studio / Desk Upgrade", "Equipment", 4500.0, 3150.0, "2027-02-01", "Zero-debt cash purchase"),
        ]
        for gid, src, title, cat, target, current, deadline, notes in goals:
            conn.execute(
                """
                INSERT OR IGNORE INTO financial_goals
                (id, source, title, category, target_amount, current_amount, deadline, notes, is_demo, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (gid, src, title, cat, target, current, deadline, notes, now_iso),
            )

        # Sample economic events in case offline on first boot
        base_utc = datetime.now(timezone.utc).replace(minute=30, second=0, microsecond=0)
        sample_news = [
            ("demo-ev-1", "USD", "Core CPI m/m", "High", base_utc + timedelta(hours=3), "0.3%", "0.2%"),
            ("demo-ev-2", "EUR", "ECB Monetary Policy Statement", "High", base_utc + timedelta(hours=18), "", ""),
            ("demo-ev-3", "GBP", "GDP m/m", "Medium", base_utc + timedelta(hours=26), "0.2%", "0.1%"),
            ("demo-ev-4", "USD", "Unemployment Claims", "High", base_utc + timedelta(hours=42), "218K", "221K"),
            ("demo-ev-5", "JPY", "BOJ Policy Rate", "High", base_utc + timedelta(hours=54), "0.50%", "0.50%"),
        ]
        for eid, ctry, title, imp, ev_dt, fc, prev in sample_news:
            conn.execute(
                """
                INSERT OR IGNORE INTO economic_events
                (id, title, country, event_time_iso, event_epoch, impact, forecast, previous, actual, is_demo)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, '', 1)
                """,
                (eid, title, ctry, ev_dt.isoformat(), int(ev_dt.timestamp()), imp, fc, prev),
            )

        # 3 sample executive journal entries
        for idx, offset in enumerate((0, 1, 3)):
            jdate = (now_dt - timedelta(days=offset)).strftime("%Y-%m-%d")
            conn.execute(
                """
                INSERT OR IGNORE INTO journal_entries
                (id, entry_date, title, morning_thesis, market_bias, evening_debrief, key_lesson, tags, is_demo, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (
                    f"demo-journal-{idx}",
                    jdate,
                    f"Session Review — {jdate}",
                    "Wait for London high/low sweep before committing risk during NY overlap.",
                    "Bullish XAUUSD above intraday VWAP; cautious ahead of USD High-Impact release.",
                    "Followed checklist on A+ setup. Passed on midday chop.",
                    "Patience around red-folder releases preserves both capital and mental clarity.",
                    json.dumps(["Execution", "Discipline", "XAUUSD"]),
                    now_iso,
                ),
            )

        conn.execute(
            """
            INSERT INTO app_settings (key, value, updated_at)
            VALUES ('demo_initialized', 'true', ?), ('demo_active', 'true', ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
            """,
            (now_iso, now_iso),
        )
