"""
Orders Routes
-------------
Each billing cycle generates an Order (pickup -> wash -> delivery).

POST /api/orders/create        -> manually create next order for active subscription
GET  /api/orders/me             -> list all orders for current user
PATCH /api/orders/<id>/status   -> update order status (used by driver/ops dashboard)
"""

from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from extensions import db
from models import Subscription, Order

orders_bp = Blueprint("orders", __name__)

FREQUENCY_DAYS = {"weekly": 7, "biweekly": 14, "monthly": 30}


@orders_bp.route("/create", methods=["POST"])
@jwt_required()
def create_order():
    user_id = get_jwt_identity()
    sub = Subscription.query.filter_by(user_id=user_id, status="active").first()
    if not sub:
        return jsonify({"error": "No active subscription"}), 400

    pickup = datetime.utcnow() + timedelta(days=1)          # next-day pickup
    delivery = pickup + timedelta(days=2)                   # 48hr turnaround

    order = Order(
        subscription_id=sub.id,
        pickup_date=pickup,
        delivery_date=delivery,
        status="scheduled",
    )
    db.session.add(order)
    db.session.commit()
    return jsonify(order.to_dict()), 201


@orders_bp.route("/me", methods=["GET"])
@jwt_required()
def my_orders():
    user_id = get_jwt_identity()
    sub_ids = [s.id for s in Subscription.query.filter_by(user_id=user_id).all()]
    orders = Order.query.filter(Order.subscription_id.in_(sub_ids)).order_by(Order.created_at.desc()).all()
    return jsonify([o.to_dict() for o in orders])


@orders_bp.route("/<int:order_id>/status", methods=["PATCH"])
@jwt_required()
def update_status(order_id):
    order = Order.query.get_or_404(order_id)
    new_status = request.get_json().get("status")
    valid = ["scheduled", "picked_up", "washing", "out_for_delivery", "delivered", "cancelled"]
    if new_status not in valid:
        return jsonify({"error": f"status must be one of {valid}"}), 400

    order.status = new_status
    db.session.commit()
    return jsonify(order.to_dict())
