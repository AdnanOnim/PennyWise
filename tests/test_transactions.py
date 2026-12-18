import pytest
from conftest import add_transaction, register

from pennywise.db import get_db


def all_transactions(app):
    with app.app_context():
        return get_db().execute("SELECT * FROM transactions ORDER BY id").fetchall()


@pytest.mark.parametrize("url", ["/transactions/", "/transactions/new", "/transactions/1/edit"])
def test_pages_require_login(client, url):
    assert client.get(url).status_code == 302


def test_add_expense_saves_pence_and_shows_in_list(app, auth_client):
    response = add_transaction(auth_client, amount="£1,234.50")
    assert response.status_code == 302

    rows = all_transactions(app)
    assert len(rows) == 1
    assert rows[0]["amount_pence"] == 123450

    page = auth_client.get("/transactions/").data.decode()
    assert "Groceries" in page
    assert "£1,234.50" in page


def test_add_income(app, auth_client):
    add_transaction(auth_client, type="income", category="Salary", description="Pay", amount="2000")
    row = all_transactions(app)[0]
    assert (row["type"], row["category"], row["amount_pence"]) == ("income", "Salary", 200000)


@pytest.mark.parametrize(
    "field, bad_value, message",
    [
        ("amount", "abc", "Enter a number"),
        ("amount", "0", "more than zero"),
        ("description", "   ", "Add a short description"),
        ("description", "x" * 101, "under 100 characters"),
        ("category", "Holidays", "Choose a category"),
        ("type", "gift", "Choose income or expense"),
        ("date", "2026-02-31", "valid date"),
    ],
)
def test_invalid_input_is_rejected_and_not_saved(app, auth_client, field, bad_value, message):
    response = add_transaction(auth_client, **{field: bad_value})
    assert response.status_code == 400
    assert message in response.data.decode()
    assert all_transactions(app) == []


def test_edit_updates_the_transaction(app, auth_client):
    add_transaction(auth_client)
    edit_page = auth_client.get("/transactions/1/edit").data.decode()
    assert 'value="12.50"' in edit_page

    auth_client.post(
        "/transactions/1/edit",
        data={"type": "expense", "amount": "15", "description": "Big shop",
              "category": "Shopping", "date": "2026-12-02"},
    )
    row = all_transactions(app)[0]
    assert (row["description"], row["amount_pence"], row["category"]) == ("Big shop", 1500, "Shopping")


def test_delete_removes_the_transaction(app, auth_client):
    add_transaction(auth_client)
    auth_client.post("/transactions/1/delete")
    assert all_transactions(app) == []


def test_delete_rejects_get_requests(auth_client):
    add_transaction(auth_client)
    assert auth_client.get("/transactions/1/delete").status_code == 405


def test_list_is_newest_first_and_filters_work(auth_client):
    add_transaction(auth_client, description="Old lunch", date="2026-11-01")
    add_transaction(auth_client, description="New lunch", date="2026-12-01")
    add_transaction(auth_client, description="Salary Dec", type="income", category="Salary")

    page = auth_client.get("/transactions/").data.decode()
    assert page.index("New lunch") < page.index("Old lunch")

    income_only = auth_client.get("/transactions/?type=income").data.decode()
    assert "Salary Dec" in income_only and "lunch" not in income_only

    food_only = auth_client.get("/transactions/?category=Food").data.decode()
    assert "Old lunch" in food_only and "Salary Dec" not in food_only


def test_users_cannot_see_or_change_each_others_transactions(app, client):
    register(client, name="Alice", email="alice@example.com")
    add_transaction(client, description="Alice secret rent")
    client.post("/auth/logout")

    register(client, name="Bob", email="bob@example.com")
    assert "Alice secret rent" not in client.get("/transactions/").data.decode()
    assert client.get("/transactions/1/edit").status_code == 404
    assert client.post(
        "/transactions/1/edit",
        data={"type": "expense", "amount": "1", "description": "hacked",
              "category": "Food", "date": "2026-12-01"},
    ).status_code == 404
    assert client.post("/transactions/1/delete").status_code == 404

    rows = all_transactions(app)
    assert len(rows) == 1
    assert rows[0]["description"] == "Alice secret rent"
