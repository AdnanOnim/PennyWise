import functools
import re
import sqlite3
import time
import secrets
import hashlib
from .currencies import CURRENCIES, choices

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_db

bp = Blueprint("auth", __name__, url_prefix="/auth")

MIN_PASSWORD_LENGTH = 8
# Equalise password verification work for unknown accounts.
DUMMY_PASSWORD_HASH = generate_password_hash("not-a-real-account-password")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@bp.before_app_request
def load_logged_in_user():
    user_id = session.get("user_id")
    token = session.get("login_token")
    if user_id is None or not isinstance(token, str):
        g.user = None
    else:
        g.user = get_db().execute(
            "SELECT id, name, email, currency_code FROM users WHERE id = ? AND EXISTS "
            "(SELECT 1 FROM sessions WHERE user_id = users.id AND token_hash = ? AND expires > ?)",
            (user_id, hashlib.sha256(token.encode()).hexdigest(), int(time.time()))
        ).fetchone()


def login_required(view):
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            flash("Please log in to continue.", "info")
            return redirect(url_for("auth.login"))
        return view(**kwargs)

    return wrapped_view


@bp.route("/register", methods=("GET", "POST"))
def register():
    if request.method == "POST":
        if not allow_attempt("register"):
            return "Too many attempts. Try again later.", 429
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        code = request.form.get("currency", "GBP")
        error = None
        if code not in CURRENCIES:
            error = "Choose a supported currency."
        elif len(name) > 100 or len(email) > 254 or len(password) > 256:
            error = "Input is too long."
        elif not name:
            error = "Please enter your name."
        elif not EMAIL_PATTERN.match(email):
            error = "Please enter a valid email address."
        elif len(password) < MIN_PASSWORD_LENGTH:
            error = f"Password must be at least {MIN_PASSWORD_LENGTH} characters."

        if error is None:
            db = get_db()
            try:
                cursor = db.execute(
                    "INSERT INTO users (name, email, password_hash, currency_code) VALUES (?, ?, ?, ?)",
                    (name, email, generate_password_hash(password), code),
                )
                db.commit()
            except sqlite3.IntegrityError:
                error = "An account with that email already exists."
            else:
                start_session(cursor.lastrowid)
                flash(f"Welcome to PennyWise, {name}!", "success")
                return redirect(url_for("dashboard.home"))

        flash(error, "error")

    return render_template("auth/register.html", currencies=choices())


@bp.route("/login", methods=("GET", "POST"))
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not allow_attempt("login", email):
            return "Too many attempts. Try again later.", 429
        if len(password) > 256 or len(email) > 254:
            return "Invalid credentials.", 400
        user = get_db().execute(
            "SELECT id, name, password_hash FROM users WHERE email = ?", (email,)
        ).fetchone()

        # same message either way so the form doesn't reveal which emails exist
        valid_password = check_password_hash(user["password_hash"] if user else DUMMY_PASSWORD_HASH, password)
        if user is None or not valid_password:
            flash("Incorrect email or password.", "error")
        else:
            start_session(user["id"])
            return redirect(url_for("dashboard.home"))

    return render_template("auth/login.html")


# POST only, otherwise any site could log people out with a link
@bp.route("/logout", methods=("POST",))
def logout():
    revoke_session()
    session.clear()
    flash("You've been logged out.", "info")
    return redirect(url_for("auth.login"))


def allow_attempt(action, email=None):
    from flask import current_app
    if current_app.testing and not current_app.config.get("TEST_RATE_LIMITS"):
        return True
    db = get_db()
    now = int(time.time())
    limits = [(action + ":ip:" + (request.remote_addr or "unknown"),
               20 if action == "login" else 10)]
    if email is not None and len(email) <= 254:
        import hashlib
        limits.append((action + ":account:" + hashlib.sha256(email.encode()).hexdigest(), 20))
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("DELETE FROM login_attempts WHERE expires <= ?", (now,))
        allowed = True
        for key, limit in limits:
            db.execute("INSERT INTO login_attempts VALUES (?, 1, ?) ON CONFLICT(key) DO UPDATE SET count=count+1", (key, now+900))
            count = db.execute("SELECT count FROM login_attempts WHERE key=?", (key,)).fetchone()[0]
            allowed = allowed and count <= limit
    return allowed


def revoke_session():
    token = session.get("login_token")
    if isinstance(token, str):
        db = get_db()
        db.execute("DELETE FROM sessions WHERE token_hash = ?", (hashlib.sha256(token.encode()).hexdigest(),))
        db.commit()


def start_session(user_id):
    revoke_session()
    session.clear()
    token = secrets.token_urlsafe(32)
    db = get_db()
    now = int(time.time())
    db.execute("DELETE FROM sessions WHERE expires <= ?", (now,))
    db.execute("INSERT INTO sessions VALUES (?, ?, ?)", (hashlib.sha256(token.encode()).hexdigest(), user_id, now + 86400))
    db.commit()
    session["user_id"] = user_id
    session["login_token"] = token
