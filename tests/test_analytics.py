from datetime import date

import pytest
from conftest import add_transaction, register

from pennywise.analytics import build_insights, summarise

TODAY = date.today().isoformat()


def month(label, income, expenses):
    return {"label": label[:3], "long_label": label, "income": income, "expenses": expenses}


def test_summarise_totals_averages_and_rate():
    result = summarise([
        month("October 2026", 200_000, 150_000),
        month("November 2026", 200_000, 120_000),
        month("December 2026", 200_000, 180_000),
    ])
    assert result["income"] == 600_000
    assert result["expenses"] == 450_000
    assert result["savings"] == 150_000
    assert result["savings_rate"] == 25        # kept £1,500 of £6,000
    assert result["avg_income"] == 200_000
    assert result["avg_expenses"] == 150_000
    assert result["avg_savings"] == 50_000


def test_averages_start_from_first_active_month():
    # joined in November: earlier empty months are ignored, later ones count
    result = summarise([
        month("September 2026", 0, 0),
        month("October 2026", 0, 0),
        month("November 2026", 300_000, 0),
        month("December 2026", 0, 0),
        month("January 2027", 0, 60_000),
    ])
    assert result["months_counted"] == 3
    assert result["avg_income"] == 100_000
    assert result["avg_expenses"] == 20_000


def test_summarise_with_no_income_has_no_savings_rate():
    result = summarise([month("December 2026", 0, 5_000)])
    assert result["savings_rate"] is None
    assert result["savings"] == -5_000


def test_insights_mention_top_category_rate_and_best_month():
    monthly = [month("November 2026", 100_000, 90_000), month("December 2026", 100_000, 40_000)]
    categories = [{"category": "Food", "total": 75_000}, {"category": "Bills", "total": 55_000}]
    insights = build_insights(summarise(monthly), monthly, categories)

    assert insights[0] == "Food is your biggest spending category: £750.00, 58% of everything you spent."
    assert insights[1] == "You kept 35% of your income over this period."
    assert insights[2] == "Your best month for saving was December 2026, when you saved £600.00."


def test_insights_when_spending_more_than_earning():
    monthly = [month("December 2026", 10_000, 25_000)]
    insights = build_insights(summarise(monthly), monthly, [{"category": "Other", "total": 25_000}])
    assert "You spent £150.00 more than you earned over this period." in insights


def test_no_insights_without_data():
    monthly = [month("December 2026", 0, 0)]
    assert build_insights(summarise(monthly), monthly, []) == []


def test_analytics_requires_login(client):
    assert client.get("/analytics/").status_code == 302


def test_empty_analytics_page(auth_client):
    page = auth_client.get("/analytics/").data.decode()
    assert "Nothing to analyse yet" in page
    assert "chart.js" not in page


def test_analytics_page_shows_numbers_and_insights(auth_client):
    add_transaction(auth_client, type="income", category="Salary", amount="2000", date=TODAY)
    add_transaction(auth_client, amount="300", category="Food", date=TODAY)
    add_transaction(auth_client, amount="100", category="Transport", date=TODAY)

    page = auth_client.get("/analytics/?months=3").data.decode()
    assert "£1,600.00" in page                    # savings
    assert "80%" in page                          # savings rate
    assert "Food is your biggest spending category" in page
    assert "cashflow-chart" in page and "trend-chart" in page and "category-chart" in page


@pytest.mark.parametrize("value, expected_rows", [("3", 3), ("12", 12), ("7", 6), ("abc", 6)])
def test_period_picker_and_bad_values_fall_back_to_6(auth_client, value, expected_rows):
    add_transaction(auth_client, amount="10", date=TODAY)
    page = auth_client.get(f"/analytics/?months={value}").data.decode()
    table = page.split('<table class="summary-table">')[1].split("</table>")[0]
    assert table.count("<tr>") == expected_rows + 1


def test_analytics_only_uses_your_own_data(client):
    register(client, name="Alice", email="alice@example.com")
    add_transaction(client, type="income", category="Salary", amount="9876", date=TODAY)
    client.post("/auth/logout")

    register(client, name="Bob", email="bob@example.com")
    add_transaction(client, amount="12", date=TODAY)
    page = client.get("/analytics/").data.decode()
    assert "9,876" not in page
    assert "No income recorded" in page
