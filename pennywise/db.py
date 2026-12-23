
import sqlite3
from flask import current_app, g


DATABASE_VERSION = 2


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"]
        )
        g.db.execute("PRAGMA busy_timeout = 5000")
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")

    return g.db


def close_db(error=None):
    db = g.pop("db", None)

    if db is not None:
        db.close()


def get_columns(db, table):
    return {
        row["name"]
        for row in db.execute(f"PRAGMA table_info({table})")
    }


def migrate_to_version_1(db):
    if "currency_code" not in get_columns(db, "users"):
        db.execute("""
            ALTER TABLE users
            ADD COLUMN currency_code TEXT
            NOT NULL DEFAULT 'GBP'
        """)

    db.execute("PRAGMA user_version = 1")


def migrate_to_version_2(db):
    # Rebuild transactions with a required currency.
    columns = get_columns(db, "transactions")

    currency_expression = (
        "COALESCE(t.currency_code, u.currency_code)"
        if "currency_code" in columns
        else "u.currency_code"
    )

    db.execute("""
        CREATE TABLE transactions_v2 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL
                REFERENCES users(id) ON DELETE CASCADE,
            type TEXT NOT NULL
                CHECK (type IN ('income', 'expense')),
            amount_pence INTEGER NOT NULL
                CHECK (amount_pence > 0),
            currency_code TEXT NOT NULL,
            description TEXT NOT NULL,
            category TEXT NOT NULL,
            date TEXT NOT NULL,
            created_at TEXT NOT NULL
                DEFAULT CURRENT_TIMESTAMP
        )
    """)

    db.execute(f"""
        INSERT INTO transactions_v2 (
            id, user_id, type, amount_pence,
            currency_code, description,
            category, date, created_at
        )
        SELECT
            t.id, t.user_id, t.type, t.amount_pence,
            {currency_expression}, t.description,
            t.category, t.date, t.created_at
        FROM transactions t
        JOIN users u ON u.id = t.user_id
    """)

    db.execute("DROP TABLE transactions")
    db.execute("""
        ALTER TABLE transactions_v2
        RENAME TO transactions
    """)

    # Rebuild budgets to allow one budget per currency.
    columns = get_columns(db, "budgets")

    currency_expression = (
        "COALESCE(b.currency_code, u.currency_code)"
        if "currency_code" in columns
        else "u.currency_code"
    )

    db.execute("""
        CREATE TABLE budgets_v2 (
            user_id INTEGER NOT NULL
                REFERENCES users(id) ON DELETE CASCADE,
            currency_code TEXT NOT NULL,
            monthly_limit_pence INTEGER NOT NULL
                CHECK (monthly_limit_pence > 0),
            updated_at TEXT NOT NULL
                DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (user_id, currency_code)
        )
    """)

    db.execute(f"""
        INSERT INTO budgets_v2 (
            user_id, currency_code,
            monthly_limit_pence, updated_at
        )
        SELECT
            b.user_id, {currency_expression},
            b.monthly_limit_pence, b.updated_at
        FROM budgets b
        JOIN users u ON u.id = b.user_id
    """)

    db.execute("DROP TABLE budgets")
    db.execute("""
        ALTER TABLE budgets_v2
        RENAME TO budgets
    """)

    db.execute("""
        CREATE INDEX IF NOT EXISTS
        idx_transactions_user_date
        ON transactions (user_id, date)
    """)

    db.execute("""
        CREATE INDEX IF NOT EXISTS
        idx_transactions_user_currency_date
        ON transactions (user_id, currency_code, date)
    """)

    db.execute("PRAGMA user_version = 2")


def init_db():
    db = get_db()

    version = db.execute(
        "PRAGMA user_version"
    ).fetchone()[0]

    if version > DATABASE_VERSION:
        raise RuntimeError(
            "Database version is newer than this application."
        )

    with current_app.open_resource("schema.sql") as f:
        db.executescript(f.read().decode("utf-8"))

    db.execute("BEGIN IMMEDIATE")

    try:
        version = db.execute(
            "PRAGMA user_version"
        ).fetchone()[0]

        if version > DATABASE_VERSION:
            raise RuntimeError("Unsupported database version.")

        if version < 1:
            migrate_to_version_1(db)

        # Also handle the earlier intermediate migration.
        transaction_columns = {
            row["name"]: row
            for row in db.execute(
                "PRAGMA table_info(transactions)"
            )
        }

        budget_columns = {
            row["name"]: row
            for row in db.execute(
                "PRAGMA table_info(budgets)"
            )
        }

        needs_migration = (
            version < 2
            or "currency_code" not in transaction_columns
            or not transaction_columns["currency_code"]["notnull"]
            or "currency_code" not in budget_columns
            or not budget_columns["currency_code"]["pk"]
        )

        if needs_migration:
            migrate_to_version_2(db)

        db.commit()

    except Exception:
        db.rollback()
        raise


def init_app(app):
    app.teardown_appcontext(close_db)

    with app.app_context():
        init_db()
