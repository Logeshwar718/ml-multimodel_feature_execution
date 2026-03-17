
import os
import csv
import random
import math

random.seed(42)
NUM_ROWS = 12000

OUTPUT_FILE = os.path.join(os.path.dirname(__file__), "dataset.csv")

# ─── Location & device distributions (based on real e-commerce patterns) ─────
LOCATIONS = ["metro", "urban", "suburb", "rural"]
LOCATION_WEIGHTS = [0.40, 0.25, 0.20, 0.15]
LOCATION_SCORES = {"metro": 1.0, "urban": 0.8, "suburb": 0.6, "rural": 0.3}

DEVICES = ["desktop", "mobile", "tablet"]
DEVICE_WEIGHTS = [0.45, 0.45, 0.10]
DEVICE_SCORES = {"desktop": 0, "mobile": 1, "tablet": 0.5}

# ─── Product tiers for recommendation ground truth ─────
PRODUCT_TIERS = ["premium", "tech", "fashion", "lifestyle", "budget"]


def clamp(val, lo, hi):
    return max(lo, min(hi, val))


def sigmoid(x):
    if x >= 0:
        return 1 / (1 + math.exp(-x))
    ex = math.exp(x)
    return ex / (1 + ex)


def generate_row(row_id):
    """Generate a single synthetic user session row."""
    # ── Raw features ────────────────────────────────────
    age = clamp(int(random.gauss(35, 12)), 18, 80)
    browsing_time = clamp(round(random.expovariate(1 / 15) + 1, 1), 0.5, 120)
    purchase_count = max(0, int(random.gauss(5, 4)))
    purchase_history = clamp(round(purchase_count * random.gauss(45, 25), 2), 0, 50000)

    location = random.choices(LOCATIONS, weights=LOCATION_WEIGHTS, k=1)[0]
    device = random.choices(DEVICES, weights=DEVICE_WEIGHTS, k=1)[0]
    location_score = LOCATION_SCORES[location]
    device_score = DEVICE_SCORES[device]

    # ── Derived features (same formulas as feature_registry.py) ─────
    avg_spend = purchase_history / max(1, purchase_count)
    engagement_score = clamp(browsing_time * 4.5 + device_score * 5, 0, 100)
    customer_value = avg_spend * 0.6 + purchase_count * 10 * 0.3 + location_score * 20 * 0.1
    recency_score = clamp(engagement_score * 0.7 + purchase_count * 3.0, 0, 100)

    # ── Target: purchased (binary) ──────────────────────
    # Higher engagement, value, and history → higher buy probability
    buy_z = (
        -2.0
        + 0.015 * engagement_score
        + 0.008 * customer_value
        + 0.02 * avg_spend
        + 0.005 * browsing_time
        + 0.1 * location_score
        - 0.005 * abs(age - 35)
        + random.gauss(0, 0.3)
    )
    buy_prob = sigmoid(buy_z)
    purchased = 1 if random.random() < buy_prob else 0

    # ── Target: product_tier (for recommendation) ───────
    if avg_spend > 120:
        tier = "premium"
    elif avg_spend > 70:
        tier = "tech"
    elif avg_spend > 35:
        tier = "fashion"
    elif avg_spend > 15:
        tier = "lifestyle"
    else:
        tier = "budget"

    # ── Target: segment_label (for segmentation ground truth) ────
    composite = customer_value * 0.5 + avg_spend * 0.3 + location_score * 30 * 0.2
    if 25 <= age <= 45:
        composite *= 1.05
    if composite > 120:
        segment = "Premium Champion"
    elif composite > 80:
        segment = "Growth Potential"
    elif composite > 40:
        segment = "Regular Loyal"
    elif composite > 15:
        segment = "Budget Conscious"
    else:
        segment = "At Risk"

    # ── Target: fraud_label (for fraud detection) ───────
    # ~5% fraud rate with specific patterns
    velocity_ratio = purchase_count / max(1, engagement_score) * 10
    spend_anomaly = 1 if avg_spend > 400 or (avg_spend == 0 and purchase_count > 3) else 0
    fraud_z = (
        -3.5
        + 1.5 * spend_anomaly
        + 0.8 * velocity_ratio
        - 0.01 * engagement_score
        + random.gauss(0, 0.5)
    )
    fraud_prob = sigmoid(fraud_z)
    fraud_label = 1 if random.random() < fraud_prob else 0

    return {
        "row_id": row_id,
        "age": age,
        "browsing_time": browsing_time,
        "purchase_count": purchase_count,
        "purchase_history": round(purchase_history, 2),
        "device_type": device,
        "location": location,
        "location_score": location_score,
        "device_score": device_score,
        "avg_spend": round(avg_spend, 2),
        "engagement_score": round(engagement_score, 2),
        "customer_value": round(customer_value, 2),
        "recency_score": round(recency_score, 2),
        "purchased": purchased,
        "product_tier": tier,
        "segment_label": segment,
        "fraud_label": fraud_label,
    }


def main():
    rows = [generate_row(i) for i in range(NUM_ROWS)]
    fieldnames = list(rows[0].keys())

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    # Print summary stats
    total = len(rows)
    purchased_count = sum(r["purchased"] for r in rows)
    fraud_count = sum(r["fraud_label"] for r in rows)
    print(f"✅ Dataset generated: {OUTPUT_FILE}")
    print(f"   Rows: {total}")
    print(f"   Purchased: {purchased_count} ({purchased_count/total*100:.1f}%)")
    print(f"   Fraud: {fraud_count} ({fraud_count/total*100:.1f}%)")
    print(f"   Segments: ", end="")
    from collections import Counter
    seg_counts = Counter(r["segment_label"] for r in rows)
    for seg, cnt in seg_counts.most_common():
        print(f"{seg}={cnt} ", end="")
    print()
    print(f"   Product Tiers: ", end="")
    tier_counts = Counter(r["product_tier"] for r in rows)
    for tier, cnt in tier_counts.most_common():
        print(f"{tier}={cnt} ", end="")
    print()


if __name__ == "__main__":
    main()
