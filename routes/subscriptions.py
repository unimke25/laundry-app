"""
Subscriptions Routes  (the core payment logic)
------------------------------------------------
POST /api/subscriptions/subscribe   -> start a Stripe subscription for a plan
POST /api/subscriptions/cancel      -> cancel current subscription
GET  /api/subscriptions/me          -> get current user's subscription status

How the billing flow works:
1. User picks a Plan (has a stripe_price_id pointing to a Stripe Price object).
2. We create a Stripe Subscription on the user's Stripe Customer using that price.
3. Stripe returns a client_secret for the first invoice's PaymentIntent — the
   frontend uses Stripe.js/Elements to collect card details and confirm payment.
4. Stripe then bills automatically every cycle. We just listen for webhooks
   (see routes/webhooks.py) to keep our local `status` field in sync.
"""

from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
import stripe

from extensions import db
from models import User, Plan, Subscription

subs_bp = Blueprint("subscriptions", __name__)


def _stripe():
    stripe.api_key = current_app.config["STRIPE_SECRET_KEY"]
    return stripe


@subs_bp.route("/subscribe", methods=["POST"])
@jwt_required()
def subscribe():
    user = User.query.get_or_404(get_jwt_identity())
    plan_id = request.get_json().get("plan_id")
    plan = Plan.query.get_or_404(plan_id)

    if not user.stripe_customer_id:
        return jsonify({"error": "User has no Stripe customer on file"}), 400

    stripe = _stripe()

    stripe_sub = stripe.Subscription.create(
        customer=user.stripe_customer_id,
        items=[{"price": plan.stripe_price_id}],
        payment_behavior="default_incomplete",   # waits for payment confirmation
        expand=["latest_invoice.payment_intent"],
    )

    local_sub = Subscription(
        user_id=user.id,
        plan_id=plan.id,
        stripe_subscription_id=stripe_sub.id,
        status=stripe_sub.status,
        current_period_end=datetime.fromtimestamp(stripe_sub.current_period_end),
    )
    db.session.add(local_sub)
    db.session.commit()

    client_secret = stripe_sub.latest_invoice.payment_intent.client_secret

    return jsonify({
        "subscription": local_sub.to_dict(),
        "client_secret": client_secret,   # frontend uses this to confirm card payment
    }), 201


@subs_bp.route("/cancel", methods=["POST"])
@jwt_required()
def cancel():
    user_id = get_jwt_identity()
    sub = Subscription.query.filter_by(user_id=user_id, status="active").first()
    if not sub:
        return jsonify({"error": "No active subscription found"}), 404

    stripe = _stripe()
    stripe.Subscription.delete(sub.stripe_subscription_id)

    sub.status = "canceled"
    db.session.commit()
    return jsonify({"message": "Subscription canceled", "subscription": sub.to_dict()})


@subs_bp.route("/me", methods=["GET"])
@jwt_required()
def my_subscription():
    user_id = get_jwt_identity()
    sub = (
        Subscription.query.filter_by(user_id=user_id)
        .order_by(Subscription.created_at.desc())
        .first()
    )
    if not sub:
        return jsonify({"subscription": None})
    return jsonify({"subscription": sub.to_dict()})
