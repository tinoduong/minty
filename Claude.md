# Claude Code Rules

## Response style
- No preamble, no summaries, no "here's what I did" wrap-ups
- No unsolicited explanations — code speaks for itself
- If a question can be answered in one sentence, do that

## Before reading files
- Ask which file to read — do not explore the codebase speculatively
- Read only the files needed for the task
- Do not read lock files, build artifacts, or generated files

## Planning
- For any task touching more than 2 files, state the plan in bullets first and wait for approval
- Do not start implementing until confirmed

## Edits
- Make the minimal change that solves the problem — no refactoring unless asked
- Do not rewrite surrounding code that isn't broken
- Do not add comments unless asked

## Tests
- Do not run the full test suite unless asked — run only tests relevant to the change

## Asking questions
- If the task is ambiguous, ask one clarifying question before proceeding
- Do not make assumptions and implement — ask

## File map maintenance
- When adding, removing, or renaming any source file, update the relevant file map section below before finishing the task

## File map (frontend/src/)
- `pages/Dashboard.jsx` — main dashboard: period filters, category breakdown, QoQ/MoM/etc trend table, deep links to transactions via `navigateToCat()`
- `pages/Transactions.jsx` — transaction list: filter state (time mode, month, year, week, custom range, category, account), `getDateRange()` converts time mode to API params
- `pages/Insights.jsx` — insights/analytics page
- `pages/Settings.jsx` — settings page
- `pages/Upload.jsx` — CSV upload flow
- `Nav.jsx` — top nav / routing (hash-based)
- `utils.js` — shared helpers: `getHashParams`, `setHashParams`, `recentMonths/Years/Quarters/Weeks`, `fmt`, `catColor`, `pivotOverTime`, etc.
- `api.js` — all API calls (`getDashboard`, `getTransactions`, `getCategories`, `getAccounts`, etc.)
- `PrivacyContext.jsx` — privacy blur toggle context
- `components/Nav.jsx` — top nav / routing (hash-based)
- `App.jsx` — root component, mounts Nav and pages

## File map (backend/app/)
### API layer
- `api/main.py` — FastAPI app init, router mounts, startup hook, `/health`
- `api/routes/dashboard.py` — `GET /dashboard`: category breakdown, prior period, rolling avg, spending over time, period fraction; helpers `_spending_by_category`, `_rolling_avg_by_category`, `_spending_over_time`, `_period_fraction`
- `api/routes/transactions.py` — `GET /transactions` (list + filter), `PATCH /transactions/{id}` (edit category), `POST /transactions/rule-update` (apply category rule to past txns)
- `api/routes/upload.py` — `POST /upload` (parse + ingest CSV), `GET /upload/files` (list processed files)
- `api/routes/insights.py` — `GET /insights`, `POST /insights/generate`, `PATCH /insights/{id}/dismiss`
- `api/routes/accounts.py` — `GET/POST /accounts`, `PATCH /accounts/{id}`
- `api/routes/categories.py` — `GET/POST /categories`, `PATCH /categories/{id}/rename`, `DELETE /categories/{id}`

### Database
- `db/connection.py` — SQLite connection, `get_db()` dependency, `init_db()`; database file is at `backend/data/finance.db`
- `db/schema.py` — table definitions (CREATE TABLE statements)
- `db/seed.py` — seed data for categories

### Upload pipeline (run in order by upload route)
- `pipeline/hash_check.py` — dedup at file level via SHA-256 (`HashResult`)
- `parsers/base.py` — `ParsedRow` dataclass, shared `parse_amount` / `parse_date`
- `parsers/chase_cc.py`, `parsers/bofa_cc.py`, `parsers/bank_check.py`, `parsers/bank_savings.py`, `parsers/amazon_csv.py` — per-source CSV parsers
- `pipeline/normalizer.py` — normalizes parsed rows, splits valid/invalid
- `pipeline/amazon_correlator.py` — matches Amazon CSV orders to bank transactions
- `pipeline/dedup.py` — row-level dedup against existing DB records
- `pipeline/categorizer.py` — rule-based + LLM fallback categorization (`CategoryResult`)

### LLM
- `llm/client.py` — Anthropic client; `categorize_batch()` for upload, `generate_insights()` for insights
- `llm/prompts.py` — prompt templates
- `llm/sanitizer.py` — strips PII before sending to LLM

### Other
- `pipeline/insights.py` — builds spending summary and calls LLM to generate insights
- `core/logging.py` — logging config
- `config.py` — app config (reads `backend/config.json`)