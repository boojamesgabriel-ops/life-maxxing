# Life Maxxing — Project Overview

## Vision
**Life Maxxing** is a private, local-first personal performance and trading command center running on macOS (**App 1**), aggregating daily execution habits, personal finances, broker trade history, and high-impact macroeconomic news into a single executive dashboard.

No public cloud publishing or App Store submission is required—the system is built strictly for personal use across **Mac** (Command Center & extractor backend) and **iPhone** (existing daily apps **Upwell** and **Tarsi Pro**).

---

## Core Architecture & Data Flows

```mermaid
flowchart LR
    subgraph iPhone["iPhone (Daily Capture)"]
        UP["Upwell App\n(Habits, Mood, To-Dos)"]
        TA["Tarsi Pro\n(Expenses, Accounts, Goals)"]
    end

    subgraph External["External Market Feeds"]
        BR["TradeLocker (ALPHACAP)\n(Read-Only REST API & CSV)"]
        FF["Forex Factory + TradingView\n+ FinancialJuice / CNBC Wire"]
    end

    subgraph Mac["Mac — App 1: Life Maxxing Command Center"]
        IN["Extractor & Sync Backend\n(HTTP + iCloud Inbox Watcher)"]
        DB[("Local SQLite DB")]
        UI["Executive Command Center UI\n(LARPer Overview, Trading, Wealth, News, Journal)"]
        NT["macOS & Browser Alerts"]
    end

    UP -->|"3s Export Backup -> Share Sheet Shortcut\n(Wi-Fi POST or iCloud Drive Fallback)"| IN
    TA -->|"Tarsi Cloud / Export Sync"| IN
    BR -->|"REST API / CSV Sync"| IN
    FF -->|"Auto-Poll Weekly Feed"| IN
    IN --> DB
    DB --> UI
    IN --> NT
```

---

## System Modules

### 1. Upwell Habit & Routine Bridge *(Locked In)*
Rather than replacing **Upwell** on iPhone (preserving its native iOS widgets, 5:00 AM–9:00 PM reminders, and iCloud safety backup), Life Maxxing extracts directly from Upwell's unencrypted `formatVersion: 3` JSON backups:
- **iPhone Side**: An Apple Shortcut (**"Send to Life Maxxing"**) pinned to the iOS Share Sheet. Tapping *Export Backup $\rightarrow$ Send to Life Maxxing* (~3 seconds) attempts an instant local Wi-Fi `POST` (`http://<mac>.local:8400/api/upwell/ingest`) with a 2-second timeout, automatically falling back to saving into `iCloud Drive/LifeMaxxing/upwell-inbox/` when the Mac is asleep or away from home.
- **Mac Side**: App 1 exposes both the `/api/upwell/ingest` endpoint and a background folder watcher on the synced iCloud Drive inbox folder.
- **Verified Upwell Schema (`formatVersion: 3`)**:
  - `habits`: UUID `id`, `title`, emoji `symbolName`, `categoryIDRaw` (`sleep`, `fitness`, `wellness`, `learning`, `work`, `health`), `goalPeriodRaw` (`daily` vs. `weekly`), `targetCount` (e.g., `5x/wk`, `6x/wk`, `4x/wk`, `1x/day`), `completedDates`, and base64 `reminderSchedulesData`.
  - `completionRecords`: Per-day CRDT operation log (`dayKey` in `Asia/Manila`, `habitID`, `operations` with integer `clock` where the highest `clock` determines final `completed: true/false` state).
  - `deletionMarkers`: Tombstones (`habit|<UUID>`, `todo|<UUID>`) used to prune deleted items cleanly.
  - `preferences.dailyMoodEntries`: 1–5 daily mood scores with timestamps.
  - `todos`: Task `id`, `title`, `priorityRaw` (`normal` / `high`), `isCompleted`, `completedAt`, and `anchorDate`.
  - `sessions` & `journal`: Optional focus sessions and notebook entries.

### 2. Wealth, Tarsi Pro (`Tarsi Cloud`) & Savings Milestones *(Locked In)*
- **100% Automatic Read-Only Cloud Sync**: Uses a one-time Private-window Apple Sign-In session handoff from `web.tarsi.cloud` so App 1 holds an isolated, auto-refreshing Supabase token (`app_profiles` $\rightarrow$ `profile_snapshots`). While App 1 is running, it polls `payload_hash` in the background (`SELECT` only) and pulls new Tarsi transactions, balances, budgets, and goals with zero manual clicks (with JSON/CSV drag-and-drop retained as a backup).
- **Live `PHP ₱` $\leftrightarrow$ `USD $` Multi-Currency Engine**: Keeps Tarsi accounts and spending native in **PHP (`₱`)** and trading accounts native in **USD (`$`)**, automatically fetching and caching live `USD/PHP` exchange rates for accurate combined Net Worth and Savings Milestone calculations (with a `₱ / $` display toggle).
- **Savings Milestones & Spending Intelligence**:
  - **Savings Milestones**: Custom milestone targets (plus synced Tarsi goals) that automatically track progress against synced Tarsi savings/account balances.
  - **Where My Money Goes**: Category spending rankings (`%` of spend), monthly/weekly burn rate, recurring drains, and top expense drivers.

### 3. Trading Journal — TradeLocker (`ALPHACAP`) & Alpha Capital Guardrails *(Locked In)*
- **Exclusively TradeLocker (`ALPHACAP`):** Strictly read-only (`GET` only) sync from `https://demo.tradelocker.com/backend-api` running directly from the user's Mac IP (plus CSV import fallback). Reconstructs round-trip closed trades by grouping `/ordersHistory` filled legs on `positionId` alongside `/instruments` specs and live balance/equity from `/state`, with optional manual fee adjustment for overnight swaps.
- **Pre-Set `$5,000` Alpha Pro 10% Rules:** Tracks `5%` (`$250`) daily loss room, `10%` (`$500`) static max drawdown (`$4,500` permanent floor), Phase 1 (`$500`) / Phase 2 (`$250`) eval targets, and flags trades executed inside Alpha Capital's `-5m` to `+5m` High-Impact news window.
- Enriches synced trades with setup tags, trading session (`Asian`, `London`, `New York`), rule-checklist discipline scores, psychological/emotion tags, chart screenshots, and post-trade notes.

### 4. Dual-Layer Market News Desk & Alerts *(Locked In)*
- **Scheduled Macro (Forex Factory + TradingView):** Pulls `nfs.faireconomy.media/ff_calendar_thisweek.json` (schedule & Red-Folder classification, cached locally) paired with `economic-calendar.tradingview.com/events` for live post-release `Actual` numbers and indicator descriptions. Defaults to **`USD` + `High` (Red Folder)** in `Asia/Manila` (`+08:00`), firing macOS Desktop + Browser notifications and an in-app countdown banner at **`30m` and `5m` before release** (staying active through **`+5m` post-release**). Includes Forex Factory-style explanations, polarity-aware *Usual Effect* rules, and automatic **`BULLISH USD` / `BEARISH USD` / `IN-LINE`** verdict badges.
- **Breaking Market Wire ("Tape-Bomb Radar"):** Polls **FinancialJuice RSS** and **CNBC Top News RSS** every 2–3 minutes for unscheduled market-moving shocks (e.g., legal/export-control scandals, tariffs, emergency Fed remarks, geopolitical escalations), triggering desktop alerts only on editable High-Shock keywords/tickers.

### 5. "LARPer" Executive Command Center *(Locked In)*
- **Aesthetic**: Sleek Executive / Main-Character Command Center—ultra-clean dark institutional aesthetic focusing on net capital, equity curve, goal velocity, habit consistency heatmaps, and cross-domain correlations (e.g., trading win rate vs. Upwell habit execution and mood).
- **Strict Non-Goal**: Zero RPG or gamified elements (no XP bars, character levels, quests, or fantasy ranks).
- **5-Screen App 1 Structure (`D-010`) + Persistent Top Global Strip**:
  - **Top Global Strip**: Live `Asian / London / New York` sessions (`Asia/Manila` `+08:00`), USD Red-Folder countdown (amber `30m`, red during ACG `-5m/+5m`), and sync health pills (`TradeLocker`, `Tarsi Cloud`, `Upwell`, `News Wire`).
  - **Screen 1 — Command Center ("LARPer" Overall Progress)**: Net Liquid Capital (`₱ / $` toggle), Alpha Capital Equity & Target %, 30D Trading Win Rate & Profit Factor, 30D Upwell Consistency % & Streak, Equity & Capital Curve, 365-Day Execution Heatmap, Cross-Domain Alpha Correlations, and 1-click Snapshot / Privacy Mode (`$ / ₱` $\rightarrow$ `%` & `R`).
  - **Screen 2 — Trading Journal & `$5,000` Alpha Pro Risk Desk**: Live `$250` daily / `$500` static drawdown (`$4,500` floor) & Phase 1/2 bars, auto-synced `ALPHACAP` trade log with `-5m/+5m` news flags, Trade Enrichment Drawer (Setup, Rule Checklist `Discipline %`, Emotion, Before/After screenshots, lesson), and Edge Breakdown.
  - **Screen 3 — Wealth, Tarsi Cloud & Savings Milestones**: Dual-currency summary (`₱` + `$` + live `USD/PHP` FX), Savings Milestones with pace-based ETA, and Where My Money Goes category breakdown, burn rate, recurring drains, and searchable ledger.
  - **Screen 4 — News & Tape-Bomb Desk**: USD Red-Folder calendar (`Asia/Manila`) with live `Actual`, Specs & Polarity Verdict Drawer (`BULLISH USD` / `BEARISH USD` / `IN-LINE`), and FinancialJuice + CNBC Breaking Market Wire.

### 6. Daily Journal & Future LLM Slot *(Locked In)*
- **Screen 5 — Daily Journal & Habits Overview**: Upwell daily snapshot card (8 habits respecting weekly/daily targets, mood `1–5`, pending to-dos) auto-attached alongside daily Trading P&L and Tarsi spend, structured Morning Thesis & Evening Debrief with full-text search, and a clean integration boundary for an LLM performance/trading coach in a future iteration.
