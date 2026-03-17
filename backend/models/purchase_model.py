
import os
import csv
import numpy as np

# ─── These are from scikit-learn ────────────────────────
# LogisticRegression: the classifier that learns to predict 0 or 1
# train_test_split:   splits data into training and testing sets
# StandardScaler:     normalizes features so they have mean=0, std=1
#                     (this helps the model learn faster and better)
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, classification_report

# ─── Global variables that persist after training ───────
_model = None         # The trained LogisticRegression model
_scaler = None        # The scaler (remembers how to normalize features)
_accuracy = None      # Model accuracy on test data
_is_trained = False   # Flag: has the model been trained?

# The features this model needs (must match column names in dataset.csv)
REQUIRED_FEATURES = ["age", "engagement_score", "customer_value"]

# Path to our dataset
DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "dataset.csv")


def _train_model():
    """
    Train the model on the dataset. Called once on first prediction.

    Step by step:
    1. Read dataset.csv
    2. Extract only the columns we need (REQUIRED_FEATURES)
    3. Split into train (80%) and test (20%)
    4. Normalize the features (StandardScaler)
    5. Train LogisticRegression
    6. Measure accuracy on the test set
    """
    global _model, _scaler, _accuracy, _is_trained

    # ── Step 1: Read the CSV file ───────────────────────
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)  # DictReader reads each row as a dictionary
        rows = list(reader)         # Convert to a list so we can iterate

    # ── Step 2: Extract feature columns and target ──────
    # X = feature matrix (each row is one user, each column is one feature)
    # y = target vector (1 = purchased, 0 = didn't purchase)
    X = np.array([
        [float(row[col]) for col in REQUIRED_FEATURES]
        for row in rows
    ])
    y = np.array([int(row["purchased"]) for row in rows])

    # ── Step 3: Split into training and testing sets ────
    # test_size=0.2 means 20% of data is held back for testing
    # random_state=42 ensures the same split every time (reproducible)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    # ── Step 4: Normalize features ──────────────────────
    # StandardScaler transforms each feature to have mean=0 and std=1.
    # WHY: LogisticRegression works better when all features are on
    # the same scale. Without scaling, a feature like "customer_value"
    # (range 0-300) would dominate "age" (range 18-80).
    _scaler = StandardScaler()
    X_train_scaled = _scaler.fit_transform(X_train)  # Learn mean/std from training data
    X_test_scaled = _scaler.transform(X_test)         # Apply same transform to test data

    # ── Step 5: Train the model ─────────────────────────
    # max_iter=1000: allow up to 1000 iterations to find the best weights
    # C=1.0: regularization strength (prevents overfitting)
    _model = LogisticRegression(max_iter=1000, C=1.0, random_state=42)
    _model.fit(X_train_scaled, y_train)

    # ── Step 6: Measure accuracy ────────────────────────
    y_pred = _model.predict(X_test_scaled)
    _accuracy = accuracy_score(y_test, y_pred)

    _is_trained = True
    print(f"  ✅ Purchase Model trained | Accuracy: {_accuracy:.4f} ({_accuracy*100:.1f}%)")


def predict(features: dict) -> dict:
    """
    Make a prediction for a single user.

    Args:
        features: dict with keys like "age", "engagement_score", etc.
                  These come from the Feature Execution Engine.

    Returns:
        dict with purchase_probability, will_buy, confidence, and model accuracy.
    """
    # Train the model if not yet trained (lazy initialization)
    if not _is_trained:
        _train_model()

    # ── Build the feature vector ────────────────────────
    # We need to extract our features in the SAME ORDER as training
    feature_vector = np.array([
        [float(features.get(col, 0)) for col in REQUIRED_FEATURES]
    ])

    # ── Normalize using the same scaler ─────────────────
    feature_scaled = _scaler.transform(feature_vector)

    # ── Get probability ─────────────────────────────────
    # predict_proba returns [[prob_class_0, prob_class_1]]
    # We want prob_class_1 (probability of purchasing)
    probabilities = _model.predict_proba(feature_scaled)
    purchase_prob = float(probabilities[0][1])  # probability of class 1

    # ── Determine confidence level ──────────────────────
    if purchase_prob > 0.7 or purchase_prob < 0.3:
        confidence = "high"     # Model is very sure
    elif purchase_prob > 0.6 or purchase_prob < 0.4:
        confidence = "medium"   # Model is somewhat sure
    else:
        confidence = "low"      # Model is unsure (close to 50/50)

    return {
        "purchase_probability": round(purchase_prob, 4),
        "will_buy": purchase_prob >= 0.5,
        "confidence": confidence,
        "model_accuracy": round(_accuracy, 4),
        "model_type": "LogisticRegression (scikit-learn)",
        "features_used": REQUIRED_FEATURES,
        "factors": {
            col: round(float(features.get(col, 0)), 3)
            for col in REQUIRED_FEATURES
        },
    }
