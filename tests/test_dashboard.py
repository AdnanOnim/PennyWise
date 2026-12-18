import json
import re
from datetime import date

from conftest import add_transaction, register

TODAY = date.today().isoformat()


def test_new_account_sees_empty_state_without_charts(auth_client):
    page = auth_client.get("/dashboard").data.decode()
    assert "No transactions yet" in page
    assert "chart.js" not in page


def test_dashboard_shows_totals_and_recent_transactions(auth_client):
    add_transaction(auth_client, type="income", category="Salary",
                    description="Salary", amount="1000", date=TODAY)
    add_transaction(auth_client, description="Coffee beans", amount="250.50", date=TODAY)

    page = auth_client.get("/dashboard").data.decode()
    assert "£1,000.00" in page   # total income
    assert "£250.50" in page     # total expenses
    assert "£749.50" in page     # balance = 1000 - 250.50
    assert "Coffee beans" in page
    assert "income-expenses-chart" in page


def test_chart_data_is_valid_json(auth_client):
    add_transaction(auth_client, amount="10", date=TODAY)
    page = auth_client.get("/dashboard").data.decode()

    match = re.search(r'<script id="dashboard-data" type="application/json">(.*?)</script>', page)
    data = json.loads(match.group(1))

    assert len(data["monthly"]) == 6
    assert data["monthly"][-1]["expenses"] == 1000
    assert data["daily"][-1]["total"] == 1000


def test_dashboard_only_counts_your_own_money(client):
    register(client, name="Alice", email="alice@example.com")
    add_transaction(client, type="income", category="Salary", amount="5000", date=TODAY)
    client.post("/auth/logout")

    register(client, name="Bob", email="bob@example.com")
    add_transaction(client, amount="20", description="Bob lunch", date=TODAY)

    page = client.get("/dashboard").data.decode()
    assert "£5,000.00" not in page
    assert "-£20.00" in page  # Bob's balance
