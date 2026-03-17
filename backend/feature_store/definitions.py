from datetime import timedelta
import pandas as pd

from feast import Entity, FeatureView, Field, FileSource
from feast.types import Float32, Float64, Int64
from feast.value_type import ValueType
from feast.on_demand_feature_view import on_demand_feature_view


# ======================================================
# 1️⃣ Define Entity
# ======================================================

user = Entity(
    name="user",
    join_keys=["user_id"],
    value_type=ValueType.INT64
)


# ======================================================
# 2️⃣ Define Data Source
# ======================================================

user_stats_source = FileSource(
    path="data/user_stats.parquet",
    timestamp_field="event_timestamp",
    created_timestamp_column="created_timestamp",
)


# ======================================================
# 3️⃣ Feature View (Raw Features)
# ======================================================

user_stats_fv = FeatureView(
    name="user_stats",
    entities=[user],
    ttl=timedelta(days=1),
    schema=[
        Field(name="age", dtype=Float32),
        Field(name="browsing_time", dtype=Float32),
        Field(name="purchase_count", dtype=Int64),
        Field(name="purchase_history", dtype=Float32),
        Field(name="device_type", dtype=Int64),   # 0=desktop, 1=mobile
        Field(name="location_score", dtype=Float32),
    ],
    online=True,
    source=user_stats_source,
    tags={"team": "ml_ops"},
)


# ======================================================
# 4️⃣ On Demand Feature View (Derived Features)
# ======================================================

@on_demand_feature_view(
    sources=[user_stats_fv],
    schema=[
        Field(name="avg_spend", dtype=Float64),
        Field(name="engagement_score", dtype=Float64),
        Field(name="customer_value", dtype=Float64),
        Field(name="purchase_probability_feature", dtype=Float64),
        Field(name="recency_score", dtype=Float64),
    ],
)

def transformed_user_features(inputs: pd.DataFrame) -> pd.DataFrame:

    df = pd.DataFrame()

    # --------------------------------------------------
    # Average Spend
    # --------------------------------------------------

    safe_purchase_count = inputs["purchase_count"].apply(lambda x: max(x, 1))

    df["avg_spend"] = inputs["purchase_history"] / safe_purchase_count


    # --------------------------------------------------
    # Engagement Score
    # --------------------------------------------------

    device_bonus = inputs["device_type"] * 5

    df["engagement_score"] = (
        inputs["browsing_time"] * 4.5 + device_bonus
    ).clip(0, 100)


    # --------------------------------------------------
    # Customer Value
    # --------------------------------------------------

    df["customer_value"] = (
        df["avg_spend"] * 0.6
        + inputs["purchase_count"] * 10 * 0.3
        + inputs["location_score"] * 20 * 0.1
    )


    # --------------------------------------------------
    # Purchase Probability Feature
    # --------------------------------------------------

    age_factor = 1 / (1 + (inputs["age"] - 35).abs())

    df["purchase_probability_feature"] = (
        df["engagement_score"] * 0.4
        + df["customer_value"] * 0.5
        + age_factor * 10 * 0.1
    ).clip(0, 100)


    # --------------------------------------------------
    # Recency Score
    # --------------------------------------------------

    df["recency_score"] = (
        df["engagement_score"] * 0.7
        + inputs["purchase_count"] * 3.0
    ).clip(0, 100)


    return df