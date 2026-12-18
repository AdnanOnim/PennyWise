from conftest import login, register

from pennywise.db import get_db


def test_dashboard_requires_login(client):
    response = client.get("/dashboard")
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_register_logs_you_in(client):
    response = register(client)
    assert response.headers["Location"].endswith("/dashboard")

    page = client.get("/dashboard")
    assert page.status_code == 200
    assert b"Hi Sam" in page.data


def test_password_is_stored_hashed_not_plain(app, client):
    register(client)
    with app.app_context():
        user = get_db().execute("SELECT password_hash FROM users").fetchone()
    assert user["password_hash"] != "correct-horse"
    assert user["password_hash"].startswith(("scrypt:", "pbkdf2:"))


def test_email_is_case_insensitive_and_unique(client):
    register(client, email="Sam@Example.com")
    client.post("/auth/logout")

    response = register(client, email="sam@example.COM")
    assert b"already exists" in response.data

    assert login(client, email="SAM@example.com").headers["Location"].endswith("/dashboard")


def test_register_validates_input(client):
    assert b"valid email" in register(client, email="not-an-email").data
    assert b"at least 8" in register(client, password="short").data
    assert b"enter your name" in register(client, name="   ").data


def test_wrong_password_is_rejected(client):
    register(client)
    client.post("/auth/logout")

    response = login(client, password="wrong-password")
    assert b"Incorrect email or password" in response.data
    assert client.get("/dashboard").status_code == 302  # still logged out


def test_unknown_email_gets_same_message(client):
    response = login(client, email="nobody@example.com")
    assert b"Incorrect email or password" in response.data


def test_logout_ends_the_session(client):
    register(client)
    assert client.get("/dashboard").status_code == 200

    client.post("/auth/logout")
    assert client.get("/dashboard").status_code == 302


def test_logout_rejects_get_requests(client):
    assert client.get("/auth/logout").status_code == 405
