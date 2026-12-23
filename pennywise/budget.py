
from datetime import date, timedelta

from flask import (
    Blueprint, flash, g, redirect,
    render_template, request, url_for,
)

from . import stats
from .auth import login_required
from .db import get_db
from .currencies import currency
from .money import format_money, parse_amount, pence_to_input


bp = Blueprint("budget", __name__, url_prefix="/budget")

WARNING_PERCENT = 80


def get_limit(user_id, currency_code=None):
    code = stats.resolve_currency(user_id, currency_code)

    row = get_db().execute(
        """
        SELECT monthly_limit_pence
        FROM budgets
        WHERE user_id = ? AND currency_code = ?
        """,
        (user_id, code),
    ).fetchone()

    return row["monthly_limit_pence"] if row else None


def budget_status(limit_pence, spent_pence, today):
    remaining = limit_pence - spent_pence

    if spent_pence > limit_pence:
        state = "over"

    elif spent_pence * 100 >= limit_pence * WARNING_PERCENT:
        state = "warning"

    else:
        state = "ok"

    days_left = (stats.add_months(today, 1) - today).days

    return {
        "limit": limit_pence,
        "spent": spent_pence,
        "remaining": remaining,
        "percent": round(spent_pence * 100 / limit_pence),
        "state": state,
        "days_left": days_left,
        "daily_allowance": max(remaining, 0) // days_left,
    }


def current_status(user_id, today, currency_code=None):
    code = stats.resolve_currency(user_id, currency_code)

    limit_pence = get_limit(user_id, code)

    if limit_pence is None:
        return None

    spent = stats.totals(
        user_id,
        start=stats.first_of_month(today),
        end=today + timedelta(days=1),
        currency_code=code,
    )["expenses"]

    return budget_status(limit_pence, spent, today)


def flash_budget_alert(user_id, today, currency_code=None):
    code = stats.resolve_currency(user_id, currency_code)

    status = current_status(user_id, today, code)

    if status is None:
        return

    if status["state"] == "over":
        overspend = format_money(
            -status["remaining"], code
        )

        flash(
            f"You're over your monthly budget by "
            f"{overspend}. ({code})",
            "error",
        )

    elif status["state"] == "warning":
        flash(
            f"Heads up: you've used {status['percent']}% "
            f"of your monthly budget. "
            f"{format_money(status['remaining'], code)} left. "
            f"({code})",
            "warning",
        )


@bp.route("/", methods=("GET", "POST"))
@login_required
def home():
    user_id = g.user["id"]
    code = currency()
    today = date.today()
    error = None

    if request.method == "POST":
        try:
            new_limit = parse_amount(
                request.form.get("limit", ""), code
            )

        except ValueError as problem:
            error = str(problem)

        else:
            db = get_db()

            db.execute(
                """
                INSERT INTO budgets (
                    user_id,
                    currency_code,
                    monthly_limit_pence
                )
                VALUES (?, ?, ?)
                ON CONFLICT (user_id, currency_code)
                DO UPDATE SET
                    monthly_limit_pence =
                        excluded.monthly_limit_pence,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (user_id, code, new_limit),
            )

            db.commit()

            flash(
                f"Monthly budget set to "
                f"{format_money(new_limit, code)}. ({code})",
                "success",
            )

            return redirect(url_for("budget.home"))

    month_start = stats.first_of_month(today)
    end = today + timedelta(days=1)

    limit_pence = get_limit(user_id, code)

    status = current_status(user_id, today, code)

    spent_this_month = stats.totals(
        user_id,
        start=month_start,
        end=end,
        currency_code=code,
    )["expenses"]

    categories = stats.spending_by_category(
        user_id,
        month_start,
        end,
        code,
    )

    if error:
        limit_input = request.form.get("limit", "")

    elif limit_pence:
        limit_input = pence_to_input(limit_pence, code)

    else:
        limit_input = ""

    page = render_template(
        "budget.html",
        status=status,
        spent_this_month=spent_this_month,
        categories=categories,
        limit_input=limit_input,
        error=error,
        warning_percent=WARNING_PERCENT,
        month_name=today.strftime("%B"),
        currency_code=code,
    )

    return page, (400 if error else 200)


@bp.route("/remove", methods=("POST",))
@login_required
def remove():
    db = get_db()

    db.execute(
        """
        DELETE FROM budgets
        WHERE user_id = ? AND currency_code = ?
        """,
        (g.user["id"], currency()),
    )

    db.commit()

    flash("Monthly budget removed.", "info")

    return redirect(url_for("budget.home"))
