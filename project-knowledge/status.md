# Project Status

**Last Updated:** `2026-12-18 00:16 +08:00` (`Asia/Manila`)  
**Current Phase:** **Functional Planning Complete (100% Locked In) — Standing By for UI/UX Design Phase (No Coding Yet)**

---

## Module Planning Readiness

| Module | Status | Summary / Remaining Questions |
| :--- | :--- | :--- |
| **1. Habits & Routines (Upwell Bridge)** | **Locked In** | Keep native **Upwell** on iPhone. Sync via ~3-second iOS Share-Sheet Shortcut (`Export Backup -> Send to Life Maxxing`) over local Wi-Fi with iCloud Drive inbox fallback (`formatVersion: 3` JSON verified unencrypted). |
| **2. Tarsi Pro (`Tarsi Cloud`) & Wealth** | **Locked In** | Apple Sign-In one-time Private-window session link $\rightarrow$ 100% automatic read-only Supabase background polling (`app_profiles` / `profile_snapshots`). Native `PHP ₱` (Tarsi) + `USD $` (Trading) live FX conversion, **Savings Milestones**, and **Where My Money Goes** spending breakdown. |
| **3. Market News (Forex Factory + Wire)** | **Locked In** | `USD` Red-Folder (`High`) default; `30m` & `5m` pre-news alerts + `+5m` ACG window; live `Actual` + explanations + polarity-aware `Bullish/Bearish USD` verdict via TradingView calendar JSON; unscheduled breaking shocks via FinancialJuice & CNBC RSS keyword radar. |
| **4. Broker Sync (TradeLocker / ACG)** | **Locked In** | Exclusively **TradeLocker** (`ALPHACAP` on `demo.tradelocker.com`, strictly read-only `GET`). Round-trip trade reconstruction via `positionId` + live equity from `/state`; pre-set **`$5,000` Alpha Pro 10%** guardrails (`$250` 5% daily limit, `$4,500` 10% static floor, `-5m/+5m` news flagging). |
| **5. App 1 Screens & Features (incl. LARPer)** | **Locked In (`D-010`)** | 5-screen App 1 layout + persistent top Market & News strip approved (Command Center, Trading Journal & `$5K` Risk Desk, Wealth & Milestones, News & Tape-Bomb Desk, Daily Journal & Habits Overview). |
| **6. UI/UX Design Spec** | **Up Next (On User Signal)** | Precedes any coding per `D-011`. Waiting for user signal to begin visual/UI design. |
| **7. LLM Integration** | **Deferred (Future)** | Future addition; v1 will only expose clean data/service boundaries for later LLM hook-up. |

---

## Current Repository Audit (Truthful Code State)

> **Important:** No application features are verified, active, or approved yet.

Before planning was paused to finalize architecture, **6 unverified draft Python files** were written under `backend/` and left parked per user instruction (`"leave them for now, but dont code anything from now on. we are still on planning"`):

- `backend/__init__.py` *(empty package marker)*
- `backend/config.py` *(draft port/path config — predates single-Mac-app + Upwell bridge decision)*
- `backend/db.py` *(draft SQLite schema — predates verified Upwell `formatVersion: 3` schema and weekly habit targets)*
- `backend/connectors/__init__.py` *(empty package marker)*
- `backend/connectors/forexfactory.py` *(draft Forex Factory weekly JSON fetcher — unverified)*
- `backend/connectors/trade_utils.py` *(draft trade upsert helper — unverified)*
- `backend/connectors/tradelocker.py` *(draft TradeLocker REST + CSV connector — unverified)*
- `backend/connectors/matchtrader.py` *(draft Match-Trader Trader API + CSV connector — unverified)*

**Action Required When Build Starts:** Reconcile or replace `backend/config.py` and `backend/db.py` to remove the obsolete "App 2 custom habit PWA" assumptions, implement the locked-in Upwell `formatVersion: 3` extractor, Tarsi Cloud Supabase poller, dual-feed news + breaking wire engine, and remove unused `backend/connectors/matchtrader.py` per `D-009`.

---

## Local Environment Notes (Verified)
- **OS / Hardware:** macOS on Apple Silicon (`/opt/homebrew` present).
- **Available System Runtimes:** `/usr/bin/python3` (`Python 3.9.6`), `/usr/bin/sqlite3`, `/usr/bin/swift`, `/usr/bin/curl`, `/opt/homebrew/bin/brew`.
- **Not Currently Installed:** `node` / `npm`.
