"""
Recommendation Model — Trained KNeighborsClassifier
====================================================

HOW THIS MODEL WORKS (for ML beginners):
─────────────────────────────────────────
K-Nearest Neighbors (KNN) is one of the simplest ML algorithms:

1. It stores ALL the training data (no complex math like neural networks).
2. When you give it a new user, it finds the K most SIMILAR users in the training data.
3. It looks at what PRODUCT TIER those similar users bought.
4. It picks the most common tier among those K neighbors.

EXAMPLE:
  New user: avg_spend=80, engagement=60
  5 nearest neighbors: [tech, tech, fashion, tech, premium]
  Prediction: "tech" (majority vote)

Then we map tiers to actual product names.

FEATURES USED:
  - purchase_history    → total historical spending
  - avg_spend           → average spend per purchase
  - engagement_score    → user activity level
  - recency_score       → how recently active

OUTPUT:
  - recommended_products (list of product names)
  - user_tier (premium/tech/fashion/lifestyle/budget)
  - confidence scores for each product

Reference dataset:
  https://archive.ics.uci.edu/dataset/468/online+shoppers+purchasing+intention+dataset
"""

import os
import csv
import numpy as np

from sklearn.neighbors import KNeighborsClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import accuracy_score

_model = None
_scaler = None
_label_encoder = None
_accuracy = None
_is_trained = False

REQUIRED_FEATURES = ["avg_spend", "engagement_score", "recency_score"]
DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "dataset.csv")

# Maps tiers to actual product names
PRODUCT_CATALOG = {
    "premium":   ["Luxury Watch", "Designer Bag", "Premium Headphones"],
    "tech":      ["Wireless Earbuds", "Smartwatch", "Laptop Stand"],
    "fashion":   ["Running Shoes", "Casual Sneakers", "Denim Jacket"],
    "lifestyle": ["Yoga Mat", "Water Bottle", "Desk Organizer"],
    "budget":    ["Phone Case", "Charging Cable", "Notebook"],
}


def _train_model():
    """Train KNN on the dataset to predict product tier."""
    global _model, _scaler, _label_encoder, _accuracy, _is_trained

    with open(DATA_PATH, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    X = np.array([[float(row[c]) for c in REQUIRED_FEATURES] for row in rows])

    # ── Encode string labels to numbers ─────────────────
    # LabelEncoder converts: "budget"=0, "fashion"=1, "lifestyle"=2, etc.
    # We need numbers because KNN calculates distances (can't do that with strings)
    _label_encoder = LabelEncoder()
    y = _label_encoder.fit_transform([row["product_tier"] for row in rows])

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    _scaler = StandardScaler()
    X_train_scaled = _scaler.fit_transform(X_train)
    X_test_scaled = _scaler.transform(X_test)

    # ── Train KNN with k=7 ─────────────────────────────
    # n_neighbors=7: look at the 7 most similar users
    # weights='distance': closer neighbors have more influence
    _model = KNeighborsClassifier(n_neighbors=7, weights='distance', n_jobs=-1)
    _model.fit(X_train_scaled, y_train)

    _accuracy = accuracy_score(y_test, _model.predict(X_test_scaled))
    _is_trained = True
    print(f"  ✅ Recommendation Model trained | Accuracy: {_accuracy:.4f} ({_accuracy*100:.1f}%)")


def predict(features: dict) -> dict:
    """Predict product recommendations for a user based on their features."""
    if not _is_trained:
        _train_model()

    feature_vector = np.array([[float(features.get(c, 0)) for c in REQUIRED_FEATURES]])
    feature_scaled = _scaler.transform(feature_vector)

    # ── Get prediction + probabilities ──────────────────
    # predict_proba returns probability for each class (tier)
    proba = _model.predict_proba(feature_scaled)[0]
    predicted_idx = np.argmax(proba)
    tier = _label_encoder.inverse_transform([predicted_idx])[0]

    # ── Build scored recommendations ────────────────────
    products = PRODUCT_CATALOG.get(tier, PRODUCT_CATALOG["budget"])
    scored = [
        {"product": p, "score": round(float(proba[predicted_idx]) * (1 - i * 0.08), 3)}
        for i, p in enumerate(products)
    ]

    # ── Find 2nd best tier for cross-sell ───────────────
    proba_copy = proba.copy()
    proba_copy[predicted_idx] = -1
    second_idx = np.argmax(proba_copy)
    second_tier = _label_encoder.inverse_transform([second_idx])[0]
    cross_sell = PRODUCT_CATALOG.get(second_tier, [])[:1]

    all_products = [s["product"] for s in scored] + cross_sell

    return {
        "recommended_products": all_products,
        "scored_recommendations": scored,
        "user_tier": tier,
        "tier_confidence": round(float(proba[predicted_idx]), 4),
        "recommendation_count": len(all_products),
        "model_accuracy": round(_accuracy, 4),
        "model_type": "KNeighborsClassifier (k=7, scikit-learn)",
        "features_used": REQUIRED_FEATURES,
    }
