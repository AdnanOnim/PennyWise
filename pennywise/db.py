import sqlite3

from flask import current_app, g


def get_db():
    """Return the database connection for this request (opened on first use)."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.execute("PRAGMA busy_timeout = 5000")
        g.db.row_factory = sqlite3.Row  # lets us use row["email"] instead of row[2]
        g.db.execute("PRAGMA foreign_keys = ON")  # off by default in SQLite
    return g.db


def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    with current_app.open_resource("schema.sql") as f:
        db.executescript(f.read().decode("utf-8"))
    db.execute("BEGIN IMMEDIATE")
    try:
        columns = {row["name"] for row in db.execute("PRAGMA table_info(users)")}
        if "currency_code" not in columns:
            db.execute("ALTER TABLE users ADD COLUMN currency_code TEXT NOT NULL DEFAULT 'GBP'")
        db.execute("PRAGMA user_version = 1")
        db.commit()
    except Exception:
        db.rollback()
        raise


def init_app(app):
    app.teardown_appcontext(close_db)
    # schema.sql only uses CREATE ... IF NOT EXISTS, so this is safe on every start
    with app.app_context():
        init_db()
