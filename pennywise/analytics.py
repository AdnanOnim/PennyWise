from datetime import date, timedelta

from flask import Blueprint, g, render_template, request

from . import stats
from .auth import login_required
from .money import format_money

bp = Blueprint("analytics", __name__, url_prefix="/analytics")

PERIODS = (3, 6, 12)
DEFAULT_PERIOD = 6


def summarise(monthly):
    total_income = sum(m["income"] for m in monthly)
    total_expenses = sum(m["expenses"] for m in monthly)
    savings = total_income - total_expenses

    # Average from the first month with any activity. Otherwise a new user's
    # salary gets divided by months before they signed up.
    first_active = next(
        (i for i, m in enumerate(monthly) if m["income"] or m["expenses"]), None
    )
    months = len(monthly) - first_active if first_active is not None else len(monthly)

    return {
        "months_counted": months,
        "income": total_income,
        "expenses": total_expenses,
        "savings": savings,
        "savings_rate": round(savings * 100 / total_income) if total_income else None,
        "avg_income": round(total_income / months),
        "avg_expenses": round(total_expenses / months),
        "avg_savings": round(savings / months),
    }


def build_insights(summary, monthly, categories):
    insights = []

    if categories:
        top = categories[0]
        all_spending = sum(c["total"] for c in categories)
        share = round(top["total"] * 100 / all_spending)
        insights.append(
            f"{top['category']} is your biggest spending category: "
            f"{format_money(top['total'])}, {share}% of everything you spent."
        )

    if summary["savings_rate"] is not None:
        if summary["savings"] >= 0:
            insights.append(f"You kept {summary['savings_rate']}% of your income over this period.")
        else:
            insights.append(
                f"You spent {format_money(-summary['savings'])} more than you earned over this period."
            )

    active_months = [m for m in monthly if m["income"] or m["expenses"]]
    if len(active_months) >= 2:
        best = max(active_months, key=lambda m: m["income"] - m["expenses"])
        best_savings = best["income"] - best["expenses"]
        if best_savings > 0:
            insights.append(
                f"Your best month for saving was {best['long_label']}, "
                f"when you saved {format_money(best_savings)}."
            )

    return insights


@bp.route("/")
@login_required
def home():
    user_id = g.user["id"]
    today = date.today()

    months = request.args.get("months", default=DEFAULT_PERIOD, type=int)
    if months not in PERIODS:
        months = DEFAULT_PERIOD

    monthly = stats.monthly_totals(user_id, today, months=months)
    period_start = stats.add_months(today, -(months - 1))
    categories = stats.spending_by_category(user_id, period_start, today + timedelta(days=1))
    category_trends = stats.monthly_spending_by_category(user_id, today, months=months)

    summary = summarise(monthly)
    has_data = summary["income"] > 0 or summary["expenses"] > 0

    from .currencies import currency, precision
    chart_data = {
        "currency": currency(),
        "scale": 10 ** precision(),
        "labels": [m["label"] for m in monthly],
        "income": [m["income"] for m in monthly],
        "expenses": [m["expenses"] for m in monthly],
        "savings": [m["income"] - m["expenses"] for m in monthly],
        "categories": categories,
        "categoryTrends": category_trends,
    }

    return render_template(
        "analytics.html",
        months=months,
        periods=PERIODS,
        monthly=monthly,
        summary=summary,
        categories=categories,
        insights=build_insights(summary, monthly, categories),
        has_data=has_data,
        chart_data=chart_data,
        period_label=f"{monthly[0]['long_label']} - {monthly[-1]['long_label']}",
    )
