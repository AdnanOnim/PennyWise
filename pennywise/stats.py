
"""Currency-aware financial queries."""

from datetime import date, timedelta

from .db import get_db
from .currencies import currency, validate_currency


def resolve_currency(user_id, currency_code=None):
    if currency_code is not None:
        return validate_currency(currency_code)

    row = get_db().execute(
        "SELECT currency_code FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()

    return validate_currency(
        row["currency_code"] if row else currency()
    )


def first_of_month(day):
    return day.replace(day=1)


def add_months(day, months):
    month_index = day.year * 12 + day.month - 1 + months

    return date(
        month_index // 12,
        month_index % 12 + 1,
        1,
    )


def totals(user_id, start=None, end=None, currency_code=None):
    code = resolve_currency(user_id, currency_code)

    sql = """
        SELECT type, SUM(amount_pence) AS total
        FROM transactions
        WHERE user_id = ? AND currency_code = ?
    """

    params = [user_id, code]

    if start is not None:
        sql += " AND date >= ?"
        params.append(start.isoformat())

    if end is not None:
        sql += " AND date < ?"
        params.append(end.isoformat())

    sql += " GROUP BY type"

    sums = {"income": 0, "expense": 0}

    for row in get_db().execute(sql, params):
        sums[row["type"]] = row["total"]

    return {
        "income": sums["income"],
        "expenses": sums["expense"],
        "balance": sums["income"] - sums["expense"],
    }


def monthly_totals(
    user_id, today, months=6, currency_code=None
):
    code = resolve_currency(user_id, currency_code)
    start = add_months(today, -(months - 1))
    end = today + timedelta(days=1)

    rows = get_db().execute("""
        SELECT substr(date, 1, 7) AS month,
               type, SUM(amount_pence) AS total
        FROM transactions
        WHERE user_id = ?
          AND currency_code = ?
          AND date >= ?
          AND date < ?
        GROUP BY month, type
    """, (
        user_id, code,
        start.isoformat(), end.isoformat()
    )).fetchall()

    lookup = {
        (row["month"], row["type"]): row["total"]
        for row in rows
    }

    result = []

    for i in range(months):
        month_start = add_months(start, i)
        key = month_start.strftime("%Y-%m")

        result.append({
            "month": key,
            "label": month_start.strftime("%b"),
            "long_label": month_start.strftime("%B %Y"),
            "income": lookup.get((key, "income"), 0),
            "expenses": lookup.get((key, "expense"), 0),
        })

    return result


def monthly_spending_by_category(
    user_id, today, months=6, currency_code=None
):
    code = resolve_currency(user_id, currency_code)
    start = add_months(today, -(months - 1))
    end = today + timedelta(days=1)

    month_keys = [
        add_months(start, i).strftime("%Y-%m")
        for i in range(months)
    ]

    rows = get_db().execute("""
        SELECT substr(date, 1, 7) AS month,
               category, SUM(amount_pence) AS total
        FROM transactions
        WHERE user_id = ?
          AND currency_code = ?
          AND type = 'expense'
          AND date >= ?
          AND date < ?
        GROUP BY month, category
    """, (
        user_id, code,
        start.isoformat(), end.isoformat()
    )).fetchall()

    by_category = {}

    for row in rows:
        series = by_category.setdefault(
            row["category"], [0] * months
        )
        series[month_keys.index(row["month"])] = row["total"]

    ordered = sorted(
        by_category.items(),
        key=lambda item: sum(item[1]),
        reverse=True,
    )

    return dict(ordered)


def daily_spending_this_month(
    user_id, today, currency_code=None
):
    code = resolve_currency(user_id, currency_code)
    start = first_of_month(today)

    rows = get_db().execute("""
        SELECT date, SUM(amount_pence) AS total
        FROM transactions
        WHERE user_id = ?
          AND currency_code = ?
          AND type = 'expense'
          AND date >= ?
          AND date <= ?
        GROUP BY date
    """, (
        user_id, code,
        start.isoformat(), today.isoformat()
    )).fetchall()

    spent_on = {
        row["date"]: row["total"]
        for row in rows
    }

    running_total = 0
    points = []

    for offset in range(today.day):
        day = start + timedelta(days=offset)
        running_total += spent_on.get(day.isoformat(), 0)

        points.append({
            "day": day.day,
            "total": running_total,
        })

    return points


def spending_by_category(
    user_id, start, end, currency_code=None
):
    code = resolve_currency(user_id, currency_code)

    rows = get_db().execute("""
        SELECT category, SUM(amount_pence) AS total
        FROM transactions
        WHERE user_id = ?
          AND currency_code = ?
          AND type = 'expense'
          AND date >= ?
          AND date < ?
        GROUP BY category
        ORDER BY total DESC
    """, (
        user_id, code,
        start.isoformat(), end.isoformat()
    )).fetchall()

    return [
        {
            "category": row["category"],
            "total": row["total"],
        }
        for row in rows
    ]


def recent_transactions(
    user_id, limit=5, today=None, currency_code=None
):
    code = resolve_currency(user_id, currency_code)
    today = today or date.today()

    return get_db().execute("""
        SELECT *
        FROM transactions
        WHERE user_id = ?
          AND currency_code = ?
          AND date <= ?
        ORDER BY date DESC, id DESC
        LIMIT ?
    """, (
        user_id, code, today.isoformat(), limit
    )).fetchall()


def balances_by_currency(user_id, today=None):
    today = today or date.today()

    rows = get_db().execute("""
        SELECT currency_code,
            SUM(CASE WHEN type = 'income'
                THEN amount_pence ELSE 0 END) AS income,
            SUM(CASE WHEN type = 'expense'
                THEN amount_pence ELSE 0 END) AS expenses
        FROM transactions
        WHERE user_id = ? AND date <= ?
        GROUP BY currency_code
        ORDER BY currency_code
    """, (user_id, today.isoformat())).fetchall()

    return [
        {
            "currency_code": row["currency_code"],
            "income": row["income"],
            "expenses": row["expenses"],
            "balance": row["income"] - row["expenses"],
        }
        for row in rows
    ]
