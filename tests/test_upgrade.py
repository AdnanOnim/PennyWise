import pytest
from datetime import date, timedelta
from flask import g
from pennywise.money import parse_amount, format_money
from pennywise.currencies import CURRENCIES
from pennywise import create_app
from config import ProductionConfig

@pytest.mark.parametrize('code,typed,minor', [('JPY','123',123),('KWD','1.234',1234),('INR','12.50',1250),('USD','12.50',1250)])
def test_currency(app, code, typed, minor):
    with app.test_request_context():
        g.user = {'currency_code':code}
        assert code in CURRENCIES
        assert parse_amount(typed) == minor
        assert format_money(minor)
        with pytest.raises(ValueError):
            parse_amount('12,50')

def test_future_rejected(auth_client):
    from conftest import add_transaction
    assert add_transaction(auth_client, date=(date.today()+timedelta(days=1)).isoformat()).status_code == 400

def test_production_requires_secret(monkeypatch):
    monkeypatch.delenv('SECRET_KEY', raising=False)
    with pytest.raises(RuntimeError, match='SECRET_KEY'):
        create_app(ProductionConfig)

def test_currency_registration(client):
    from conftest import add_transaction
    assert client.post('/auth/register',data={'name':'Test','email':'j@example.com','password':'correct-horse','currency':'JPY'}).status_code == 302
    assert add_transaction(client,amount='123',date=date.today().isoformat()).status_code == 302
    assert add_transaction(client,amount='1.23',date=date.today().isoformat()).status_code == 400
    assert client.get('/dashboard').status_code == 200

def test_migration(tmp_path):
    import sqlite3
    from config import TestConfig
    from pennywise.db import get_db
    path = str(tmp_path/'old.sqlite')
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, email TEXT, password_hash TEXT, created_at TEXT)')
        db.execute("INSERT INTO users VALUES (1,'Old','old@example.com','hash','2020-01-01')")
    app = create_app(TestConfig, database_path=path)
    with app.app_context():
        assert get_db().execute('SELECT currency_code FROM users').fetchone()[0] == 'GBP'
