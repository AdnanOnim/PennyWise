
from datetime import date, timedelta

from flask import Blueprint, g, render_template

from . import budget, stats
from .auth import login_required
from .currencies import currency, precision


bp = Blueprint("dashboard", __name__)


@bp.route("/dashboard")
@login_required
def home():
    user_id = g.user["id"]
    today = date.today()
    month_start = stats.first_of_month(today)

    # The user's current default currency
    code = currency()

    # Calculate totals only for the selected currency
    all_time = stats.totals(
        user_id,
        end=today + timedelta(days=1),
        currency_code=code,
    )

    this_month = stats.totals(
        user_id,
        start=month_start,
        end=today + timedelta(days=1),
        currency_code=code,
    )

    # Recent transactions in the selected currency
    recent = stats.recent_transactions(
        user_id,
        today=today,
        currency_code=code,
    )

    # Separate balances for every recorded currency
    balances = stats.balances_by_currency(
        user_id,
        today,
    )

    # Monthly budget for the selected currency
    budget_status = budget.current_status(
        user_id,
        today,
        currency_code=code,
    )

    # Chart data for the selected currency
    chart_data = {
        "currency": code,
        "scale": 10 ** precision(code),

        "monthly": stats.monthly_totals(
            user_id,
            today,
            months=6,
            currency_code=code,
        ),

        "daily": stats.daily_spending_this_month(
            user_id,
            today,
            currency_code=code,
        ),

        "monthName": today.strftime("%B"),

        "limit": (
            budget_status["limit"]
            if budget_status
            else None
        ),
    }

    return render_template(
        "dashboard.html",
        all_time=all_time,
        this_month=this_month,
        recent=recent,
        budget=budget_status,
        chart_data=chart_data,
        today=today,
        balances=balances,
        currency_code=code,
    )
