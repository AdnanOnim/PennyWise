from datetime import date

import pytest

from pennywise import stats
from pennywise.db import get_db

TODAY = date(2026, 12, 15)


def insert(user_id, type_, pence, day):
    db = get_db()
    db.execute(
        "INSERT INTO transactions (user_id, type, amount_pence, description, category, date)"
        " VALUES (?, ?, ?, 'test', 'Other', ?)",
        (user_id, type_, pence, day),
    )
    db.commit()


@pytest.fixture
def ctx(app):
    # two users, ids 1 and 2
    with app.app_context():
        db = get_db()
        for email in ("a@example.com", "b@example.com"):
            db.execute(
                "INSERT INTO users (name, email, password_hash) VALUES ('x', ?, 'x')", (email,)
            )
        db.commit()
        yield


@pytest.mark.parametrize(
    "start, months, expected",
    [
        (date(2026, 12, 15), 1, date(2027, 1, 1)),   # across a new year
        (date(2026, 12, 15), 0, date(2026, 12, 1)),
        (date(2026, 1, 31), -2, date(2025, 11, 1)),  # backwards across a year
        (date(2026, 3, 31), -1, date(2026, 2, 1)),   # 31 March back to February
    ],
)
def test_add_months(start, months, expected):
    assert stats.add_months(start, months) == expected


def test_totals_all_time_and_for_a_month(ctx):
    insert(1, "income", 200000, "2026-11-28")
    insert(1, "income", 150000, "2026-12-01")
    insert(1, "expense", 4510, "2026-12-03")
    insert(1, "expense", 1000, "2026-11-30")

    assert stats.totals(1) == {"income": 350000, "expenses": 5510, "balance": 344490}

    december = stats.totals(1, start=date(2026, 12, 1), end=date(2027, 1, 1))
    assert december == {"income": 150000, "expenses": 4510, "balance": 145490}


def test_totals_with_no_transactions_are_zero(ctx):
    assert stats.totals(1) == {"income": 0, "expenses": 0, "balance": 0}


def test_totals_ignore_other_users(ctx):
    insert(1, "income", 1000, "2026-12-01")
    insert(2, "income", 999999, "2026-12-01")
    assert stats.totals(1)["income"] == 1000


def test_monthly_totals_fill_empty_months_with_zero(ctx):
    insert(1, "income", 200000, "2026-12-01")
    insert(1, "expense", 5000, "2026-10-10")
    insert(1, "expense", 2500, "2026-10-20")
    insert(1, "expense", 7777, "2026-06-30")  # 7 months ago: outside the window
    insert(2, "expense", 9999, "2026-10-10")  # someone else's

    months = stats.monthly_totals(1, TODAY, months=6)

    assert [m["label"] for m in months] == ["Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    assert months[3] == {
        "month": "2026-10", "label": "Oct", "long_label": "October 2026",
        "income": 0, "expenses": 7500,
    }
    assert months[5]["income"] == 200000
    assert months[0]["expenses"] == 0


def test_daily_spending_is_a_running_total_up_to_today(ctx):
    insert(1, "expense", 1000, "2026-12-01")
    insert(1, "expense", 500, "2026-12-03")
    insert(1, "expense", 250, "2026-12-03")
    insert(1, "income", 99999, "2026-12-02")   # income isn't spending
    insert(1, "expense", 8888, "2026-11-30")   # last month
    insert(1, "expense", 4444, "2026-12-20")   # in the future

    points = stats.daily_spending_this_month(1, TODAY)

    assert len(points) == 15  # 1st to 15th December
    assert points[0] == {"day": 1, "total": 1000}
    assert points[1] == {"day": 2, "total": 1000}
    assert points[2] == {"day": 3, "total": 1750}
    assert points[-1] == {"day": 15, "total": 1750}


def test_spending_by_category_biggest_first(ctx):
    insert(1, "expense", 500, "2026-12-01")    # Other
    insert(1, "expense", 900, "2026-12-02")    # Other
    insert(1, "income", 99999, "2026-12-02")   # income doesn't count
    insert(1, "expense", 7777, "2026-11-30")   # last month
    insert(2, "expense", 5555, "2026-12-02")   # someone else's
    result = stats.spending_by_category(1, date(2026, 12, 1), date(2027, 1, 1))
    assert result == [{"category": "Other", "total": 1400}]


def test_monthly_spending_by_category_lines_up_with_months(ctx):
    db = get_db()
    rows = [
        ("Food", 1000, "2026-10-05"), ("Food", 500, "2026-12-01"),
        ("Bills", 4000, "2026-11-01"), ("Food", 9999, "2026-05-01"),  # last one: too old
    ]
    for category, pence, day in rows:
        db.execute(
            "INSERT INTO transactions (user_id, type, amount_pence, description, category, date)"
            " VALUES (1, 'expense', ?, 'x', ?, ?)",
            (pence, category, day),
        )
    insert(2, "expense", 7777, "2026-12-01")  # someone else's
    db.commit()

    result = stats.monthly_spending_by_category(1, TODAY, months=3)  # Oct, Nov, Dec

    assert list(result) == ["Bills", "Food"]  # biggest total first (4000 vs 1500)
    assert result["Food"] == [1000, 0, 500]
    assert result["Bills"] == [0, 4000, 0]


def test_recent_transactions_newest_first_and_limited(ctx):
    for day in range(1, 9):
        insert(1, "expense", 100 * day, f"2026-12-0{day}")
    recent = stats.recent_transactions(1, limit=5)
    assert [r["date"] for r in recent] == [
        "2026-12-08", "2026-12-07", "2026-12-06", "2026-12-05", "2026-12-04",
    ]
