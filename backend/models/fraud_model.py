
import os
import csv
import numpy as np

# IsolationForest: the anomaly detection model
# It doesn't need labels (unsupervised) — it learns what's "normal"
# and flags anything that deviates
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

_model = None
_scaler = None
_is_trained = False
_score_range = (0, 1)   # min/max scores for normalization

REQUIRED_FEATURES = ["purchase_count", "engagement_score", "avg_spend", "device_score"]
DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "dataset.csv")

RISK_THRESHOLDS = [
    ("Critical", 0.80),
    ("High", 0.60),
    ("Medium", 0.35),
    ("Low", 0.15),
    ("Minimal", 0.0),
]


def _train_model():
    """Train IsolationForest on the dataset."""
    global _model, _scaler, _is_trained, _score_range

    with open(DATA_PATH, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    X = np.array([[float(row[c]) for c in REQUIRED_FEATURES] for row in rows])

    _scaler = StandardScaler()
    X_scaled = _scaler.fit_transform(X)

    # ── Train IsolationForest ───────────────────────────
    # contamination=0.05: we expect ~5% of data to be anomalies
    # n_estimators=100: use 100 isolation trees
    # random_state=42: reproducible results
    _model = IsolationForest(
        n_estimators=100,
        contamination=0.05,
        random_state=42,
        n_jobs=-1,
    )
    _model.fit(X_scaled)

    # ── Get score range for normalization ────────────────
    # IsolationForest scores are negative (more negative = more anomalous)
    # We'll normalize them to 0-1 range
    all_scores = _model.decision_function(X_scaled)
    _score_range = (float(all_scores.min()), float(all_scores.max()))

    anomalies = np.sum(_model.predict(X_scaled) == -1)
    _is_trained = True
    print(f"  ✅ Fraud Model trained | {anomalies} anomalies detected from {len(rows)} samples ({anomalies/len(rows)*100:.1f}%)")


def predict(features: dict) -> dict:
    """Compute fraud risk for a user based on their features."""
    if not _is_trained:
        _train_model()

    feature_vector = np.array([[float(features.get(c, 0)) for c in REQUIRED_FEATURES]])
    feature_scaled = _scaler.transform(feature_vector)

    # ── Get anomaly score ───────────────────────────────
    # decision_function returns negative scores:
    #   More negative → more anomalous → higher fraud risk
    #   More positive → more normal → lower fraud risk
    raw_score = float(_model.decision_function(feature_scaled)[0])

    # ── Normalize to 0-1 range ──────────────────────────
    # Invert so that higher = MORE risk
    score_min, score_max = _score_range
    if score_max - score_min > 0:
        normalized = 1.0 - (raw_score - score_min) / (score_max - score_min)
    else:
        normalized = 0.5
    fraud_score = round(max(0.0, min(1.0, normalized)), 4)

    # ── Is this point an anomaly? ───────────────────────
    # predict returns: +1 = normal, -1 = anomaly
    prediction = _model.predict(feature_scaled)[0]
    is_anomaly = bool(prediction == -1)

    # ── Determine risk level ────────────────────────────
    risk_level = "Minimal"
    for level, threshold in RISK_THRESHOLDS:
        if fraud_score >= threshold:
            risk_level = level
            break

    # ── Compute individual risk signals ─────────────────
    purchase_count = float(features.get("purchase_count", 0))
    engagement = float(features.get("engagement_score", 50))
    avg_spend = float(features.get("avg_spend", 0))

    velocity_ratio = purchase_count / max(1, engagement)
    spend_anomaly = avg_spend > 400 or (avg_spend == 0 and purchase_count > 3)

    return {
        "fraud_risk_score": fraud_score,
        "is_anomaly": is_anomaly,
        "risk_level": risk_level,
        "raw_anomaly_score": round(raw_score, 4),
        "risk_signals": {
            "velocity_anomaly": round(min(1.0, velocity_ratio * 2), 3),
            "spend_anomaly": 1.0 if spend_anomaly else round(max(0, 1 - avg_spend / 200), 3),
            "device_risk": round(float(features.get("device_score", 0)) * 0.1, 3),
            "engagement_risk": round(max(0, (100 - engagement) / 200), 3),
        },
        "recommended_action": (
            "Block transaction" if fraud_score > 0.80
            else "Manual review" if fraud_score > 0.60
            else "Flag for monitoring" if fraud_score > 0.35
            else "Allow"
        ),
        "model_type": "IsolationForest (scikit-learn)",
        "features_used": REQUIRED_FEATURES,
    }
