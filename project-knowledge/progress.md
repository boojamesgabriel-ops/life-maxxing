# Project Progress Log

Chronological record of research, technical verifications, decisions, and verified implementation milestones (all timestamps in `Asia/Manila`, `UTC+08:00`).

---

## 2026-12-17

- **`2026-12-17 20:48 +08:00` — Project Inception & Feature Mapping**
  - Outlined candidate feature pillars across Daily Journaling, Upwell & Tarsi ingestion, Trading Journal, Forex Factory alerts, and Cross-Domain Correlations.
  - Verified initial workspace `/Users/jameseyo/Code/life-maxxing` was empty.

- **`2026-12-17 20:50–20:56 +08:00` — Upwell & Tarsi API Feasibility Audit**
  - Audited *Upwell: Habit & Todo Tracker* (iOS-only, local-first + private iCloud sync, manual backup export, no public REST API).
  - Audited *Tarsi* (`tarsi.cloud`, local-first finance app with CSV/JSON export and optional paid `Tarsi Cloud` sync to `web.tarsi.cloud`).
  - User confirmed active **Tarsi Pro (`Tarsi Cloud`)** subscription.

- **`2026-12-17 20:59 +08:00` — Core Requirements Selection**
  - User selected target trading platforms (**TradeLocker / Match-Trader**), Command Center aesthetic (**Sleek Executive / Main-Character Command Center — no RPG elements**), notification delivery (**In-app live countdown + Desktop/Browser notifications**), and local Mac + iPhone workflow.
  - Checked local macOS environment: Apple Silicon Mac with `/usr/bin/python3` (`3.9.6`), `/usr/bin/sqlite3`, `/opt/homebrew/bin/brew`; `node` not installed.

- **`2026-12-17 21:40–21:42 +08:00` — Planning Pause & Scaffold Freeze**
  - Halted premature backend scaffolding (`backend/config.py`, `backend/db.py`, and 4 draft files in `backend/connectors/`).
  - Per user direction, left those 6 draft files untouched and returned strictly to planning mode.

- **`2026-12-17 21:43–21:51 +08:00` — iPhone Habit App vs. Upwell Extractor Evaluation**
  - Evaluated offline PWA vs. native Xcode sideloading (documented Apple's 7-day free provisioning profile expiration rule).
  - Checked Apple Silicon Mac App Store backdoor: user confirmed **Upwell is not available on Mac** (developer opted out).
  - Designed the **Upwell Share-Sheet Extractor Bridge** (iOS Share-Sheet Shortcut $\rightarrow$ instant Wi-Fi `POST` to Mac with automatic iCloud Drive watched-folder fallback when Mac is asleep).

- **`2026-12-17 22:00 +08:00` — Real Upwell Backup Verification (`Upwell-Backup-2026-12-17.json`)**
  - Inspected user's exported backup `/Users/jameseyo/Downloads/Upwell-Backup-2026-12-17.json` (2,275 lines) and Upwell iCloud settings screenshot.
  - **Verified Findings:**
    1. Backup is **100% unencrypted plaintext JSON (`formatVersion: 3`)**.
    2. Contains all 8 active user habits (`Wake up early`, `Meditate & Pray`, `Run`, `Attend Class`, `Workout`, `Read`, `Deep work`, `Eat Healthy`) with emojis, categories, daily/weekly `goalPeriodRaw` + `targetCount`, base64 `reminderSchedulesData`, CRDT `completionRecords` (`Asia/Manila` `dayKey` + `clock`), `deletionMarkers`, `dailyMoodEntries` (1–5 mood ratings), and `todos`.
    3. Confirmed from internal record keys (`todo|<UUID>`, vector clocks, base64 record payloads) that Upwell's *Sync with iCloud* uses Apple's private CloudKit database rather than iCloud Drive files.

- **`2026-12-17 22:14 +08:00` — Knowledge Base & `AGENTS.md` Initialized**
  - Locked in the **Upwell Share-Sheet Extractor Bridge** (`D-005`).
  - Created `AGENTS.md` and `project-knowledge/` (`overview.md`, `status.md`, `decisions.md`, `progress.md`) tailored to Life Maxxing.

- **`2026-12-17 22:21 +08:00` — Tarsi Cloud (`web.tarsi.cloud`) Technical Verification**
  - Inspected `web.tarsi.cloud` public Expo Web bundle to verify real sync capabilities (no guesswork).
  - **Verified Findings:**
    1. `Tarsi Cloud` uses a **Supabase** backend (`app_profiles` and `profile_snapshots` tables) authenticated via **Google or Apple OAuth** (Supabase JWT `access_token` + `refresh_token`).
    2. `profile_snapshots.payload.snapshot` is **unencrypted structured JSON** containing `accounts`, `accountGroups`, `expenses`, `recurringExpenses`, `incomes`, `recurringIncomes`, `goals`, `transfers`, `creditPayments`, `installmentPlans`, `debts`, `receivables`, `categoryBudgets`, and `streakPreferences`, with change detection via `payload_hash` and `updated_at`.
    3. Confirmed **100% automatic read-only background sync** is feasible without headless browser scraping, alongside native Tarsi JSON/CSV export fallback.

- **`2026-12-17 22:33 +08:00` — Locked In Tarsi Cloud, `PHP/USD` FX Conversion & Wealth Scope**
  - Verified Tarsi's Apple OAuth PKCE setup in `web.tarsi.cloud`; designed one-time Private-window session handoff so App 1 owns a dedicated Supabase `refresh_token` without refresh-token collision.
  - Locked in automatic live `PHP (₱) <-> USD ($)` currency conversion, **Savings Milestones**, and **Where My Money Goes** spending breakdown (`D-007`).

- **`2026-12-17 22:37–23:49 +08:00` — Live Market News & Breaking Wire Verification**
  - Tested `https://nfs.faireconomy.media/ff_calendar_thisweek.json` (`132` weekly events: `title`, `country`, `date`, `impact`, `forecast`, `previous`; confirmed no `actual` print and `forexfactory.com` HTML is Cloudflare-gated).
  - Tested `https://economic-calendar.tradingview.com/events` (`141` US events returned with live `actual`, `forecast`, `previous`, `source`, and `comment` descriptions).
  - Tested breaking-news RSS feeds: **FinancialJuice RSS** (`100` live items up to the minute) and **CNBC Top News RSS** (`30` live items) both caught the live Nvidia/Huang export-control story; rejected Dow Jones/MarketWatch public realtime RSS after confirming stale 2025 timestamps.

---

## 2026-12-18

- **`2026-12-18 00:07 +08:00` — Locked In News Engine (`D-008`) & TradeLocker / Alpha Capital Group (`D-009`)**
  - Verified TradeLocker OpenAPI (`public-api.tradelocker.com/llms.txt`, `/trade/config`, `/ordersHistory` leg grouping by `positionId`) and Alpha Capital Group setup (`ALPHACAP` on `demo.tradelocker.com`, `$5,000` Alpha Pro 10% parameters: `$250` 5% daily limit, `$4,500` 10% static floor, `-5m/+5m` High-Impact news rule).
  - Locked in `D-008` and `D-009` across `project-knowledge/`; all 4 external data pipelines are now finalized, leaving App 1's screen/feature blueprint as the final planning step before building.

- **`2026-12-18 00:16 +08:00` — Locked In App 1 Five-Screen Blueprint (`D-010`) & Design-First Gate (`D-011`)**
  - Locked in App 1's 5-screen functional blueprint + persistent top Global Market Strip (`D-010`) and established the UI/UX design-first gate (`D-011`).
  - Functional planning is 100% complete; zero code touched, standing by for user signal to begin the design phase.
