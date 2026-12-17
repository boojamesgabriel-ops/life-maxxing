from __future__ import annotations

import csv
import hashlib
import io
import json
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any

from . import trade_utils


DEFAULT_BASE_URL = "https://trader-api.match-trader.com/v1"


def _http_json(url: str, token: str) -> Any:
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "User-Agent": "LifeMaxxing/1.0",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Match-Trader HTTP {exc.code}: {err_body[:240]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Match-Trader network error: {exc.reason}") from exc


def _normalize_timestamp(val: Any) -> str:
    if val is None or val == "":
        return ""
    if isinstance(val, (int, float)):
        ts = float(val)
        if ts > 1e12:
            ts /= 1000.0
        return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")
    return str(val).strip()


def sync_matchtrader_account(conn_row: dict[str, Any]) -> dict[str, Any]:
    """Fetch closed/open positions from Match-Trader Trader API v1."""
    root = (conn_row.get("base_url") or DEFAULT_BASE_URL).rstrip("/")
    token = str(conn_row.get("auth_secret") or "").strip()
    if not token:
        raise RuntimeError("Missing Match-Trader Bearer API token.")

    current_balance = conn_row.get("current_balance")
    for acct_path in ("/account", "/accounts/info", "/trading-account"):
        try:
            acct = _http_json(f"{root}{acct_path}", token)
            if isinstance(acct, dict):
                bal = acct.get("balance") or acct.get("equity") or (acct.get("data") or {}).get("balance")
                if bal is not None:
                    current_balance = trade_utils.safe_float(bal)
                break
        except RuntimeError:
            continue

    raw_closed: list[dict[str, Any]] = []
    last_err = ""
    for path in ("/positions/closed", "/history/positions", "/positions/history", "/orders/history"):
        try:
            res = _http_json(f"{root}{path}", token)
            if isinstance(res, list):
                raw_closed = res
                break
            if isinstance(res, dict):
                for key in ("positions", "closedPositions", "orders", "data", "items", "content"):
                    if isinstance(res.get(key), list):
                        raw_closed = res[key]
                        break
                if raw_closed:
                    break
        except RuntimeError as exc:
            last_err = str(exc)

    if not raw_closed and last_err:
        raise RuntimeError(last_err)

    records: list[dict[str, Any]] = []
    for item in raw_closed:
        symbol = str(item.get("symbol") or item.get("instrument") or "").strip()
        entry_time = _normalize_timestamp(item.get("openTime") or item.get("createdTime") or item.get("openDate"))
        if not symbol or not entry_time:
            continue
        pid = str(item.get("id") or item.get("positionId") or item.get("orderId") or "")
        gross = trade_utils.safe_float(item.get("profit") or item.get("grossProfit"), 0.0)
        fees = trade_utils.safe_float(item.get("commission") or item.get("swap"), 0.0)
        net = item.get("netProfit")
        records.append(
            {
                "external_id": f"mt-{pid or hashlib.sha1(json.dumps(item).encode()).hexdigest()[:12]}",
                "symbol": symbol,
                "side": item.get("side") or item.get("type") or "BUY",
                "status": "CLOSED",
                "entry_time": entry_time,
                "exit_time": _normalize_timestamp(item.get("closeTime") or item.get("closeDate")),
                "entry_price": trade_utils.safe_float(item.get("openPrice") or item.get("price"), 0.0) or None,
                "exit_price": trade_utils.safe_float(item.get("closePrice"), 0.0) or None,
                "stop_loss": trade_utils.safe_float(item.get("stopLoss") or item.get("sl"), 0.0) or None,
                "take_profit": trade_utils.safe_float(item.get("takeProfit") or item.get("tp"), 0.0) or None,
                "lot_size": trade_utils.safe_float(item.get("volume") or item.get("amount"), 0.0) or None,
                "gross_pnl": gross,
                "fees": fees,
                "net_pnl": trade_utils.safe_float(net, round(gross + fees, 2)),
            }
        )

    stats = trade_utils.upsert_normalized_trades(
        records,
        platform="matchtrader",
        connection_id=str(conn_row.get("id") or ""),
    )
    return {
        "ok": True,
        "current_balance": current_balance,
        "fetched": len(records),
        **stats,
    }


def parse_matchtrader_csv(csv_text: str, connection_id: str = "") -> dict[str, int]:
    """Parse exported Match-Trader CSV trade history into normalized trades."""
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    records: list[dict[str, Any]] = []
    for idx, row in enumerate(reader):
        norm = {k.strip().lower().replace(" ", "_"): v for k, v in row.items() if k}
        symbol = norm.get("symbol") or norm.get("instrument") or ""
        entry_time = (
            norm.get("open_time")
            or norm.get("open_date")
            or norm.get("entry_time")
            or norm.get("time")
            or ""
        )
        if not symbol or not entry_time:
            continue
        ext_id = (
            norm.get("position_id")
            or norm.get("ticket")
            or norm.get("id")
            or hashlib.sha256(f"mtcsv|{idx}|{symbol}|{entry_time}|{norm.get('net_profit') or norm.get('profit')}".encode()).hexdigest()[:16]
        )
        gross = trade_utils.safe_float(norm.get("profit") or norm.get("gross_profit") or norm.get("pnl"), 0.0)
        fees = trade_utils.safe_float(norm.get("commission") or norm.get("swap") or norm.get("fee"), 0.0)
        net = norm.get("net_profit") or norm.get("net_pnl")
        records.append(
            {
                "external_id": f"mt-csv-{ext_id}",
                "symbol": symbol,
                "side": norm.get("side") or norm.get("type") or norm.get("action") or "BUY",
                "status": "CLOSED",
                "entry_time": entry_time,
                "exit_time": norm.get("close_time") or norm.get("close_date") or norm.get("exit_time"),
                "entry_price": trade_utils.safe_float(norm.get("open_price") or norm.get("price"), 0.0) or None,
                "exit_price": trade_utils.safe_float(norm.get("close_price"), 0.0) or None,
                "stop_loss": trade_utils.safe_float(norm.get("s/l") or norm.get("sl") or norm.get("stop_loss"), 0.0) or None,
                "take_profit": trade_utils.safe_float(norm.get("t/p") or norm.get("tp") or norm.get("take_profit"), 0.0) or None,
                "lot_size": trade_utils.safe_float(norm.get("volume") or norm.get("lots") or norm.get("size"), 0.0) or None,
                "gross_pnl": gross,
                "fees": fees,
                "net_pnl": trade_utils.safe_float(net, round(gross + fees, 2)),
            }
        )
    return trade_utils.upsert_normalized_trades(records, platform="matchtrader", connection_id=connection_id)
