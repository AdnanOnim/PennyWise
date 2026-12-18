# Notes

Things I learned while building this, mostly Python and Flask stuff.

## How a request works

Browser asks for `/dashboard`, Flask finds the function registered for that
URL (`home()` in dashboard.py), `@login_required` checks there's a logged in
user, the function calls `render_template(...)`, Jinja fills in the HTML and
it gets sent back.

## Python

- **Modules and packages** - a `.py` file is a module. A folder with an
  `__init__.py` is a package. `from .db import get_db` with the dot means
  "from this package".
- **Default arguments** - `create_app(config_class=Config)` uses Config if
  nothing is passed in.
- **Classes and inheritance** - `TestConfig(Config)` gets everything from
  Config and overrides a couple of settings.
- **Decorators** - `@login_required` wraps a view function and runs a check
  before it. `functools.wraps` keeps the original function name, which Flask needs.
- **dict.get** - `request.form.get("email", "")` returns "" instead of
  raising an error when the key is missing.
- **try / except / else** - the `else` block only runs if nothing was raised.
  Used in register() for the duplicate email case.
- **with** - sets something up and cleans up afterwards (files, app context).
- **`if __name__ == "__main__"`** - only runs when the file is run directly.
- **Tuples** - like lists but can't be changed. Good for fixed choices like CATEGORIES.
- **Returning two values** - `data, errors = validate_form(form)`.
- **Raising errors** - money.py raises `ValueError("message")` and the form
  code catches it with `except ValueError as error` and shows `str(error)`.
- **Decimal** - floats aren't exact (`0.1 + 0.2` gives `0.30000000000000004`),
  so amounts are parsed with Decimal and stored as int pence.
- **divmod** - `divmod(1250, 100)` gives `(12, 50)`.
- **// and %** - integer division and remainder. Used in add_months.
- **Generator expressions** - `sum(t["amount_pence"] for t in rows if ...)`.
- **List and dict comprehensions** - `[x for x in rows]`, `{k: v for ...}`.
- **Tuples as dict keys** - `lookup[("2026-12", "income")]`.
- **range and timedelta** - `range(n)` is 0 to n-1, `timedelta(days=1)` can
  be added to a date.
- **String slicing** - `"2026-12-03"[:7]` is `"2026-12"`.
- **Conditional expression** - `a if condition else b`.
- **lambda / key=** - `sorted(items, key=lambda item: sum(item[1]))` sorts by
  whatever the lambda returns. Same idea for `max`.
- **setdefault** - gets a key, creating it with a default first if missing.
- **enumerate / next** - `enumerate` gives (index, item). `next(gen, None)`
  returns the first item or None.
- **\*\*kwargs** - collects keyword arguments into a dict (used in the test helpers).
- **Constants** - uppercase names like `WARNING_PERCENT` for values that don't change.

## Flask / web

- Blueprints group related routes (`auth`, `transactions`, `budget`...).
- `g` lives for one request. Used to store the db connection and current user.
- `session` is a signed cookie. Only the user id goes in it.
- `<int:transaction_id>` in a route converts that part of the URL to an int.
- `request.args.get("months", default=6, type=int)` reads a number from the
  query string with a fallback.
- Redirect after a successful POST so refreshing doesn't resubmit the form.
- Passing data to JS: `{{ data | tojson }}` inside a
  `<script type="application/json">` tag, then `JSON.parse` in the JS file.

## SQL

- Always use `?` placeholders, never f-strings, or you get SQL injection.
- `GROUP BY` with `SUM()` for totals per type / month / category.
- `substr(date, 1, 7)` turns "2026-12-03" into "2026-12".
- Upsert: `INSERT ... ON CONFLICT (user_id) DO UPDATE SET ...`.
- SQLite needs `PRAGMA foreign_keys = ON` per connection.

## Testing

- Fixtures in conftest.py are available to every test by naming them as a parameter.
- `tmp_path` gives each test its own empty database.
- `@pytest.mark.parametrize` runs one test with lots of inputs.
- Functions that take `today` as an argument are much easier to test than
  ones that call `date.today()` themselves.
- Watch out for HTML escaping in tests: `'` becomes `&#39;`, so a "not in page"
  check on text with an apostrophe can pass even when it shouldn't.

## Gotchas I hit

- Jinja runs `{% %}` tags even inside HTML comments. Use `{# #}` for comments.
- OneDrive can lock a file while syncing, which crashed the Flask reloader once.
  Restarting fixes it.
- Averages over a period need to start from the first month with data,
  otherwise new users get tiny averages.
