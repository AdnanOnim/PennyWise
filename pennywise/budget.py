from datetime import date, timedelta

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from . import stats
from .auth import login_required
from .db import get_db
from .money import format_money, parse_amount, pence_to_input

bp = Blueprint("budget", __name__, url_prefix="/budget")

WARNING_PERCENT = 80


def get_limit(user_id):
    row = get_db().execute(
        "SELECT monthly_limit_pence FROM budgets WHERE user_id = ?", (user_id,)
    ).fetchone()
    return row["monthly_limit_pence"] if row else None


def budget_status(limit_pence, spent_pence, today):
    """Work out where the user is against their limit this month.

    state is "ok", "warning" (WARNING_PERCENT or more used) or "over".
    """
    remaining = limit_pence - spent_pence

    # compare whole numbers so 79.6% doesn't get rounded up to 80%
    if spent_pence > limit_pence:
        state = "over"
    elif spent_pence * 100 >= limit_pence * WARNING_PERCENT:
        state = "warning"
    else:
        state = "ok"

    days_left = (stats.add_months(today, 1) - today).days  # includes today

    return {
        "limit": limit_pence,
        "spent": spent_pence,
        "remaining": remaining,
        "percent": round(spent_pence * 100 / limit_pence),
        "state": state,
        "days_left": days_left,
        "daily_allowance": max(remaining, 0) // days_left,
    }


def current_status(user_id, today):
    """Budget status for this month, or None if the user hasn't set a limit."""
    limit_pence = get_limit(user_id)
    if limit_pence is None:
        return None
    spent = stats.totals(
        user_id, start=stats.first_of_month(today), end=today + timedelta(days=1)
    )["expenses"]
    return budget_status(limit_pence, spent, today)


def flash_budget_alert(user_id, today):
    status = current_status(user_id, today)
    if status is None:
        return
    if status["state"] == "over":
        overspend = format_money(-status["remaining"])
        flash(f"You're over your monthly budget by {overspend}.", "error")
    elif status["state"] == "warning":
        flash(
            f"Heads up: you've used {status['percent']}% of your monthly budget. "
            f"{format_money(status['remaining'])} left.",
            "warning",
        )


@bp.route("/", methods=("GET", "POST"))
@login_required
def home():
    user_id = g.user["id"]
    today = date.today()
    error = None

    if request.method == "POST":
        try:
            new_limit = parse_amount(request.form.get("limit", ""))
        except ValueError as problem:
            error = str(problem)
        else:
            db = get_db()
            db.execute(
                "INSERT INTO budgets (user_id, monthly_limit_pence) VALUES (?, ?)"
                " ON CONFLICT (user_id) DO UPDATE SET"
                " monthly_limit_pence = excluded.monthly_limit_pence,"
                " updated_at = CURRENT_TIMESTAMP",
                (user_id, new_limit),
            )
            db.commit()
            flash(f"Monthly budget set to {format_money(new_limit)}.", "success")
            return redirect(url_for("budget.home"))

    month_start = stats.first_of_month(today)
    next_month = today + timedelta(days=1)
    limit_pence = get_limit(user_id)
    status = current_status(user_id, today)
    spent_this_month = stats.totals(user_id, start=month_start, end=next_month)["expenses"]
    categories = stats.spending_by_category(user_id, month_start, next_month)

    if error:
        limit_input = request.form.get("limit", "")
    elif limit_pence:
        limit_input = pence_to_input(limit_pence)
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
    )
    return page, (400 if error else 200)


@bp.route("/remove", methods=("POST",))
@login_required
def remove():
    db = get_db()
    db.execute("DELETE FROM budgets WHERE user_id = ?", (g.user["id"],))
    db.commit()
    flash("Monthly budget removed.", "info")
    return redirect(url_for("budget.home"))
