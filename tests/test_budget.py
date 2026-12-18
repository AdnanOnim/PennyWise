from datetime import date

import pytest
from conftest import add_transaction, register

from pennywise.budget import budget_status

TODAY = date.today().isoformat()
DEC_3 = date(2026, 12, 3)


def set_limit(client, amount):
    return client.post("/budget/", data={"limit": amount})


@pytest.mark.parametrize(
    "spent, state",
    [
        (0, "ok"),
        (79_99, "ok"),        # 79.99% of £100: still fine
        (80_00, "warning"),   # exactly 80%: warn
        (100_00, "warning"),  # exactly at the limit: warn, not over yet
        (100_01, "over"),     # one penny over
    ],
)
def test_budget_states(spent, state):
    assert budget_status(100_00, spent, DEC_3)["state"] == state


def test_budget_numbers():
    status = budget_status(limit_pence=500_00, spent_pence=210_00, today=DEC_3)
    assert status["remaining"] == 290_00
    assert status["percent"] == 42
    assert status["days_left"] == 29             # 3rd to 31st December
    assert status["daily_allowance"] == 1000     # 290 / 29 days


def test_days_left_on_last_day_of_month_is_one():
    assert budget_status(100_00, 0, date(2026, 12, 31))["days_left"] == 1


def test_daily_allowance_is_zero_when_over():
    status = budget_status(100_00, 150_00, DEC_3)
    assert status["remaining"] == -50_00
    assert status["daily_allowance"] == 0


def test_budget_page_requires_login(client):
    assert client.get("/budget/").status_code == 302


def test_set_change_and_remove_limit(auth_client):
    page = auth_client.get("/budget/").data.decode()
    assert "Set a monthly spending limit" in page

    set_limit(auth_client, "800")
    page = auth_client.get("/budget/").data.decode()
    assert "£800.00 left" in page
    assert "On track" in page

    set_limit(auth_client, "£1,000")  # changing it updates the same row
    assert "£1,000.00 left" in auth_client.get("/budget/").data.decode()

    auth_client.post("/budget/remove")
    assert "Set a monthly spending limit" in auth_client.get("/budget/").data.decode()


@pytest.mark.parametrize("bad, message", [("", "Enter an amount"), ("-5", "more than zero"), ("lots", "Enter a number")])
def test_invalid_limit_is_rejected(auth_client, bad, message):
    response = set_limit(auth_client, bad)
    assert response.status_code == 400
    assert message in response.data.decode()


def test_only_this_months_expenses_count(auth_client):
    set_limit(auth_client, "100")
    add_transaction(auth_client, amount="30", date=TODAY)
    add_transaction(auth_client, amount="500", date="2020-01-15")  # long ago
    add_transaction(auth_client, type="income", category="Salary", amount="900", date=TODAY)

    page = auth_client.get("/budget/").data.decode()
    assert "£70.00 left" in page
    assert "30% used" in page


def test_spending_by_category_on_budget_page(auth_client):
    add_transaction(auth_client, amount="40", category="Food", date=TODAY)
    add_transaction(auth_client, amount="15", category="Transport", date=TODAY)
    page = auth_client.get("/budget/").data.decode()
    assert page.index("Food") < page.index("Transport")  # biggest first
    assert "£15.00" in page


def test_warning_flash_after_adding_expense(auth_client):
    set_limit(auth_client, "100")
    add_transaction(auth_client, amount="85", date=TODAY)
    page = auth_client.get("/transactions/").data.decode()
    assert "used 85% of your monthly budget" in page


def test_over_budget_flash_after_adding_expense(auth_client):
    set_limit(auth_client, "100")
    add_transaction(auth_client, amount="120.50", date=TODAY)
    page = auth_client.get("/transactions/").data.decode()
    assert "over your monthly budget by £20.50" in page


def test_no_budget_flash_for_income_or_other_months(auth_client):
    set_limit(auth_client, "10")
    add_transaction(auth_client, type="income", category="Salary", amount="500", date=TODAY)
    add_transaction(auth_client, amount="50", date="2020-01-15")
    page = auth_client.get("/transactions/").data.decode()
    assert "monthly budget" not in page


def test_dashboard_shows_warning_then_over_alert(auth_client):
    set_limit(auth_client, "100")
    add_transaction(auth_client, amount="90", date=TODAY)
    page = auth_client.get("/dashboard").data.decode()
    assert "close to your limit" in page
    assert "£10.00" in page  # remaining

    add_transaction(auth_client, amount="25", date=TODAY)
    page = auth_client.get("/dashboard").data.decode()
    assert "over budget this month" in page
    assert "-£15.00" in page  # remaining is negative


def test_dashboard_chart_data_includes_limit(auth_client):
    add_transaction(auth_client, amount="5", date=TODAY)
    assert '"limit": null' in auth_client.get("/dashboard").data.decode()
    set_limit(auth_client, "250")
    assert '"limit": 25000' in auth_client.get("/dashboard").data.decode()


def test_budgets_are_private(client):
    register(client, name="Alice", email="alice@example.com")
    set_limit(client, "1234")
    client.post("/auth/logout")

    register(client, name="Bob", email="bob@example.com")
    page = client.get("/budget/").data.decode()
    assert "£1,234.00" not in page
    assert "Set a monthly spending limit" in page

    client.post("/budget/remove")  # Bob has no budget, shouldn't touch Alice's
    client.post("/auth/logout")
    client.post("/auth/login", data={"email": "alice@example.com", "password": "correct-horse"})
    assert "£1,234.00" in client.get("/budget/").data.decode()
