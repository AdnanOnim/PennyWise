# PennyWise

Personal finance tracker built with Flask. Log income and expenses, set a
monthly spending limit, and see where your money goes.

## Features

- Accounts (sign up / log in / log out), each user only sees their own data
- Add, edit and delete transactions with categories and dates, filter the history
- Dashboard with totals, balance, recent transactions and two charts
- Monthly budget with a progress bar, a warning at 80% and an alert when you go over
- Analytics over 3, 6 or 12 months: savings rate, spending by category, trends

## Stack

Python 3.13, Flask, SQLite, Jinja templates, plain CSS/JS, Chart.js

## Setup

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

Then go to http://127.0.0.1:5000. The SQLite database is created in
`instance/` on first run.

Tests:

```
pytest
```

## Project layout

```
run.py              starts the dev server
config.py           settings
pennywise/
  __init__.py       app factory, registers blueprints
  db.py             sqlite connection + schema setup
  schema.sql        tables
  auth.py           register / login / logout, login_required
  transactions.py   transaction CRUD and validation
  dashboard.py      dashboard page
  budget.py         budget logic and page
  analytics.py      analytics page
  stats.py          shared queries (totals, monthly figures, categories)
  money.py          parsing/formatting amounts (stored in pence)
  filters.py        jinja filters
  templates/
  static/
tests/
```

## Notes

- Amounts are stored as integer pence to avoid floating point rounding.
- All queries are scoped to the logged-in user. Requests for another user's
  transaction return 404.
- Forms are CSRF protected with Flask-WTF. Logout is POST only.
- Set a real `SECRET_KEY` environment variable before deploying.
- Charts load Chart.js from jsdelivr, so they need an internet connection.

## TODO

- [ ] Account settings (change name/email/password, delete account)
- [ ] Rate limit login attempts
- [ ] Bundle Chart.js locally
- [ ] Production server + deploy
- [ ] Password reset by email

## International and deployment update

New accounts select a fixed currency from Babel's current tender currency list. Amounts use integer minor units, with legacy database column names retained for compatibility. Existing accounts migrate to GBP. Use a dot for decimal input. See DEPLOYMENT.md for production configuration, persistent storage and remaining launch checks. Install requirements-dev.txt for tests.
