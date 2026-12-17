from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from .. import db
from . import forexfactory


def infer_trading_session(entry_time_iso: str) -> str:
    """Infer Asian / London / New York session from an ISO timestamp (UTC hours)."""
    epoch = forexfactory.parse_iso_to_epoch(entry_time_iso)
    if epoch <= 0:
        return "London"
    dt = datetime.fromtimestamp(epoch, tz=timezone.utc)
    hour = dt.hour
    if 0 <= hour < 7:
        return "Asian"
    if 7 <= hour < 13:
        return "London"
    if 13 <= hour < 21:
        return "New York"
    return "Asian"


def safe_float(val: Any, default: float = 0.0) -> float:
    if val is None or val == "":
        return default
    try:
        cleaned = str(val).replace("$", "").replace(",", "").strip()
        return float(cleaned)
    except (ValueError, TypeError):
        return default


def normalize_side(raw: Any) -> str:
    text = str(raw or "").strip().upper()
    if text in ("BUY", "LONG", "B", "0"):
        return "BUY"
    if text in ("SELL", "SHORT", "S", "1"):
        return "SELL"
    return text or "BUY"


def upsert_normalized_trades(
    records: list[dict[str, Any]],
    platform: str,
    connection_id: str = "",
) -> dict[str, int]:
    """Upsert broker/CSV trades by external_id while preserving user journal enrichment."""
    inserted = 0
    updated = 0
    now_iso = db.utc_now_iso()

    with db.get_conn() as conn:
        for rec in records:
            external_id = str(rec.get("external_id") or "").strip()
            symbol = str(rec.get("symbol") or "").strip().upper()
            entry_time = str(rec.get("entry_time") or "").strip()
            if not external_id or not symbol or not entry_time:
                continue

            side = normalize_side(rec.get("side"))
            status = str(rec.get("status") or "CLOSED").upper()
            exit_time = str(rec.get("exit_time") or "") or None
            entry_price = rec.get("entry_price")
            exit_price = rec.get("exit_price")
            stop_loss = rec.get("stop_loss")
            take_profit = rec.get("take_profit")
            lot_size = rec.get("lot_size")
            gross_pnl = safe_float(rec.get("gross_pnl"), 0.0)
            fees = safe_float(rec.get("fees"), 0.0)
            net_pnl = rec.get("net_pnl")
            if net_pnl is None:
                net_pnl = round(gross_pnl + fees, 2)
            else:
                net_pnl = safe_float(net_pnl, 0.0)

            r_multiple = rec.get("r_multiple")
            session = rec.get("session") or infer_trading_session(entry_time)
            news_flag = forexfactory.find_overlapping_news(symbol, entry_time)

            existing = conn.execute(
                "SELECT id, news_flag FROM trades WHERE external_id = ?",
                (external_id,),
            ).fetchone()

            if existing is None:
                trade_id = f"tr-{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO trades
                    (id, external_id, connection_id, platform, symbol, side, status, entry_time, exit_time,
                     entry_price, exit_price, stop_loss, take_profit, lot_size, gross_pnl, fees, net_pnl,
                     r_multiple, session, news_flag, is_demo, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                    """,
                    (
                        trade_id,
                        external_id,
                        connection_id,
                        platform,
                        symbol,
                        side,
                        status,
                        entry_time,
                        exit_time,
                        entry_price,
                        exit_price,
                        stop_loss,
                        take_profit,
                        lot_size,
                        gross_pnl,
                        fees,
                        net_pnl,
                        r_multiple,
                        session,
                        news_flag,
                        now_iso,
                    ),
                )
                inserted += 1
            else:
                conn.execute(
                    """
                    UPDATE trades SET
                        status = ?,
                        exit_time = COALESCE(?, exit_time),
                        entry_price = COALESCE(?, entry_price),
                        exit_price = COALESCE(?, exit_price),
                        stop_loss = COALESCE(?, stop_loss),
                        take_profit = COALESCE(?, take_profit),
                        lot_size = COALESCE(?, lot_size),
                        gross_pnl = ?,
                        fees = ?,
                        net_pnl = ?,
                        news_flag = COALESCE(NULLIF(news_flag, ''), ?),
                        updated_at = ?
                    WHERE external_id = ?
                    """,
                    (
                        status,
                        exit_time,
                        entry_price,
                        exit_price,
                        stop_loss,
                        take_profit,
                        lot_size,
                        gross_pnl,
                        fees,
                        net_pnl,
                        news_flag,
                        now_iso,
                        external_id,
                    ),
                )
                updated += 1

    return {"inserted": inserted, "updated": updated}
