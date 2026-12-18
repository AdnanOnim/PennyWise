from datetime import date, timedelta

from flask import Blueprint, g, render_template

from . import budget, stats
from .auth import login_required

bp = Blueprint("dashboard", __name__)


@bp.route("/dashboard")
@login_required
def home():
    user_id = g.user["id"]
    today = date.today()
    month_start = stats.first_of_month(today)

    all_time = stats.totals(user_id, end=today + timedelta(days=1))
    this_month = stats.totals(user_id, start=month_start, end=today + timedelta(days=1))
    recent = stats.recent_transactions(user_id)
    budget_status = budget.current_status(user_id, today)

    # passed to dashboard.js as JSON
    from .currencies import currency, precision
    chart_data = {
        "currency": currency(),
        "scale": 10 ** precision(),
        "monthly": stats.monthly_totals(user_id, today, months=6),
        "daily": stats.daily_spending_this_month(user_id, today),
        "monthName": today.strftime("%B"),
        "limit": budget_status["limit"] if budget_status else None,
    }

    return render_template(
        "dashboard.html",
        all_time=all_time,
        this_month=this_month,
        recent=recent,
        budget=budget_status,
        chart_data=chart_data,
        today=today,
    )
