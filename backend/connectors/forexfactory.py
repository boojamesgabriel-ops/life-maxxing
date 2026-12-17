from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any

from .. import config, db


SYMBOL_CURRENCY_MAP: dict[str, list[str]] = {
    "XAU": ["USD"],
    "GOLD": ["USD"],
    "XAG": ["USD"],
    "NAS": ["USD"],
    "US100": ["USD"],
    "US30": ["USD"],
    "SPX": ["USD"],
    "US500": ["USD"],
    "DXY": ["USD"],
    "GER40": ["EUR"],
    "DE40": ["EUR"],
    "UK100": ["GBP"],
    "JP225": ["JPY"],
    "BTC": ["USD"],
    "ETH": ["USD"],
}


def parse_iso_to_epoch(iso_str: str) -> int:
    """Parse an ISO-8601 datetime string (including offsets or Z) into UTC epoch seconds."""
    if not iso_str:
        return 0
    text = iso_str.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
            try:
                dt = datetime.strptime(text[:19], fmt)
                break
            except ValueError:
                dt = None  # type: ignore[assignment]
        if dt is None:
            return 0
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return int(dt.timestamp())


def infer_currencies_for_symbol(symbol: str) -> list[str]:
    """Infer currency codes impacted by a trading symbol."""
    sym = (symbol or "").upper().replace("/", "").replace(".", "")
    for prefix, currencies in SYMBOL_CURRENCY_MAP.items():
        if sym.startswith(prefix):
            return currencies
    currencies: list[str] = []
    known = ("USD", "EUR", "GBP", "JPY", "AUD", "NZD", "CAD", "CHF", "CNY")
    for code in known:
        if code in sym:
            currencies.append(code)
    return currencies or ["USD"]


def ingest_events_payload(events_raw: list[dict[str, Any]], is_demo: int = 0) -> int:
    """Normalize and upsert Forex Factory events into SQLite."""
    inserted = 0
    with db.get_conn() as conn:
        if not is_demo:
            # Remove demo sample news once real Forex Factory events arrive
            conn.execute("DELETE FROM economic_events WHERE is_demo = 1")
        for item in events_raw:
            title = str(item.get("title") or "").strip()
            country = str(item.get("country") or "").strip().upper()
            date_iso = str(item.get("date") or "").strip()
            impact = str(item.get("impact") or "Low").strip().title()
            if not title or not date_iso:
                continue
            epoch = parse_iso_to_epoch(date_iso)
            if epoch <= 0:
                continue
            ev_key = f"{country}|{title}|{date_iso}"
            ev_id = "ff-" + hashlib.sha256(ev_key.encode("utf-8")).hexdigest()[:16]
            conn.execute(
                """
                INSERT INTO economic_events
                (id, title, country, event_time_iso, event_epoch, impact, forecast, previous, actual, is_demo)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    impact = excluded.impact,
                    forecast = excluded.forecast,
                    previous = excluded.previous,
                    actual = COALESCE(NULLIF(excluded.actual, ''), economic_events.actual),
                    is_demo = excluded.is_demo
                """,
                (
                    ev_id,
                    title,
                    country,
                    date_iso,
                    epoch,
                    impact,
                    str(item.get("forecast") or ""),
                    str(item.get("previous") or ""),
                    str(item.get("actual") or ""),
                    is_demo,
                ),
            )
            inserted += 1
    return inserted


def sync_forex_factory(force: bool = False) -> dict[str, Any]:
    """Fetch weekly Forex Factory JSON feed with 30-minute cooldown caching."""
    now_epoch = int(time.time())
    last_sync = int(db.get_setting("last_news_sync_epoch", 0) or 0)
    if not force and (now_epoch - last_sync) < 1800:
        return {
            "ok": True,
            "cached": True,
            "synced_count": 0,
            "message": "Using cached Forex Factory feed (30m cooldown).",
        }

    req = urllib.request.Request(
        config.FOREX_FACTORY_URL,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36"
            ),
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            raw = resp.read().decode("utf-8")
        data = json.loads(raw)
        if not isinstance(data, list):
            raise ValueError("Unexpected Forex Factory feed shape.")
        count = ingest_events_payload(data, is_demo=0)
        db.set_setting("last_news_sync_epoch", now_epoch)
        db.set_setting("last_news_sync_status", f"ok ({count} events)")
        return {
            "ok": True,
            "cached": False,
            "synced_count": count,
            "message": f"Synced {count} Forex Factory events.",
        }
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
        db.set_setting("last_news_sync_status", f"error: {exc}")
        return {
            "ok": False,
            "cached": True,
            "synced_count": 0,
            "message": f"Forex Factory fetch failed (using local cache): {exc}",
        }


def get_events(
    currencies: list[str] | None = None,
    impacts: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Return economic events sorted chronologically, optionally filtered."""
    with db.get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM economic_events ORDER BY event_epoch ASC"
        ).fetchall()

    curr_set = {c.upper() for c in currencies} if currencies else None
    imp_set = {i.title() for i in impacts} if impacts else None
    now_epoch = int(time.time())
    items: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        if curr_set and item["country"].upper() not in curr_set:
            continue
        if imp_set and item["impact"].title() not in imp_set:
            continue
        item["seconds_until"] = item["event_epoch"] - now_epoch
        items.append(item)
    return items


def get_upcoming_alerts(within_seconds: int = 7200) -> list[dict[str, Any]]:
    """Return watched upcoming High/Medium impact news events within a window."""
    currencies = db.get_setting("watched_currencies", ["USD", "EUR", "GBP", "JPY"])
    impacts = db.get_setting("watched_impacts", ["High", "Medium"])
    now_epoch = int(time.time())
    events = get_events(currencies=currencies, impacts=impacts)
    upcoming = [
        ev
        for ev in events
        if -300 <= (ev["event_epoch"] - now_epoch) <= within_seconds
    ]
    return upcoming


def find_overlapping_news(symbol: str, entry_time_iso: str, window_minutes: int = 30) -> str:
    """Detect if a trade's entry timestamp falls near a High-Impact event for its currencies."""
    epoch = parse_iso_to_epoch(entry_time_iso)
    if epoch <= 0:
        return ""
    currencies = infer_currencies_for_symbol(symbol)
    window_sec = window_minutes * 60
    with db.get_conn() as conn:
        rows = conn.execute(
            """
            SELECT title, country, impact, event_epoch
            FROM economic_events
            WHERE impact = 'High'
              AND ABS(event_epoch - ?) <= ?
            ORDER BY ABS(event_epoch - ?) ASC
            """,
            (epoch, window_sec, epoch),
        ).fetchall()
    for row in rows:
        if row["country"].upper() in currencies:
            return f"{row['country']} {row['title']} ({row['impact']})"
    return ""
