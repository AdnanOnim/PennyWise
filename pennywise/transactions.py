from datetime import date

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from .auth import login_required
from .budget import flash_budget_alert
from .db import get_db
from .money import parse_amount, pence_to_input

bp = Blueprint("transactions", __name__, url_prefix="/transactions")

TYPES = ("income", "expense")
CATEGORIES = ("Salary", "Food", "Transport", "Shopping", "Bills", "Entertainment", "Other")
MAX_DESCRIPTION_LENGTH = 100


def get_own_transaction(transaction_id):
    # Always filter by user_id so people can't open each other's transactions.
    # Return 404 rather than 403 so we don't confirm the id exists.
    transaction = get_db().execute(
        "SELECT * FROM transactions WHERE id = ? AND user_id = ?",
        (transaction_id, g.user["id"]),
    ).fetchone()
    if transaction is None:
        abort(404)
    return transaction


def validate_form(form):
    """Returns (data, errors). errors maps field name to message, empty if valid."""
    errors = {}

    transaction_type = form.get("type", "")
    if transaction_type not in TYPES:
        errors["type"] = "Choose income or expense."

    amount_pence = None
    try:
        amount_pence = parse_amount(form.get("amount", ""))
    except ValueError as error:
        errors["amount"] = str(error)

    description = form.get("description", "").strip()
    if not description:
        errors["description"] = 'Add a short description, like "Groceries".'
    elif len(description) > MAX_DESCRIPTION_LENGTH:
        errors["description"] = f"Keep it under {MAX_DESCRIPTION_LENGTH} characters."

    category = form.get("category", "")
    if category not in CATEGORIES:
        errors["category"] = "Choose a category."

    date_text = form.get("date", "")
    try:
        day = date.fromisoformat(date_text)
        if day > date.today():
            errors["date"] = "Enter a completed transaction, not a future date."
        date_text = day.isoformat()
    except ValueError:
        errors["date"] = "Choose a valid date."

    data = {
        "type": transaction_type,
        "amount_pence": amount_pence,
        "description": description,
        "category": category,
        "date": date_text,
    }
    return data, errors


def check_budget_after_saving(data):
    today = date.today()
    # only expenses in the current month affect the budget
    if data["type"] == "expense" and data["date"][:7] == today.isoformat()[:7]:
        flash_budget_alert(g.user["id"], today)


def render_form(form, errors, transaction=None, status=200):
    return (
        render_template(
            "transactions/form.html",
            form=form,
            errors=errors,
            transaction=transaction,
            types=TYPES,
            categories=CATEGORIES,
        ),
        status,
    )


@bp.route("/")
@login_required
def list_transactions():
    type_filter = request.args.get("type", "")
    category_filter = request.args.get("category", "")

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

    db = get_db()
    totals = db.execute("SELECT type, SUM(amount_pence) AS total, COUNT(*) AS count FROM (" + sql + ") GROUP BY type", params).fetchall()
    total_income = sum(t["total"] for t in totals if t["type"] == "income")
    total_expenses = sum(t["total"] for t in totals if t["type"] == "expense")
    count = sum(t["count"] for t in totals)
    pages = max(1, (count + 49) // 50)
    page = min(pages, max(1, request.args.get("page", 1, type=int)))
    sql += " ORDER BY date DESC, id DESC LIMIT ? OFFSET ?"
    transactions = db.execute(sql, params + [50, (page - 1) * 50]).fetchall()

    return render_template(
        "transactions/list.html",
        transactions=transactions,
        page=page, pages=pages, count=count,
        total_income=total_income,
        total_expenses=total_expenses,
        type_filter=type_filter,
        category_filter=category_filter,
        types=TYPES,
        categories=CATEGORIES,
    )


@bp.route("/new", methods=("GET", "POST"))
@login_required
def create():
    if request.method == "POST":
        data, errors = validate_form(request.form)
        if errors:
            return render_form(request.form, errors, status=400)

        db = get_db()
        db.execute(
            "INSERT INTO transactions (user_id, type, amount_pence, description, category, date)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (g.user["id"], data["type"], data["amount_pence"], data["description"],
             data["category"], data["date"]),
        )
        db.commit()
        flash(f"{data['type'].capitalize()} added.", "success")
        check_budget_after_saving(data)
        return redirect(url_for("transactions.list_transactions"))

    # ?type=income preselects income (used by the "Add income" buttons)
    transaction_type = request.args.get("type", "expense")
    defaults = {
        "type": transaction_type if transaction_type in TYPES else "expense",
        "category": "Salary" if transaction_type == "income" else "Food",
        "date": date.today().isoformat(),
    }
    return render_form(defaults, errors={})


@bp.route("/<int:transaction_id>/edit", methods=("GET", "POST"))
@login_required
def edit(transaction_id):
    transaction = get_own_transaction(transaction_id)

    if request.method == "POST":
        data, errors = validate_form(request.form)
        if errors:
            return render_form(request.form, errors, transaction, status=400)

        db = get_db()
        db.execute(
            "UPDATE transactions"
            " SET type = ?, amount_pence = ?, description = ?, category = ?, date = ?"
            " WHERE id = ? AND user_id = ?",
            (data["type"], data["amount_pence"], data["description"], data["category"],
             data["date"], transaction_id, g.user["id"]),
        )
        db.commit()
        flash("Transaction updated.", "success")
        check_budget_after_saving(data)
        return redirect(url_for("transactions.list_transactions"))

    current = {
        "type": transaction["type"],
        "amount": pence_to_input(transaction["amount_pence"]),
        "description": transaction["description"],
        "category": transaction["category"],
        "date": transaction["date"],
    }
    return render_form(current, errors={}, transaction=transaction)


@bp.route("/<int:transaction_id>/delete", methods=("POST",))
@login_required
def delete(transaction_id):
    get_own_transaction(transaction_id)
    db = get_db()
    db.execute(
        "DELETE FROM transactions WHERE id = ? AND user_id = ?",
        (transaction_id, g.user["id"]),
    )
    db.commit()
    flash("Transaction deleted.", "success")
    return redirect(url_for("transactions.list_transactions"))
