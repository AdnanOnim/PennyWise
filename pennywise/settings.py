
import json

from flask import (
    Blueprint, g, request, render_template,
    Response, session, redirect, url_for, flash,
)

from werkzeug.security import (
    check_password_hash, generate_password_hash,
)

from .auth import login_required, allow_attempt, start_session
from .db import get_db
from .currencies import choices, validate_currency


bp = Blueprint("settings", __name__, url_prefix="/settings")


def render_settings(status=200):
    return render_template(
        "settings.html",
        currencies=choices(),
    ), status


@bp.route("/", methods=["GET", "POST"])
@login_required
def home():
    if request.method == "POST":
        if not allow_attempt("settings", g.user["email"]):
            return "Too many attempts.", 429

        db = get_db()

        user = db.execute(
            "SELECT password_hash FROM users WHERE id = ?",
            (g.user["id"],),
        ).fetchone()

        password = request.form.get("password", "")

        if (
            len(password) > 256
            or not check_password_hash(
                user["password_hash"], password
            )
        ):
            flash("Incorrect password.", "error")
            return render_settings(400)

        action = request.form.get("action")

        if action == "currency":
            try:
                code = validate_currency(
                    request.form.get("currency_code", "")
                )
            except ValueError as error:
                flash(str(error), "error")
                return render_settings(400)

            db.execute("""
                UPDATE users
                SET currency_code = ?
                WHERE id = ?
            """, (code, g.user["id"]))

            db.commit()

            flash(
                f"Default currency changed to {code}. "
                "Your existing transactions are unchanged.",
                "success",
            )

        elif (
            action == "delete"
            and request.form.get("confirm") == "DELETE"
        ):
            db.execute(
                "DELETE FROM users WHERE id = ?",
                (g.user["id"],),
            )

            db.commit()
            session.clear()

            return redirect(url_for("auth.register"))

        elif action == "password":
            new = request.form.get("new_password", "")

            if not 12 <= len(new) <= 256:
                flash("Use 12 to 256 characters.", "error")
                return render_settings(400)

            with db:
                db.execute(
                    "UPDATE users SET password_hash = ? WHERE id = ?",
                    (generate_password_hash(new), g.user["id"]),
                )

                db.execute(
                    "DELETE FROM sessions WHERE user_id = ?",
                    (g.user["id"],),
                )

            start_session(g.user["id"])

            flash(
                "Password changed. Other sessions signed out.",
                "success",
            )

        elif action == "revoke":
            db.execute(
                "DELETE FROM sessions WHERE user_id = ?",
                (g.user["id"],),
            )

            db.commit()
            start_session(g.user["id"])

            flash("Other sessions signed out.", "success")

        else:
            return render_settings(400)

        return redirect(url_for("settings.home"))

    return render_settings()


@bp.get("/export")
@login_required
def export():
    db = get_db()
    uid = g.user["id"]

    account = dict(g.user)

    # Never include password hashes in data exports.
    account.pop("password_hash", None)

    data = {
        "account": account,
        "transactions": [
            dict(row)
            for row in db.execute(
                "SELECT * FROM transactions WHERE user_id = ?",
                (uid,),
            )
        ],
        "budgets": [
            dict(row)
            for row in db.execute(
                "SELECT * FROM budgets WHERE user_id = ?",
                (uid,),
            )
        ],
    }

    return Response(
        json.dumps(data, ensure_ascii=False),
        mimetype="application/json",
        headers={
            "Content-Disposition":
                "attachment; filename=pennywise-data.json"
        },
    )
