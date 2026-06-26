"""
Plans Routes
------------
GET /api/plans  -> list all available subscription plans (public)
"""

from flask import Blueprint, jsonify
from models import Plan

plans_bp = Blueprint("plans", __name__)


@plans_bp.route("/", methods=["GET"])
def list_plans():
    plans = Plan.query.all()
    return jsonify([p.to_dict() for p in plans])
