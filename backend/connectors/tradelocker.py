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


DEFAULT_URLS = {
    "demo": "https://demo.tradelocker.com/backend-api",
    "live": "https://live.tradelocker.com/backend-api",
}


def _http_json(
    url: str,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    payload: dict[str, Any] | None = None,
) -> Any:
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    req_headers = {"Accept": "application/json", "User-Agent": "LifeMaxxing/1.0"}
    if payload is not None:
        req_headers["Content-Type"] = "application/json"
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=body, headers=req_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"TradeLocker HTTP {exc.code}: {err_body[:240]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"TradeLocker network error: {exc.reason}") from exc


def _normalize_timestamp(val: Any) -> str:
    if val is None or val == "":
        return ""
    if isinstance(val, (int, float)):
        ts = float(val)
        if ts > 1e12:
            ts /= 1000.0
        return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")
    text = str(val).strip()
    if text.isdigit():
        return _normalize_timestamp(int(text))
    return text


def authenticate(email: str, password: str, server: str, environment: str = "demo", base_url: str = "") -> dict[str, Any]:
    root = (base_url or DEFAULT_URLS.get(environment, DEFAULT_URLS["demo"])).rstrip("/")
    res = _http_json(
        f"{root}/auth/jwt/token",
        method="POST",
        payload={"email": email, "password": password, "server": server},
    )
    token = res.get("accessToken")
    if not token:
        raise RuntimeError("TradeLocker authentication did not return an accessToken.")
    accounts_res = _http_json(
        f"{root}/auth/jwt/all-accounts",
        headers={"Authorization": f"Bearer {token}"},
    )
    accounts = accounts_res.get("accounts") if isinstance(accounts_res, dict) else accounts_res
    return {
        "base_url": root,
        "access_token": token,
        "refresh_token": res.get("refreshToken", ""),
        "accounts": accounts or [],
    }


def _map_column_rows(rows: list[Any], columns: list[Any]) -> list[dict[str, Any]]:
    col_names = [
        c.get("id") or c.get("name") or str(idx) if isinstance(c, dict) else str(c)
        for idx, c in enumerate(columns or [])
    ]
    mapped: list[dict[str, Any]] = []
    for row in rows or []:
        if isinstance(row, dict):
            mapped.append(row)
        elif isinstance(row, list) and col_names:
            mapped.append({col_names[i]: row[i] for i in range(min(len(col_names), len(row)))})
    return mapped


def sync_tradelocker_account(conn_row: dict[str, Any]) -> dict[str, Any]:
    """Fetch TradeLocker config, instruments, closed ordersHistory, and open positions."""
    env = (conn_row.get("environment") or "demo").lower()
    root = (conn_row.get("base_url") or DEFAULT_URLS.get(env, DEFAULT_URLS["demo"])).rstrip("/")
    email = conn_row.get("email") or ""
    server = conn_row.get("server") or ""
    secret = conn_row.get("auth_secret") or ""

    # auth_secret stores JSON {"password": "...", "access_token": "..."} or raw password/token
    password = secret
    token = ""
    if secret.startswith("{"):
        try:
            parsed = json.loads(secret)
            password = parsed.get("password", "")
            token = parsed.get("access_token", "")
        except json.JSONDecodeError:
            pass

    accounts: list[dict[str, Any]] = []
    if email and password and server:
        auth = authenticate(email, password, server, env, root)
        token = auth["access_token"]
        accounts = auth["accounts"]
    elif not token:
        raise RuntimeError("Missing TradeLocker credentials (email/password/server or token).")

    account_id = str(conn_row.get("account_id") or "")
    acc_num = str(conn_row.get("acc_num") or "")
    current_balance = conn_row.get("current_balance")
    if (not account_id or not acc_num) and accounts:
        first = accounts[0]
        account_id = str(first.get("id") or account_id)
        acc_num = str(first.get("accNum") or acc_num or "1")
        if first.get("accountBalance") is not None:
            current_balance = trade_utils.safe_float(first.get("accountBalance"))

    if not account_id:
        raise RuntimeError("No TradeLocker account_id available to sync.")

    headers = {
        "Authorization": f"Bearer {token}",
        "accNum": acc_num or "1",
    }

    # Fetch column metadata & instrument lookup
    cfg = _http_json(f"{root}/trade/config", headers=headers)
    cfg_data = cfg.get("d", cfg) if isinstance(cfg, dict) else {}
    order_cols = (cfg_data.get("ordersHistoryConfig") or {}).get("columns", [])
    pos_cols = (cfg_data.get("positionsConfig") or {}).get("columns", [])

    inst_map: dict[str, str] = {}
    try:
        inst_res = _http_json(f"{root}/trade/accounts/{account_id}/instruments", headers=headers)
        inst_list = (inst_res.get("d") or {}).get("instruments", []) if isinstance(inst_res, dict) else []
        for inst in inst_list:
            iid = str(inst.get("tradableInstrumentId") or inst.get("id") or "")
            name = str(inst.get("name") or inst.get("symbol") or iid)
            if iid:
                inst_map[iid] = name
    except RuntimeError:
        pass

    records: list[dict[str, Any]] = []

    # Historical orders / executions
    try:
        hist_res = _http_json(f"{root}/trade/accounts/{account_id}/ordersHistory", headers=headers)
        hist_rows = (hist_res.get("d") or {}).get("ordersHistory", []) if isinstance(hist_res, dict) else []
        for row in _map_column_rows(hist_rows, order_cols):
            inst_id = str(row.get("tradableInstrumentId") or "")
            symbol = str(row.get("symbol") or inst_map.get(inst_id) or inst_id or "UNKNOWN")
            oid = str(row.get("id") or row.get("positionId") or "")
            entry_t = _normalize_timestamp(row.get("openDate") or row.get("createdDate") or row.get("lastModified"))
            exit_t = _normalize_timestamp(row.get("closeDate") or row.get("lastModified"))
            pnl = trade_utils.safe_float(row.get("profit") or row.get("netProfit") or row.get("pnl"), 0.0)
            fee = trade_utils.safe_float(row.get("fee") or row.get("commission"), 0.0)
            status = str(row.get("status") or "Filled")
            if status.lower() in ("cancelled", "rejected"):
                continue
            records.append(
                {
                    "external_id": f"tl-{account_id}-{oid or hashlib.sha1(json.dumps(row).encode()).hexdigest()[:12]}",
                    "symbol": symbol,
                    "side": row.get("side") or "BUY",
                    "status": "CLOSED",
                    "entry_time": entry_t,
                    "exit_time": exit_t,
                    "entry_price": trade_utils.safe_float(row.get("avgPrice") or row.get("price"), 0.0) or None,
                    "exit_price": trade_utils.safe_float(row.get("closePrice"), 0.0) or None,
                    "stop_loss": trade_utils.safe_float(row.get("stopLoss"), 0.0) or None,
                    "take_profit": trade_utils.safe_float(row.get("takeProfit"), 0.0) or None,
                    "lot_size": trade_utils.safe_float(row.get("qty") or row.get("filledQty"), 0.0) or None,
                    "gross_pnl": pnl,
                    "fees": fee,
                    "net_pnl": round(pnl + fee, 2),
                }
            )
    except RuntimeError:
        pass

    # Open positions
    try:
        pos_res = _http_json(f"{root}/trade/accounts/{account_id}/positions", headers=headers)
        pos_rows = (pos_res.get("d") or {}).get("positions", []) if isinstance(pos_res, dict) else []
        for row in _map_column_rows(pos_rows, pos_cols):
            inst_id = str(row.get("tradableInstrumentId") or "")
            symbol = str(row.get("symbol") or inst_map.get(inst_id) or inst_id or "UNKNOWN")
            pid = str(row.get("id") or "")
            entry_t = _normalize_timestamp(row.get("openDate") or row.get("createdDate"))
            unrealized = trade_utils.safe_float(row.get("unrealizedPl") or row.get("profit"), 0.0)
            records.append(
                {
                    "external_id": f"tl-pos-{account_id}-{pid}",
                    "symbol": symbol,
                    "side": row.get("side") or "BUY",
                    "status": "OPEN",
                    "entry_time": entry_t,
                    "entry_price": trade_utils.safe_float(row.get("avgPrice"), 0.0) or None,
                    "stop_loss": trade_utils.safe_float(row.get("stopLossId") or row.get("stopLoss"), 0.0) or None,
                    "take_profit": trade_utils.safe_float(row.get("takeProfitId") or row.get("takeProfit"), 0.0) or None,
                    "lot_size": trade_utils.safe_float(row.get("qty"), 0.0) or None,
                    "gross_pnl": unrealized,
                    "fees": 0.0,
                    "net_pnl": unrealized,
                }
            )
    except RuntimeError:
        pass

    stats = trade_utils.upsert_normalized_trades(
        records,
        platform="tradelocker",
        connection_id=str(conn_row.get("id") or ""),
    )
    return {
        "ok": True,
        "account_id": account_id,
        "acc_num": acc_num,
        "current_balance": current_balance,
        "fetched": len(records),
        **stats,
    }


def parse_tradelocker_csv(csv_text: str, connection_id: str = "") -> dict[str, int]:
    """Parse exported TradeLocker CSV trade history into normalized trades."""
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    records: list[dict[str, Any]] = []
    for idx, row in enumerate(reader):
        norm = {k.strip().lower().replace(" ", "_"): v for k, v in row.items() if k}
        symbol = norm.get("symbol") or norm.get("instrument") or norm.get("pair") or ""
        entry_time = (
            norm.get("open_time")
            or norm.get("open_date")
            or norm.get("entry_time")
            or norm.get("created_at")
            or norm.get("time")
            or ""
        )
        if not symbol or not entry_time:
            continue
        ext_id = (
            norm.get("position_id")
            or norm.get("order_id")
            or norm.get("id")
            or hashlib.sha256(f"tlcsv|{idx}|{symbol}|{entry_time}|{norm.get('net_pnl') or norm.get('profit')}".encode()).hexdigest()[:16]
        )
        gross = trade_utils.safe_float(norm.get("profit") or norm.get("gross_pnl") or norm.get("pnl"), 0.0)
        fees = trade_utils.safe_float(norm.get("commission") or norm.get("fee") or norm.get("swap"), 0.0)
        net = norm.get("net_pnl") or norm.get("net_profit")
        records.append(
            {
                "external_id": f"tl-csv-{ext_id}",
                "symbol": symbol,
                "side": norm.get("side") or norm.get("type") or norm.get("direction") or "BUY",
                "status": "CLOSED",
                "entry_time": entry_time,
                "exit_time": norm.get("close_time") or norm.get("close_date") or norm.get("exit_time"),
                "entry_price": trade_utils.safe_float(norm.get("open_price") or norm.get("entry_price"), 0.0) or None,
                "exit_price": trade_utils.safe_float(norm.get("close_price") or norm.get("exit_price"), 0.0) or None,
                "stop_loss": trade_utils.safe_float(norm.get("sl") or norm.get("stop_loss"), 0.0) or None,
                "take_profit": trade_utils.safe_float(norm.get("tp") or norm.get("take_profit"), 0.0) or None,
                "lot_size": trade_utils.safe_float(norm.get("volume") or norm.get("lots") or norm.get("qty"), 0.0) or None,
                "gross_pnl": gross,
                "fees": fees,
                "net_pnl": trade_utils.safe_float(net, round(gross + fees, 2)),
            }
        )
    return trade_utils.upsert_normalized_trades(records, platform="tradelocker", connection_id=connection_id)
