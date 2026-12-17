# Architecture & Product Decisions

All material product, UX, and engineering decisions for **Life Maxxing** are recorded here in chronological order.

---

## D-001: Private Local-First Deployment (Mac + iPhone, No Store Publishing)
- **Date:** `2026-12-17`
- **Status:** Accepted
- **Context:** We evaluated hosting options (cloud-hosted web app, App Store native iOS release, Xcode sideloading, and local Mac hosting).
- **Decision:** Keep the entire system private and local on the user's Mac and iPhone without publishing to the App Store or public web.
- **Rationale:** Zero hosting fees, full financial and personal privacy, and no App Store review overhead or $99/yr Apple Developer requirement.

---

## D-002: "LARPer" Section Aesthetic — Sleek Executive Command Center (Zero RPG Elements)
- **Date:** `2026-12-17`
- **Status:** Accepted
- **Context:** "Life maxxing / LARPer progress" dashboards often lean either toward RPG gamification (XP bars, Solo-Leveling stat sheets, quests, ranks) or institutional/executive terminals.
- **Decision:** Use a **Sleek Executive / Main-Character Command Center** aesthetic (ultra-clean dark surfaces, net worth, equity curves, consistency heatmaps, and performance metrics) with **strictly zero RPG or gaming elements**.
- **Rationale:** Matches a serious trader/operator workflow that stays clean and motivating long-term without gimmicky game mechanics.

---

## D-003: Broker Scope — TradeLocker & Match-Trader
- **Date:** `2026-12-17`
- **Status:** Superseded by `D-009` (narrowed exclusively to TradeLocker `ALPHACAP`)
- **Context:** Broker sync architecture varies widely across MT4/MT5, cTrader, TradeLocker, and Match-Trader.
- **Decision:** Target **TradeLocker** (Demo & Live REST API + CSV fallback) and **Match-Trader** (Trader API Bearer token + CSV fallback) for the Trading Journal.
- **Rationale:** Directly matches the trading platforms the user actively trades on, while CSV fallback protects against prop firms that disable REST API access on evaluation tiers.

---

## D-004: Forex Factory Notification Channels — In-App Countdown + Desktop/Browser Alerts
- **Date:** `2026-12-17`
- **Status:** Accepted
- **Context:** Evaluated Telegram bots, Discord webhooks, mobile push (`ntfy`), and local desktop/browser alerts for Forex Factory economic news.
- **Decision:** Use an **in-app live countdown banner** inside App 1 paired with **macOS Desktop and Browser notifications**.
- **Rationale:** Zero external bot tokens or third-party notification services needed; alerts fire right on the Mac trading workstation ahead of red-folder news.

---

## D-005: Habits Strategy — Keep Native Upwell on iPhone + Share-Sheet JSON Extractor Bridge
- **Date:** `2026-12-17`
- **Status:** Accepted (Locked In)
- **Context:**
  - Upwell has no public API or Apple Shortcuts actions.
  - iOS kernel sandboxing prevents any third-party iPhone app from reading Upwell's database directly.
  - Checked Mac App Store (*iPhone & iPad Apps* on Apple Silicon): Upwell's developer opted out of macOS, and inspection of `Upwell-Backup-2026-12-17.json` confirmed Upwell's *Sync with iCloud* uses private CloudKit records rather than iCloud Drive files.
  - Native Xcode sideloading of a replacement habit app carries a 7-day certificate expiration limit on free Apple IDs, while a PWA replacement loses native iOS widgets.
  - Inspection of a real export (`Upwell-Backup-2026-12-17.json`) proved Upwell exports **100% unencrypted, structured JSON (`formatVersion: 3`)** containing all habits, weekly/daily targets, CRDT `completionRecords` (`Asia/Manila` `dayKey` + operation `clock`), `deletionMarkers`, `dailyMoodEntries`, and `todos`.
- **Decision:** Keep using the real **Upwell** app on iPhone and bridge data to App 1 on Mac via a ~3-second iOS Share-Sheet Shortcut (**"Send to Life Maxxing"**) that POSTs the exported JSON straight to App 1 over local Wi-Fi, with automatic fallback to an `iCloud Drive/LifeMaxxing/upwell-inbox/` watched folder when the Mac is asleep or offline.
- **Rationale:** Preserves Upwell's native iPhone UX, widgets, and 5 AM–9 PM reminders with zero 7-day Xcode re-signing hassle, while giving App 1 100% accurate habit, streak, mood, and to-do data.

---

## D-006: Persistent `project-knowledge/` Base & Strict Planning-First Workflow
- **Date:** `2026-12-17`
- **Status:** Accepted
- **Context:** Premature code scaffolding started before every integration detail was agreed upon.
- **Decision:** Maintain a persistent knowledge base in `project-knowledge/` (`overview.md`, `status.md`, `progress.md`, `decisions.md`) governed by root `AGENTS.md`, and strictly complete planning/sign-off before writing or modifying application code.
- **Rationale:** Keeps product intent, verified technical research, and project history durable across sessions while ensuring full alignment before implementation.

---

## D-007: Tarsi Cloud Auto-Sync (Apple Sign-In Dedicated Session) & PHP/USD Multi-Currency
- **Date:** `2026-12-17`
- **Status:** Accepted
- **Context:**
  - User signs into `Tarsi Cloud` with **Apple** (`web.tarsi.cloud` uses Supabase Auth PKCE with Apple OAuth redirecting strictly to `https://web.tarsi.cloud`, plus rotating refresh tokens).
  - User tracks personal finances in **Philippine Pesos (`PHP ₱`)** inside Tarsi and trading accounts in **US Dollars (`USD $`)**, and wants automatic currency conversion, **Savings Milestones**, and **Top Spending Breakdown** ("know where I spend most my money").
- **Decision:**
  1. **One-Time Dedicated Session Link $\rightarrow$ 100% Automatic Background Polling:** User signs into `web.tarsi.cloud` once in a Private/Incognito browser window and clicks a 1-click *"Link to Life Maxxing"* bookmarklet (handing App 1 its own dedicated Supabase `refresh_token` so token rotation never collides with normal browser tabs), then closes the Private window without signing out. From then on, App 1 auto-refreshes the token and polls `profile_snapshots` (`SELECT` read-only by `payload_hash`) automatically whenever running—zero daily clicks required (assuming Tarsi *Auto-sync* is enabled on iPhone).
  2. **Automatic Live `USD <-> PHP` Conversion:** Fetch and cache live `USD/PHP` FX rates so Tarsi figures display natively in `₱`, trading figures in `$`, and combined Net Worth / Savings Milestones convert accurately with a `₱ / $` base-currency toggle.
  3. **Focused Wealth Scope:** Focus the Wealth view on **Savings Milestones** (auto-fed by synced balances) and **Spending Analytics** (top categories, burn rate, biggest spend drivers) rather than duplicating a full manual expense-entry app.
- **Rationale:** Achieves true zero-click daily Tarsi syncing after a 15-second one-time setup, avoids Supabase refresh-token collision, prevents mixing raw `₱` and `$` numbers, and keeps the Wealth UI focused on high-signal insights.

---

## D-008: Dual-Layer Market News Engine (Forex Factory USD Red-Folder + Live Actual/Verdict + Breaking Wire)
- **Date:** `2026-12-18`
- **Status:** Accepted (Locked In)
- **Context:**
  - User trades USD-sensitive instruments, wants default alerts exclusively for **USD High-Impact (Red Folder)** releases at **30m and 5m** ahead of release, needs Forex Factory-style indicator explanations + `Actual` vs. `Forecast` polarity verdicts, and wants alerts for unscheduled market-moving shocks (e.g., export-control/indictment headlines like the Nvidia/Huang story).
  - Live testing confirmed: Forex Factory's official weekly JSON (`nfs.faireconomy.media/ff_calendar_thisweek.json`) gives schedule, impact, `forecast`, and `previous` (without post-release `actual`); TradingView's public calendar JSON (`economic-calendar.tradingview.com/events`) supplies live `actual`, `forecast`, `previous`, `source`, and `comment` descriptions; FinancialJuice RSS and CNBC Top News RSS stream breaking market headlines to the minute without Cloudflare blocks (while MarketWatch's public realtime RSS feed is stale from 2025).
- **Decision:**
  1. **Macro Calendar + Live Actuals:** Combine Forex Factory weekly JSON (schedule + Red-Folder impact classification, cached locally with 1–2h refresh to avoid CDN `429` limits) with TradingView Economic Calendar JSON (post-release `Actual` polling at `+20s`/`+60s` + indicator descriptions).
  2. **Alerts & Window:** Filter alerts by default to **`USD` + `High` (Red Folder)** converted to `Asia/Manila` (`+08:00`), firing macOS Desktop + Browser notifications and an in-app countdown banner at **30m** and **5m** prior to release, staying active through **`+5m` post-release** to cover Alpha Capital Group's restricted news window.
  3. **Specs & Polarity-Aware Verdict:** Include a built-in USD Red-Folder dictionary explaining each indicator, its usual effect (`Actual > Forecast` = Bullish USD for growth/inflation/rates vs. `Actual < Forecast` = Bullish USD for inverted labor metrics like Unemployment Claims/Rate, plus Hawkish/Dovish guidance for FOMC/Fed speeches), and an automatic **`BULLISH USD` / `BEARISH USD` / `IN-LINE`** verdict badge once `Actual` prints.
  4. **Breaking Wire ("Tape-Bomb Radar"):** Poll **FinancialJuice RSS** and **CNBC Top News RSS** every 2–3 minutes in-app; trigger desktop alerts only when headlines match editable High-Shock keywords/tickers (`indicted`, `subpoena`, `probe`, `scandal`, `tariff`, `Powell`, `Fed`, `emergency`, `strike`, `$NVDA`, etc.).
- **Rationale:** Delivers both scheduled red-folder precision (with live `Actual` + educational verdicts) and real-time unscheduled shock awareness without fragile HTML scraping or noisy alert fatigue.

---

## D-009: Broker Integration — TradeLocker (`ALPHACAP`) & Alpha Capital `$5,000` Alpha Pro 10% Guardrails
- **Date:** `2026-12-18`
- **Status:** Accepted (Locked In)
- **Context:**
  - User trades exclusively on **TradeLocker** with **Alpha Capital Group** on the **`$5,000` Alpha Pro 10%** plan.
  - Verified against Alpha Capital Group and TradeLocker OpenAPI docs (`public-api.tradelocker.com`): ACG runs both evaluation and funded TradeLocker accounts on server **`ALPHACAP`** under `https://demo.tradelocker.com/backend-api`. TradeLocker's `/ordersHistory` returns individual filled order legs (`isOpen: true/false`) linked by `positionId` rather than pre-aggregated round-trip trades, and does not itemize overnight swap charges per leg.
- **Decision:**
  1. **Drop Match-Trader:** Remove Match-Trader scope and tailor the broker connector exclusively to **TradeLocker (`ALPHACAP`)**.
  2. **Strictly Read-Only Local Sync:** Authenticate via user's TradeLocker email/password (`ALPHACAP` / `Demo`) using **`GET` endpoints only** from the user's local Mac IP (zero order execution/modification code, zero shared cloud IPs).
  3. **Round-Trip Reconstruction & Live Equity:** Group filled `/ordersHistory` legs by `positionId` (weighted-average partial exits) using `/instruments` contract specs for gross P&L, pull live balance/equity from `/trade/accounts/{id}/state`, and allow manual fee/CSV adjustments for overnight swaps.
  4. **Pre-Set `$5,000` Alpha Pro 10% Guardrails:** Starting balance `$5,000`; `5%` (`$250`) Daily Loss Limit tracker; `10%` (`$500`) Static Max Drawdown (`$4,500` permanent hard floor); Phase 1 (`10%` / `$500`) & Phase 2 (`5%` / `$250`) target progress; and automatic `-5m` to `+5m` High-Impact news trade flagging for Funded compliance.
- **Rationale:** Matches the user's exact platform and prop rules while staying 100% compliant and safe on the user's local machine.

---

## D-010: App 1 Five-Screen Functional Blueprint & Global Market Strip
- **Date:** `2026-12-18`
- **Status:** Accepted (Locked In)
- **Context:** All 4 external data pipelines (`Upwell`, `Tarsi Cloud`, `TradeLocker ALPHACAP`, and `Forex Factory + Breaking Wire`) are locked in, and the user approved the proposed 5-screen App 1 functional layout.
- **Decision:** Lock in the following functional scope for App 1 (Mac Command Center):
  - **Persistent Top Global Strip:** Live `Asian / London / New York` sessions (`Asia/Manila` `+08:00` clock), USD Red-Folder countdown (amber at `30m`, red during Alpha Capital `-5m` to `+5m` window), and sync health pills (`TradeLocker`, `Tarsi Cloud`, `Upwell`, `News Wire`).
  - **Screen 1 — Command Center ("LARPer" Overall Progress):** Net Liquid Capital (`₱ / $` toggle), Alpha Capital Equity & Target %, 30D Trading Win Rate & Profit Factor, 30D Upwell Consistency % & Active Streak, interactive Equity & Capital Curve, 365-Day Execution Heatmap, Cross-Domain Alpha Correlations (habits/mood vs. trading win rate & P&L, news vs. non-news performance), and 1-click Snapshot / Privacy Mode (`$ / ₱` $\rightarrow$ `%` & `R`).
  - **Screen 2 — Trading Journal & `$5,000` Alpha Pro Risk Desk:** Alpha Pro 10% guardrail bars (`$250` 5% daily limit, `$500` 10% static max drawdown / `$4,500` floor, Phase 1 `$500` / Phase 2 `$250` targets + 3 min trading days), auto-synced `ALPHACAP` trade log with `-5m/+5m` news flags, Trade Enrichment Drawer (Setup tag, Rule Checklist `Discipline %`, Emotion tag, Before/After chart screenshots, post-trade lesson), and Edge Breakdown by Pair/Session/Setup/Emotion.
  - **Screen 3 — Wealth, Tarsi Cloud & Savings Milestones:** Dual-currency summary (`₱` Tarsi + `$` Trading + live `USD/PHP` FX rate), custom Savings Milestones (+ synced Tarsi goals) with pace-based ETA, and Where My Money Goes category breakdown, burn rate, recurring drains, and searchable transaction feed.
  - **Screen 4 — News & Tape-Bomb Desk:** USD Red-Folder calendar (`Asia/Manila`) with `Forecast`, `Previous`, and live `Actual`, Forex Factory-style Specs & Polarity Verdict Drawer (`BULLISH USD` / `BEARISH USD` / `IN-LINE`), and FinancialJuice + CNBC Breaking Market Wire with editable High-Shock keyword alerts.
  - **Screen 5 — Daily Journal & Habits Overview (+ Future LLM Slot):** Upwell daily snapshot card (8 habits respecting weekly/daily targets, mood `1–5`, pending to-dos) auto-attached alongside daily Trading P&L and Tarsi spend, structured Morning Thesis & Evening Debrief with full-text search, and future-ready LLM Coach configuration slot.
- **Rationale:** Covers every personal-performance, trading, finance, and news workflow cleanly across 5 focused views without feature bloat.

---

## D-011: UI/UX Design Phase Precedes Any Coding
- **Date:** `2026-12-18`
- **Status:** Accepted
- **Context:** Functional requirements and data pipelines are 100% locked in, and the user specified that UI/UX design must come first before any implementation code is written.
- **Decision:** Keep all application coding paused after `D-010`. When the user initiates it, run a dedicated UI/UX design phase first before writing or modifying any application code.
- **Rationale:** Ensures layout, hierarchy, visual system, and interaction ergonomics are fully aligned before engineering begins.
