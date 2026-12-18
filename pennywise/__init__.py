import os
import secrets

from flask import Flask, redirect, url_for
from flask_wtf.csrf import CSRFProtect

from config import Config

csrf = CSRFProtect()


def create_app(config_class=Config, database_path=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    if app.config["SECRET_KEY"] == "dev-only-change-me":
        app.config["SECRET_KEY"] = secrets.token_hex(32)

    from config import ProductionConfig
    if issubclass(config_class, ProductionConfig):
        key = os.environ.get("SECRET_KEY", "")
        if len(key) < 32 or key == "dev-only-change-me":
            raise RuntimeError("Set a strong SECRET_KEY before deploying.")
        app.config["SECRET_KEY"] = key
        if not os.environ.get("DATABASE_PATH") and database_path is None:
            raise RuntimeError("Set DATABASE_PATH to a persistent disk location.")
        database_path = database_path or os.environ["DATABASE_PATH"]
        os.makedirs(os.path.dirname(os.path.abspath(database_path)), exist_ok=True)
        from werkzeug.middleware.proxy_fix import ProxyFix
        # Render terminates HTTPS; only enable for a trusted single proxy.
        if os.environ.get("TRUST_PROXY") == "1":
            app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
    os.makedirs(app.instance_path, exist_ok=True)
    app.config["DATABASE"] = database_path or os.path.join(
        app.instance_path, app.config["DATABASE_NAME"]
    )

    csrf.init_app(app)

    # imported here to avoid circular imports
    from . import analytics, auth, budget, dashboard, db, filters, transactions, settings

    db.init_app(app)
    filters.init_app(app)

    app.register_blueprint(auth.bp)
    app.register_blueprint(dashboard.bp)
    app.register_blueprint(transactions.bp)
    app.register_blueprint(budget.bp)
    app.register_blueprint(analytics.bp)
    app.register_blueprint(settings.bp)

    @app.route("/")
    def index():
        return redirect(url_for("dashboard.home"))

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; img-src 'self' data:; "
            "object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
        )
        if app.config["SESSION_COOKIE_SECURE"]:
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        return response

    @app.get("/health")
    def health():
        db.get_db().execute("SELECT 1")
        return {"status": "ok"}

    return app
