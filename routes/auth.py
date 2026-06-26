"""
Auth Routes
-----------
POST /api/auth/signup  -> create user + Stripe customer
POST /api/auth/login   -> verify credentials, return JWT
GET  /api/auth/me      -> current user info (JWT required)
"""

from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
import stripe
from flask import current_app

from extensions import db
from models import User

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/signup", methods=["POST"])
def signup():
    data = request.get_json()
    name, email, password = data.get("name"), data.get("email"), data.get("password")

    if not all([name, email, password]):
        return jsonify({"error": "name, email, and password are required"}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered"}), 409

    stripe.api_key = current_app.config["STRIPE_SECRET_KEY"]
    customer_id = None
    try:
        customer = stripe.Customer.create(name=name, email=email)
        customer_id = customer.id
    except Exception:
        pass  # allow signup even if Stripe isn't configured yet (e.g. local dev)

    user = User(
        name=name,
        email=email,
        password_hash=generate_password_hash(password),
        phone=data.get("phone"),
        stripe_customer_id=customer_id,
    )
    db.session.add(user)
    db.session.commit()

    token = create_access_token(identity=user.id)
    return jsonify({"user": user.to_dict(), "access_token": token}), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    user = User.query.filter_by(email=data.get("email")).first()

    if not user or not check_password_hash(user.password_hash, data.get("password", "")):
        return jsonify({"error": "Invalid email or password"}), 401

    token = create_access_token(identity=user.id)
    return jsonify({"user": user.to_dict(), "access_token": token})


@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def me():
    user = User.query.get_or_404(get_jwt_identity())
    return jsonify(user.to_dict())
