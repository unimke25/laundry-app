"""Seeds default plans on first run (only if table is empty)."""

from app import db
from models import Plan


def seed_plans():
    if Plan.query.first():
        return  # already seeded

    plans = [
        Plan(name="Basic Weekly", description="1 load per week, wash & fold",
             price_cents=2999, frequency="weekly", loads_included=1,
             stripe_price_id="price_REPLACE_BASIC"),
        Plan(name="Family Weekly", description="3 loads per week, wash & fold",
             price_cents=5999, frequency="weekly", loads_included=3,
             stripe_price_id="price_REPLACE_FAMILY"),
        Plan(name="Monthly Saver", description="4 loads per month, wash & fold",
             price_cents=7999, frequency="monthly", loads_included=4,
             stripe_price_id="price_REPLACE_MONTHLY"),
    ]
    db.session.bulk_save_objects(plans)
    db.session.commit()
