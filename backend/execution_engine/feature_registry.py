"""
Feature Registry — Central repository of all computable features.
Each feature defines its dependencies and compute function.
Features are model-agnostic; they don't know which models use them.
"""

import time
import random


def _compute_age(user_data: dict, _features: dict) -> float:
    """Raw feature — directly from user input."""
    return float(user_data.get("age", 25))


def _compute_browsing_time(user_data: dict, _features: dict) -> float:
    """Raw feature — browsing time in minutes."""
    return float(user_data.get("browsing_time", 5.0))


def _compute_purchase_count(user_data: dict, _features: dict) -> float:
    """Raw feature — number of purchases."""
    return float(user_data.get("purchase_count", 0))


def _compute_purchase_history(user_data: dict, _features: dict) -> float:
    """Raw feature — total historical purchase amount."""
    return float(user_data.get("purchase_history", 0.0))


def _compute_device_type(user_data: dict, _features: dict) -> float:
    """Raw feature — device type encoded as float (mobile=1, desktop=0)."""
    device = user_data.get("device_type", "desktop").lower()
    return 1.0 if device == "mobile" else 0.0


def _compute_location_score(user_data: dict, _features: dict) -> float:
    """Raw feature — location-based score (metro=1.0, suburb=0.6, rural=0.3)."""
    location_map = {"metro": 1.0, "urban": 0.8, "suburb": 0.6, "rural": 0.3}
    location = user_data.get("location", "metro").lower()
    return location_map.get(location, 0.5)


def _compute_avg_spend(user_data: dict, features: dict) -> float:
    """Derived — average spend per purchase."""
    purchase_history = features["purchase_history"]
    purchase_count = features.get("purchase_count", user_data.get("purchase_count", 1))
    if float(purchase_count) == 0:
        return 0.0
    return purchase_history / float(purchase_count)


def _compute_engagement_score(user_data: dict, features: dict) -> float:
    """Derived — user engagement score (0-100) based on browsing time."""
    browsing_time = features["browsing_time"]
    device_bonus = features.get("device_type", 0) * 5
    # Simulate processing time
    time.sleep(0.002)
    score = min(100.0, browsing_time * 4.5 + device_bonus)
    return round(score, 2)


def _compute_customer_value(user_data: dict, features: dict) -> float:
    """Derived — overall customer value score combining spend and activity."""
    avg_spend = features["avg_spend"]
    purchase_count = features["purchase_count"]
    location_score = features.get("location_score", 0.5)
    time.sleep(0.003)
    value = (avg_spend * 0.6) + (float(purchase_count) * 10 * 0.3) + (location_score * 20 * 0.1)
    return round(value, 2)


def _compute_purchase_probability_feature(user_data: dict, features: dict) -> float:
    """Derived — raw probability score before model calibration."""
    engagement = features["engagement_score"]
    customer_value = features["customer_value"]
    age = features.get("age", 30)
    time.sleep(0.002)
    # Sigmoid-like combination
    raw = (engagement * 0.4 + customer_value * 0.5 + (1 / (1 + abs(age - 35))) * 10 * 0.1)
    return round(min(100.0, max(0.0, raw)), 2)


def _compute_recency_score(user_data: dict, features: dict) -> float:
    """Derived — recency score based on engagement and purchase patterns."""
    engagement = features["engagement_score"]
    purchase_count = features["purchase_count"]
    time.sleep(0.001)
    return round(min(100.0, engagement * 0.7 + float(purchase_count) * 3.0), 2)


# ─────────────────────────────────────────────────────────
# FEATURE REGISTRY
# Key   → feature name
# Value → {dependencies: [...], compute: callable}
# ─────────────────────────────────────────────────────────

FEATURE_REGISTRY = {
    # ── Raw features (no dependencies) ──────────────────
    "age": {
        "dependencies": [],
        "compute": _compute_age,
        "description": "User age from input",
        "category": "raw",
    },
    "browsing_time": {
        "dependencies": [],
        "compute": _compute_browsing_time,
        "description": "Session browsing time in minutes",
        "category": "raw",
    },
    "purchase_count": {
        "dependencies": [],
        "compute": _compute_purchase_count,
        "description": "Number of past purchases",
        "category": "raw",
    },
    "purchase_history": {
        "dependencies": [],
        "compute": _compute_purchase_history,
        "description": "Total historical purchase amount",
        "category": "raw",
    },
    "device_type": {
        "dependencies": [],
        "compute": _compute_device_type,
        "description": "Device type (mobile=1, desktop=0)",
        "category": "raw",
    },
    "location_score": {
        "dependencies": [],
        "compute": _compute_location_score,
        "description": "Location tier score",
        "category": "raw",
    },

    # ── Derived features (with dependencies) ────────────
    "avg_spend": {
        "dependencies": ["purchase_history", "purchase_count"],
        "compute": _compute_avg_spend,
        "description": "Average spend per purchase",
        "category": "derived",
    },
    "engagement_score": {
        "dependencies": ["browsing_time", "device_type"],
        "compute": _compute_engagement_score,
        "description": "User engagement score (0-100)",
        "category": "derived",
    },
    "customer_value": {
        "dependencies": ["avg_spend", "purchase_count", "location_score"],
        "compute": _compute_customer_value,
        "description": "Overall customer value metric",
        "category": "derived",
    },
    "purchase_probability_feature": {
        "dependencies": ["engagement_score", "customer_value", "age"],
        "compute": _compute_purchase_probability_feature,
        "description": "Raw purchase probability signal",
        "category": "derived",
    },
    "recency_score": {
        "dependencies": ["engagement_score", "purchase_count"],
        "compute": _compute_recency_score,
        "description": "User recency and activity score",
        "category": "derived",
    },
}

# ─────────────────────────────────────────────────────────
# MODEL → REQUIRED FEATURES MAPPING
# ─────────────────────────────────────────────────────────

MODEL_FEATURE_MAP = {
    "purchase_model": [
        "age",
        "engagement_score",
        "customer_value",
        "purchase_probability_feature",
    ],
    "recommendation_model": [
        "purchase_history",
        "avg_spend",
        "engagement_score",
        "recency_score",
    ],
    "segmentation_model": [
        "age",
        "avg_spend",
        "customer_value",
        "location_score",
    ],
    "fraud_model": [
        "purchase_count",
        "engagement_score",
        "avg_spend",
        "device_type",
    ],
}
