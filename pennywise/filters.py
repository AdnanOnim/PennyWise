from datetime import date

from .money import format_money


# e.g. 2026-12-03 -> 3 Dec 2026
def format_date(iso_text):
    day = date.fromisoformat(iso_text)
    return f"{day.day} {day.strftime('%b %Y')}"


def init_app(app):
    app.add_template_filter(format_money, "money")
    app.add_template_filter(format_date, "nice_date")
