import pytest

from config import TestConfig
from pennywise import create_app


@pytest.fixture
def app(tmp_path):
    # fresh database for every test
    return create_app(TestConfig, database_path=str(tmp_path / "test.sqlite"))


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth_client(client):
    register(client)
    return client


def add_transaction(client, **overrides):
    form = {
        "type": "expense",
        "amount": "12.50",
        "description": "Groceries",
        "category": "Food",
        "date": "2026-12-01",
    }
    form.update(overrides)
    return client.post("/transactions/new", data=form)


def register(client, name="Sam Lee", email="sam@example.com", password="correct-horse"):
    return client.post(
        "/auth/register", data={"name": name, "email": email, "password": password}
    )


def login(client, email="sam@example.com", password="correct-horse"):
    return client.post("/auth/login", data={"email": email, "password": password})
