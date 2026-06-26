"""
Stripe Webhooks
----------------
POST /api/webhooks/stripe

Stripe calls this endpoint whenever something happens on a subscription
(payment success/failure, cancellation, etc). This is the SOURCE OF TRUTH
for subscription status — never trust only the response from /subscribe.

Events handled:
    invoice.payment_succeeded   -> mark subscription active, extend period
    invoice.payment_failed      -> mark subscription past_due
    customer.subscription.deleted -> mark subscription canceled
"""

from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
import stripe

from extensions import db
from models import Subscription

webhooks_bp = Blueprint("webhooks", __name__)


@webhooks_bp.route("/stripe", methods=["POST"])
def stripe_webhook():
    payload = request.data
    sig_header = request.headers.get("Stripe-Signature")
    endpoint_secret = current_app.config["STRIPE_WEBHOOK_SECRET"]

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
    except (ValueError, stripe.error.SignatureVerificationError):
        return jsonify({"error": "Invalid webhook signature"}), 400

    obj = event["data"]["object"]
    etype = event["type"]

    if etype == "invoice.payment_succeeded":
        sub = Subscription.query.filter_by(stripe_subscription_id=obj["subscription"]).first()
        if sub:
            sub.status = "active"
            sub.current_period_end = datetime.fromtimestamp(obj["lines"]["data"][0]["period"]["end"])
            db.session.commit()

    elif etype == "invoice.payment_failed":
        sub = Subscription.query.filter_by(stripe_subscription_id=obj["subscription"]).first()
        if sub:
            sub.status = "past_due"
            db.session.commit()

    elif etype == "customer.subscription.deleted":
        sub = Subscription.query.filter_by(stripe_subscription_id=obj["id"]).first()
        if sub:
            sub.status = "canceled"
            db.session.commit()

    return jsonify({"received": True})
