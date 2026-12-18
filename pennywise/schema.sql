CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL,
    email         TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    currency_code TEXT NOT NULL DEFAULT 'GBP',
    created_at    TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS transactions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type         TEXT    NOT NULL CHECK (type IN ('income', 'expense')),
    amount_pence INTEGER NOT NULL CHECK (amount_pence > 0),  -- stored in pence to avoid float errors
    description  TEXT    NOT NULL,
    category     TEXT    NOT NULL,  -- validated in transactions.py
    date         TEXT    NOT NULL,  -- YYYY-MM-DD
    created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_transactions_user_date ON transactions (user_id, date);

-- One row per user. Kept as a separate table so existing databases pick it up
-- without needing an ALTER TABLE.
CREATE TABLE IF NOT EXISTS budgets (
    user_id             INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    monthly_limit_pence INTEGER NOT NULL CHECK (monthly_limit_pence > 0),
    updated_at          TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS login_attempts (key TEXT PRIMARY KEY, count INTEGER NOT NULL, expires INTEGER NOT NULL);

CREATE TABLE IF NOT EXISTS sessions (
 token_hash TEXT PRIMARY KEY,
 user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 expires INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
