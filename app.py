"""
Subscription Laundry App - Main Application Entry Point
----------------------------------------------------------
Architecture:
    Flask (REST API)  +  SQLAlchemy (ORM)  +  Stripe (Subscription Billing)
    JWT auth for users, blueprint-based routing, simple HTML/JS frontend.

Run locally:
    pip install -r requirements.txt
    export STRIPE_SECRET_KEY=sk_test_xxx
    export STRIPE_WEBHOOK_SECRET=whsec_xxx
    python app.py
"""

import os
from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_cors import CORS

db = SQLAlchemy()
jwt = JWTManager()


def create_app():
    app = Flask(__name__)

    # ---- Config ----
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL", "sqlite:///laundry.db"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["JWT_SECRET_KEY"] = os.environ.get("JWT_SECRET_KEY", "dev-secret-change-me")
    app.config["STRIPE_SECRET_KEY"] = os.environ.get("STRIPE_SECRET_KEY", "")
    app.config["STRIPE_WEBHOOK_SECRET"] = os.environ.get("STRIPE_WEBHOOK_SECRET", "")

    db.init_app(app)
    jwt.init_app(app)
    CORS(app)

    # ---- Blueprints ----
    from routes.auth import auth_bp
    from routes.plans import plans_bp
    from routes.subscriptions import subs_bp
    from routes.orders import orders_bp
    from routes.webhooks import webhooks_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(plans_bp, url_prefix="/api/plans")
    app.register_blueprint(subs_bp, url_prefix="/api/subscriptions")
    app.register_blueprint(orders_bp, url_prefix="/api/orders")
    app.register_blueprint(webhooks_bp, url_prefix="/api/webhooks")

    # ---- Frontend (simple server-rendered pages) ----
    @app.route("/")
    def home():
        return render_template("index.html")

    @app.route("/subscribe")
    def subscribe_page():
        return render_template("subscribe.html")

    @app.route("/dashboard")
    def dashboard_page():
        return render_template("dashboard.html")

    with app.app_context():
        db.create_all()
        from seed import seed_plans
        seed_plans()

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, port=5000)
