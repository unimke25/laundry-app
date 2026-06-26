"""
Database Models
----------------
User            -> one person, can have one active Subscription
Plan            -> a billing tier (e.g. Basic Weekly, Family Monthly)
Subscription    -> links a User to a Plan + Stripe subscription object
Address         -> pickup/delivery address(es) for a user
Order           -> a single pickup/wash/delivery cycle tied to a Subscription
"""

from datetime import datetime
from extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(20))
    stripe_customer_id = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    addresses = db.relationship("Address", backref="user", lazy=True)
    subscriptions = db.relationship("Subscription", backref="user", lazy=True)

    def to_dict(self):
        return {"id": self.id, "name": self.name, "email": self.email, "phone": self.phone}


class Address(db.Model):
    __tablename__ = "addresses"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    street = db.Column(db.String(200), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    state = db.Column(db.String(50))
    zip_code = db.Column(db.String(20))
    is_default = db.Column(db.Boolean, default=True)

    def to_dict(self):
        return {
            "id": self.id, "street": self.street, "city": self.city,
            "state": self.state, "zip_code": self.zip_code, "is_default": self.is_default,
        }


class Plan(db.Model):
    """A subscription tier. price_cents and stripe_price_id drive billing."""
    __tablename__ = "plans"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    description = db.Column(db.String(255))
    price_cents = db.Column(db.Integer, nullable=False)       # e.g. 2999 = $29.99
    frequency = db.Column(db.String(20), nullable=False)       # weekly | biweekly | monthly
    loads_included = db.Column(db.Integer, default=1)
    stripe_price_id = db.Column(db.String(120))                # set after creating Price in Stripe

    def to_dict(self):
        return {
            "id": self.id, "name": self.name, "description": self.description,
            "price": self.price_cents / 100, "frequency": self.frequency,
            "loads_included": self.loads_included,
        }


class Subscription(db.Model):
    __tablename__ = "subscriptions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    plan_id = db.Column(db.Integer, db.ForeignKey("plans.id"), nullable=False)
    stripe_subscription_id = db.Column(db.String(120))
    status = db.Column(db.String(30), default="incomplete")    # active | past_due | canceled | incomplete
    current_period_end = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    plan = db.relationship("Plan")
    orders = db.relationship("Order", backref="subscription", lazy=True)

    def to_dict(self):
        return {
            "id": self.id, "status": self.status, "plan": self.plan.to_dict(),
            "current_period_end": self.current_period_end.isoformat() if self.current_period_end else None,
        }


class Order(db.Model):
    """One pickup -> wash -> delivery cycle, generated each billing cycle."""
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    subscription_id = db.Column(db.Integer, db.ForeignKey("subscriptions.id"), nullable=False)
    pickup_date = db.Column(db.DateTime)
    delivery_date = db.Column(db.DateTime)
    status = db.Column(db.String(30), default="scheduled")
    # scheduled -> picked_up -> washing -> out_for_delivery -> delivered -> cancelled
    notes = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id, "status": self.status, "notes": self.notes,
            "pickup_date": self.pickup_date.isoformat() if self.pickup_date else None,
            "delivery_date": self.delivery_date.isoformat() if self.delivery_date else None,
        }
