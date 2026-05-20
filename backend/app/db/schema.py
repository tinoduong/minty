SCHEMA_SQL = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

-- ─── accounts ────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS accounts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    nickname    TEXT    NOT NULL,
    last4       TEXT    NOT NULL CHECK(length(last4) = 4),
    type        TEXT    NOT NULL CHECK(type IN (
                    'credit','checking','savings','amazon',
                    'investment','income','brokerage','retirement'
                )),
    owner       TEXT    NOT NULL DEFAULT 'joint' CHECK(owner IN ('joint','person_1','person_2')),
    file_format TEXT    CHECK(file_format IN ('chase_cc','bofa_cc','bank_checking','bank_savings')),
    active      INTEGER NOT NULL DEFAULT 1,
    created_at  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

-- ─── categories ──────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS categories (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    parent_id   INTEGER REFERENCES categories(id) ON DELETE RESTRICT,
    rules_json  TEXT    NOT NULL DEFAULT '[]',
    protected   INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
    UNIQUE(name, parent_id)
);

-- ─── processed_files ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS processed_files (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    sha256       TEXT    NOT NULL UNIQUE,
    filename     TEXT    NOT NULL,
    uploaded_at  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
    account_id   INTEGER NOT NULL REFERENCES accounts(id),
    file_type    TEXT    NOT NULL CHECK(file_type IN ('chase_cc','bofa_cc','bank_checking','bank_savings')),
    period_start TEXT,
    period_end   TEXT,
    record_count INTEGER,
    raw_text     TEXT
);

-- ─── transactions ─────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS transactions (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    date                TEXT    NOT NULL,
    post_date           TEXT,
    merchant_raw        TEXT    NOT NULL,
    amount              REAL    NOT NULL CHECK(amount >= 0),
    direction           TEXT    NOT NULL CHECK(direction IN ('debit','credit')),
    transaction_type    TEXT    NOT NULL DEFAULT 'unknown' CHECK(transaction_type IN (
                            'spending','cc_payment','transfer','income',
                            'investment','dividend','unknown'
                        )),
    account_id          INTEGER NOT NULL REFERENCES accounts(id),
    category_id         INTEGER REFERENCES categories(id),
    subcategory_id      INTEGER REFERENCES categories(id),
    manually_overridden INTEGER NOT NULL DEFAULT 0,
    source_file_id      INTEGER REFERENCES processed_files(id),
    source_category     TEXT,
    reference_number    TEXT,
    notes               TEXT,
    created_at          TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

-- Enforce unique (name, parent) for top-level categories where parent_id IS NULL
-- (SQLite treats NULL != NULL in UNIQUE constraints, so we need a COALESCE-based index)
CREATE UNIQUE INDEX IF NOT EXISTS uniq_cat_name_parent ON categories(name, COALESCE(parent_id, -1));

CREATE INDEX IF NOT EXISTS idx_transactions_date     ON transactions(date);
CREATE INDEX IF NOT EXISTS idx_transactions_account  ON transactions(account_id);
CREATE INDEX IF NOT EXISTS idx_transactions_category ON transactions(category_id);
CREATE INDEX IF NOT EXISTS idx_transactions_type     ON transactions(transaction_type);

-- ─── amazon_orders ───────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS amazon_orders (
    order_id    TEXT    PRIMARY KEY,
    account_id  INTEGER NOT NULL REFERENCES accounts(id),
    order_date  TEXT    NOT NULL,
    total       REAL    NOT NULL,
    items_json  TEXT    NOT NULL DEFAULT '[]',
    created_at  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

-- ─── amazon_charges ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS amazon_charges (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_id    INTEGER NOT NULL REFERENCES transactions(id),
    order_id          TEXT    REFERENCES amazon_orders(order_id),
    match_confidence  TEXT    NOT NULL CHECK(match_confidence IN ('exact','partial','unmatched')),
    created_at        TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

-- ─── monthly_insights ────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS monthly_insights (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    month         TEXT    NOT NULL,
    generated_at  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
    insight_type  TEXT    NOT NULL,
    insight_json  TEXT    NOT NULL DEFAULT '{}',
    dismissed     INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_insights_month ON monthly_insights(month);
"""
