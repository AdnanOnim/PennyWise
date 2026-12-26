from datetime import date

from flask import (
    Blueprint, abort, flash, g, redirect,
    render_template, request, url_for,
)

from .auth import login_required
from .budget import flash_budget_alert
from .db import get_db
from .money import parse_amount, pence_to_input
from .currencies import currency, choices, validate_currency

bp = Blueprint(
    "transactions", __name__,
    url_prefix="/transactions"
)

TYPES = ("income", "expense")

INCOME_CATEGORIES = (
    "Salary",
)

EXPENSE_CATEGORIES = (
    "Food",
    "Transport",
    "Shopping",
    "Bills",
    "Entertainment",
    "Other",
)

CATEGORIES = INCOME_CATEGORIES + EXPENSE_CATEGORIES

CATEGORIES_BY_TYPE = {
    "income": INCOME_CATEGORIES,
    "expense": EXPENSE_CATEGORIES,
}

MAX_DESCRIPTION_LENGTH = 100

def get_own_transaction(transaction_id):
    transaction = get_db().execute("""
        SELECT * FROM transactions
        WHERE id = ? AND user_id = ?
    """, (transaction_id, g.user["id"])).fetchone()

    if transaction is None:
        abort(404)

    return transaction

def validate_form(form, existing_currency=None):
    errors = {}

    transaction_type = form.get("type", "")

    if transaction_type not in TYPES:
        errors["type"] = "Choose income or expense."

    code = existing_currency or currency()

    try:
        code = validate_currency(
            form.get("currency_code", code)
        )
    except ValueError as error:
        errors["currency_code"] = str(error)

    # Existing transactions retain their original currency.
    if existing_currency and code != existing_currency:
        errors["currency_code"] = (
            "An existing transaction's currency cannot be changed."
        )

    amount_pence = None

    if "currency_code" not in errors:
        try:
            amount_pence = parse_amount(
                form.get("amount", ""), code
            )
        except ValueError as error:
            errors["amount"] = str(error)

    description = form.get("description", "").strip()

    if not description:
        errors["description"] = (
            'Add a short description, like "Groceries".'
        )
    elif len(description) > MAX_DESCRIPTION_LENGTH:
        errors["description"] = (
            f"Keep it under {MAX_DESCRIPTION_LENGTH} characters."
        )

    # Validate categories against the transaction type.
    category = form.get("category", "")

    allowed_categories = CATEGORIES_BY_TYPE.get(
        transaction_type, ()
    )

    if category not in CATEGORIES:
        errors["category"] = "Choose a category."

    elif category not in allowed_categories:
        errors["category"] = (
            "Choose a valid category for this transaction type."
        )

    date_text = form.get("date", "")

    try:
        day = date.fromisoformat(date_text)

        if day > date.today():
            errors["date"] = (
                "Enter a completed transaction, not a future date."
            )

        date_text = day.isoformat()

    except ValueError:
        errors["date"] = "Choose a valid date."

    data = {
        "type": transaction_type,
        "amount_pence": amount_pence,
        "currency_code": code,
        "description": description,
        "category": category,
        "date": date_text,
    }

    return data, errors

def check_budget_after_saving(data):
    today = date.today()

    if (
        data["type"] == "expense"
        and data["date"][:7] == today.isoformat()[:7]
    ):
        flash_budget_alert(
            g.user["id"],
            today,
            data["currency_code"],
        )

def render_form(form, errors, transaction=None, status=200):
    return (
        render_template(
            "transactions/form.html",
            form=form,
            errors=errors,
            transaction=transaction,
            types=TYPES,
            categories=CATEGORIES,
            categories_by_type=CATEGORIES_BY_TYPE,
            currencies=choices(),
        ),
        status,
    )

@bp.route("/")
@login_required
def list_transactions():
    type_filter = request.args.get("type", "")
    category_filter = request.args.get("category", "")
    currency_filter = request.args.get("currency", "")

    sql = "SELECT * FROM transactions WHERE user_id = ?"
    params = [g.user["id"]]

    if type_filter in TYPES:
        sql += " AND type = ?"
        params.append(type_filter)
    else:
        type_filter = ""

    if category_filter in CATEGORIES:
        sql += " AND category = ?"
        params.append(category_filter)
    else:
        category_filter = ""

    if currency_filter:
        try:
            currency_filter = validate_currency(currency_filter)
        except ValueError:
            currency_filter = ""

    if currency_filter:
        sql += " AND currency_code = ?"
        params.append(currency_filter)

    db = get_db()

    totals = db.execute(
        """
        SELECT currency_code, type,
               SUM(amount_pence) AS total,
               COUNT(*) AS count
        FROM (
        """ + sql + """
        )
        GROUP BY currency_code, type
        """,
        params,
    ).fetchall()

    summaries = {}

    for row in totals:
        summary = summaries.setdefault(
            row["currency_code"],
            {"income": 0, "expense": 0},
        )
        summary[row["type"]] = row["total"]

    if not summaries:
        summaries[currency_filter or currency()] = {
            "income": 0,
            "expense": 0,
        }

    count = sum(row["count"] for row in totals)

    pages = max(1, (count + 49) // 50)

    page = min(
        pages,
        max(1, request.args.get("page", 1, type=int)),
    )

    sql += " ORDER BY date DESC, id DESC LIMIT ? OFFSET ?"

    transactions = db.execute(
        sql, params + [50, (page - 1) * 50]
    ).fetchall()

    return render_template(
        "transactions/list.html",
        transactions=transactions,
        summaries=summaries,
        page=page,
        pages=pages,
        count=count,
        type_filter=type_filter,
        category_filter=category_filter,
        currency_filter=currency_filter,
        types=TYPES,
        categories=CATEGORIES,
        currencies=choices(),
    )

@bp.route("/new", methods=("GET", "POST"))
@login_required
def create():
    if request.method == "POST":
        data, errors = validate_form(request.form)

        if errors:
            return render_form(
                request.form, errors, status=400
            )

        db = get_db()

        db.execute("""
            INSERT INTO transactions (
                user_id, type, amount_pence,
                currency_code, description,
                category, date
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            g.user["id"],
            data["type"],
            data["amount_pence"],
            data["currency_code"],
            data["description"],
            data["category"],
            data["date"],
        ))

        db.commit()

        flash(f"{data['type'].capitalize()} added.", "success")

        check_budget_after_saving(data)

        return redirect(
            url_for("transactions.list_transactions")
        )

    transaction_type = request.args.get("type", "expense")

    if transaction_type not in TYPES:
        transaction_type = "expense"

    defaults = {
        "type": transaction_type,
        "currency_code": currency(),
        "category": CATEGORIES_BY_TYPE[transaction_type][0],
        "date": date.today().isoformat(),
    }

    return render_form(defaults, errors={})

@bp.route("/<int:transaction_id>/edit", methods=("GET", "POST"))
@login_required
def edit(transaction_id):
    transaction = get_own_transaction(transaction_id)
    code = transaction["currency_code"]

    if request.method == "POST":
        data, errors = validate_form(
            request.form,
            existing_currency=code,
        )

        if errors:
            return render_form(
                request.form, errors,
                transaction, status=400
            )

        db = get_db()

        db.execute("""
            UPDATE transactions
            SET type = ?, amount_pence = ?,
                description = ?, category = ?, date = ?
            WHERE id = ? AND user_id = ?
        """, (
            data["type"],
            data["amount_pence"],
            data["description"],
            data["category"],
            data["date"],
            transaction_id,
            g.user["id"],
        ))

        db.commit()

        flash("Transaction updated.", "success")

        check_budget_after_saving(data)

        return redirect(
            url_for("transactions.list_transactions")
        )

    current = {
        "type": transaction["type"],
        "currency_code": code,
        "amount": pence_to_input(
            transaction["amount_pence"], code
        ),
        "description": transaction["description"],
        "category": transaction["category"],
        "date": transaction["date"],
    }

    return render_form(
        current, errors={}, transaction=transaction
    )

@bp.route("/<int:transaction_id>/delete", methods=("POST",))
@login_required
def delete(transaction_id):
    get_own_transaction(transaction_id)

    db = get_db()

    db.execute("""
        DELETE FROM transactions
        WHERE id = ? AND user_id = ?
    """, (transaction_id, g.user["id"]))

    db.commit()

    flash("Transaction deleted.", "success")

    return redirect(
        url_for("transactions.list_transactions")
    )