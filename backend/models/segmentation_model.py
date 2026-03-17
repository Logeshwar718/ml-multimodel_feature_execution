
import os
import csv
import numpy as np

from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

_model = None
_scaler = None
_cluster_labels = None     # Maps cluster ID → human-readable names
_cluster_centers = None
_is_trained = False

REQUIRED_FEATURES = ["age", "avg_spend", "customer_value", "location_score"]
DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "dataset.csv")

# We'll assign names after seeing the cluster centers
SEGMENT_NAMES = {
    "Premium Champion":  {"color": "#FFD700", "description": "High-value, highly engaged customer"},
    "Growth Potential":  {"color": "#00C896", "description": "Growing engagement, increasing value"},
    "Regular Loyal":     {"color": "#4A9EFF", "description": "Consistent, reliable customer"},
    "Budget Conscious":  {"color": "#A78BFA", "description": "Price-sensitive, occasional buyer"},
    "At Risk":           {"color": "#FF6B6B", "description": "Declining engagement, needs retention"},
}


def _train_model():
    """Train KMeans with 5 clusters on the dataset."""
    global _model, _scaler, _cluster_labels, _cluster_centers, _is_trained

    with open(DATA_PATH, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    X = np.array([[float(row[c]) for c in REQUIRED_FEATURES] for row in rows])

    # ── Normalize features ──────────────────────────────
    _scaler = StandardScaler()
    X_scaled = _scaler.fit_transform(X)

    # ── Train KMeans with 5 clusters ────────────────────
    # n_clusters=5: we want 5 customer segments
    # n_init=10: run 10 times with different random starts, pick best
    # random_state=42: reproducible results
    _model = KMeans(n_clusters=5, n_init=10, random_state=42)
    _model.fit(X_scaled)

    _cluster_centers = _model.cluster_centers_

    # ── Auto-assign names based on cluster characteristics ──
    # We look at the UNSCALED centers to understand what each cluster means.
    # The center with the highest avg_spend+customer_value → "Premium Champion"
    centers_unscaled = _scaler.inverse_transform(_cluster_centers)

    # Score each cluster by customer_value (index 2) + avg_spend (index 1)
    cluster_scores = []
    for i, center in enumerate(centers_unscaled):
        score = center[2] * 0.6 + center[1] * 0.4  # weighted by customer_value + avg_spend
        cluster_scores.append((i, score))

    cluster_scores.sort(key=lambda x: x[1], reverse=True)

    seg_names_list = list(SEGMENT_NAMES.keys())
    _cluster_labels = {}
    for rank, (cluster_id, _score) in enumerate(cluster_scores):
        _cluster_labels[cluster_id] = seg_names_list[rank]

    _is_trained = True
    print(f"  ✅ Segmentation Model trained | 5 clusters from {len(rows)} samples")
    for cluster_id, name in sorted(_cluster_labels.items()):
        center = centers_unscaled[cluster_id]
        count = int(np.sum(_model.labels_ == cluster_id))
        print(f"     Cluster {cluster_id} ({name}): {count} users | "
              f"age={center[0]:.0f}, avg_spend={center[1]:.0f}, "
              f"value={center[2]:.0f}, loc={center[3]:.2f}")


def predict(features: dict) -> dict:
    """Assign a user to a customer segment."""
    if not _is_trained:
        _train_model()

    feature_vector = np.array([[float(features.get(c, 0)) for c in REQUIRED_FEATURES]])
    feature_scaled = _scaler.transform(feature_vector)

    # ── Predict cluster ─────────────────────────────────
    cluster_id = int(_model.predict(feature_scaled)[0])
    segment_name = _cluster_labels.get(cluster_id, "Unknown")

    # ── Distance to cluster center ──────────────────────
    # Lower distance = more "typical" member of this segment
    center = _cluster_centers[cluster_id]
    distance = float(np.linalg.norm(feature_scaled[0] - center))

    # ── All cluster distances (to show alternatives) ────
    all_distances = {}
    for cid, name in _cluster_labels.items():
        d = float(np.linalg.norm(feature_scaled[0] - _cluster_centers[cid]))
        all_distances[name] = round(d, 3)

    meta = SEGMENT_NAMES.get(segment_name, {})
    centers_unscaled = _scaler.inverse_transform(_cluster_centers)

    return {
        "customer_segment": segment_name,
        "segment_color": meta.get("color", "#888"),
        "segment_description": meta.get("description", ""),
        "cluster_id": cluster_id,
        "distance_to_center": round(distance, 3),
        "composite_score": round(float(features.get("customer_value", 0)), 2),
        "percentile": min(99, max(1, 100 - int(distance * 15))),
        "all_segments": list(SEGMENT_NAMES.keys()),
        "segment_distances": all_distances,
        "model_type": "KMeans Clustering (k=5, scikit-learn)",
        "features_used": REQUIRED_FEATURES,
    }
