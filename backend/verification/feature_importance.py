
import os
import sys
import json
import csv
import numpy as np

# Add parent dir so we can import project modules
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# ─────────────────────────────────────────────────────────
# STEP 1: Load the dataset
# ─────────────────────────────────────────────────────────

DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "dataset.csv")
OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "importance_report.json")

FEATURE_COLS = [
    "age", "browsing_time", "purchase_count", "purchase_history",
    "device_score", "location_score", "avg_spend", "engagement_score",
    "customer_value", "recency_score",
]
TARGET_COL = "purchased"  # Binary classification target


def load_data():
    """Load CSV and return feature matrix X and target vector y."""
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    X = np.array([[float(row[col]) for col in FEATURE_COLS] for row in rows])
    y = np.array([int(row[TARGET_COL]) for row in rows])
    return X, y, rows


# ─────────────────────────────────────────────────────────
# TEST 1: Correlation Matrix
# ─────────────────────────────────────────────────────────
# WHAT IT DOES:
#   Pearson correlation measures linear relationship between
#   each feature and the target (purchased = 0 or 1).
#   Values range from -1 to +1:
#     +1 = perfect positive correlation (feature goes up → buying goes up)
#     -1 = perfect negative correlation (feature goes up → buying goes down)
#      0 = no linear relationship
#
# WHY IT MATTERS:
#   If a feature has correlation ~0 with the target, it likely
#   doesn't help the model predict purchases.
# ─────────────────────────────────────────────────────────


def test_correlation(X, y):
    """Compute Pearson correlation of each feature with the target."""
    print("\n" + "=" * 60)
    print("TEST 1: CORRELATION MATRIX (Pearson)")
    print("=" * 60)
    print("Measures how linearly related each feature is to 'purchased'.")
    print("Range: -1 (inverse) to +1 (direct). 0 means no relationship.\n")

    results = {}
    for i, name in enumerate(FEATURE_COLS):
        # np.corrcoef returns a 2x2 matrix; [0,1] is the cross-correlation
        corr = np.corrcoef(X[:, i], y)[0, 1]
        results[name] = round(float(corr), 4)
        bar = "█" * int(abs(corr) * 40)
        sign = "+" if corr >= 0 else "-"
        print(f"  {name:<22} {sign}{abs(corr):.4f}  {bar}")

    # Sort by absolute correlation
    sorted_feats = sorted(results.items(), key=lambda x: abs(x[1]), reverse=True)
    print("\n  📊 Ranked by importance:")
    for rank, (name, val) in enumerate(sorted_feats, 1):
        print(f"    {rank}. {name:<22} {val:+.4f}")

    return {"test": "correlation_matrix", "method": "Pearson", "results": results}


# ─────────────────────────────────────────────────────────
# TEST 2: Random Forest Feature Importances
# ─────────────────────────────────────────────────────────
# WHAT IT DOES:
#   A Random Forest is an ensemble of decision trees.
#   Each tree splits data on features. The more a feature
#   is used for splitting (and the bigger the improvement),
#   the higher its "importance" score.
#
# WHY IT MATTERS:
#   This captures NON-LINEAR relationships that correlation
#   might miss. It's one of the most common ways to measure
#   feature importance in real ML projects.
# ─────────────────────────────────────────────────────────


def test_random_forest_importance(X, y):
    """Train a Random Forest and extract feature importances."""
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.model_selection import train_test_split

    print("\n" + "=" * 60)
    print("TEST 2: RANDOM FOREST FEATURE IMPORTANCES")
    print("=" * 60)
    print("Trains a forest of 100 decision trees, then measures")
    print("how much each feature contributed to correct predictions.\n")

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    rf = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
    rf.fit(X_train, y_train)

    accuracy = rf.score(X_test, y_test)
    print(f"  Model accuracy on test set: {accuracy:.4f} ({accuracy*100:.1f}%)\n")

    importances = rf.feature_importances_
    results = {}
    for i, name in enumerate(FEATURE_COLS):
        results[name] = round(float(importances[i]), 4)

    sorted_feats = sorted(results.items(), key=lambda x: x[1], reverse=True)
    for rank, (name, val) in enumerate(sorted_feats, 1):
        bar = "█" * int(val * 100)
        print(f"  {rank}. {name:<22} {val:.4f}  {bar}")

    return {
        "test": "random_forest_importance",
        "method": "Gini Importance (100 trees)",
        "model_accuracy": round(accuracy, 4),
        "results": results,
    }


# ─────────────────────────────────────────────────────────
# TEST 3: Permutation Importance
# ─────────────────────────────────────────────────────────
# WHAT IT DOES:
#   Takes a trained model, then SHUFFLES one feature at a time
#   and checks how much the accuracy drops.
#   If shuffling "engagement_score" causes a big drop → it's important.
#   If shuffling "device_score" causes no drop → it's not useful.
#
# WHY IT MATTERS:
#   Unlike Test 2, this is MODEL-AGNOSTIC (works with any model).
#   It directly measures "if I destroy this feature's information,
#   how much worse does the model get?"
# ─────────────────────────────────────────────────────────


def test_permutation_importance(X, y):
    """Measure how much accuracy drops when each feature is shuffled."""
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.model_selection import train_test_split
    from sklearn.inspection import permutation_importance

    print("\n" + "=" * 60)
    print("TEST 3: PERMUTATION IMPORTANCE")
    print("=" * 60)
    print("Shuffles each feature and measures the accuracy drop.")
    print("Bigger drop = more important feature.\n")

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    rf = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
    rf.fit(X_train, y_train)

    perm = permutation_importance(rf, X_test, y_test, n_repeats=10, random_state=42, n_jobs=-1)

    results = {}
    for i, name in enumerate(FEATURE_COLS):
        mean_drop = float(perm.importances_mean[i])
        std_drop = float(perm.importances_std[i])
        results[name] = {"mean_drop": round(mean_drop, 4), "std": round(std_drop, 4)}

    sorted_feats = sorted(results.items(), key=lambda x: x[1]["mean_drop"], reverse=True)
    for rank, (name, vals) in enumerate(sorted_feats, 1):
        bar = "█" * int(vals["mean_drop"] * 200)
        print(f"  {rank}. {name:<22} drop={vals['mean_drop']:.4f} ± {vals['std']:.4f}  {bar}")

    return {
        "test": "permutation_importance",
        "method": "Shuffle + measure accuracy drop (10 repeats)",
        "results": {k: v["mean_drop"] for k, v in results.items()},
        "detailed_results": results,
    }


# ─────────────────────────────────────────────────────────
# TEST 4: Statistical Test (ANOVA F-test)
# ─────────────────────────────────────────────────────────
# WHAT IT DOES:
#   ANOVA (Analysis of Variance) tests whether the MEAN value
#   of a feature is significantly different between the two
#   groups (purchased=0 vs purchased=1).
#
#   F-score: higher = bigger difference between groups
#   p-value: lower = more statistically significant
#     p < 0.05  → significant (feature matters)
#     p > 0.05  → not significant (feature might not help)
#
# WHY IT MATTERS:
#   This is a pure statistical test — no model needed.
#   It proves mathematically whether a feature's distribution
#   is different for buyers vs non-buyers.
# ─────────────────────────────────────────────────────────


def test_anova_f_test(X, y):
    """Run ANOVA F-test on each feature against the target."""
    from sklearn.feature_selection import f_classif

    print("\n" + "=" * 60)
    print("TEST 4: STATISTICAL TEST (ANOVA F-test)")
    print("=" * 60)
    print("Tests if feature averages differ significantly between")
    print("buyers (purchased=1) and non-buyers (purchased=0).")
    print("p < 0.05 means the feature IS statistically significant.\n")

    f_scores, p_values = f_classif(X, y)

    results = {}
    for i, name in enumerate(FEATURE_COLS):
        results[name] = {
            "f_score": round(float(f_scores[i]), 2),
            "p_value": round(float(p_values[i]), 6),
            "significant": bool(p_values[i] < 0.05),
        }

    sorted_feats = sorted(results.items(), key=lambda x: x[1]["f_score"], reverse=True)
    for rank, (name, vals) in enumerate(sorted_feats, 1):
        sig = "✅ YES" if vals["significant"] else "❌ NO "
        bar = "█" * min(40, int(vals["f_score"] / 5))
        print(f"  {rank}. {name:<22} F={vals['f_score']:<8.2f} p={vals['p_value']:.6f}  {sig}  {bar}")

    sig_count = sum(1 for v in results.values() if v["significant"])
    print(f"\n  📊 {sig_count}/{len(results)} features are statistically significant (p < 0.05)")

    return {
        "test": "anova_f_test",
        "method": "ANOVA F-test (sklearn.feature_selection.f_classif)",
        "significant_features": [n for n, v in results.items() if v["significant"]],
        "results": {k: v["f_score"] for k, v in results.items()},
        "detailed_results": results,
    }


# ─────────────────────────────────────────────────────────
# MAIN: Run all 4 tests and save report
# ─────────────────────────────────────────────────────────


def main():
    print("╔══════════════════════════════════════════════════════════╗")
    print("║   FEATURE IMPORTANCE VERIFICATION REPORT                ║")
    print("║   Dataset: 12,000 rows (synthetic e-commerce sessions)  ║")
    print("║   Reference: UCI Online Shoppers dataset                ║")
    print("╚══════════════════════════════════════════════════════════╝")

    X, y, rows = load_data()
    print(f"\nLoaded {len(rows)} rows, {len(FEATURE_COLS)} features.")
    print(f"Target: {TARGET_COL} (1={sum(y)} buyers, 0={len(y)-sum(y)} non-buyers)")

    report = {
        "dataset": {
            "source": "Synthetic (based on UCI Online Shoppers Purchasing Intention)",
            "reference_url": "https://archive.ics.uci.edu/dataset/468/online+shoppers+purchasing+intention+dataset",
            "kaggle_url": "https://www.kaggle.com/datasets/imakash3011/online-shoppers-purchasing-intention-dataset",
            "rows": len(rows),
            "features": FEATURE_COLS,
            "target": TARGET_COL,
            "buyers": int(sum(y)),
            "non_buyers": int(len(y) - sum(y)),
        },
        "tests": [],
    }

    # Run all 4 tests
    report["tests"].append(test_correlation(X, y))
    report["tests"].append(test_random_forest_importance(X, y))
    report["tests"].append(test_permutation_importance(X, y))
    report["tests"].append(test_anova_f_test(X, y))

    # ── Summary ─────────────────────────────────────────
    print("\n" + "=" * 60)
    print("SUMMARY: TOP FEATURES ACROSS ALL 4 TESTS")
    print("=" * 60)

    # Aggregate rankings
    feature_scores = {name: 0 for name in FEATURE_COLS}
    for test in report["tests"]:
        ranked = sorted(test["results"].items(), key=lambda x: abs(x[1]) if isinstance(x[1], (int, float)) else 0, reverse=True)
        for rank, (name, _) in enumerate(ranked):
            feature_scores[name] += len(FEATURE_COLS) - rank  # higher rank = more points

    final_ranking = sorted(feature_scores.items(), key=lambda x: x[1], reverse=True)
    report["final_ranking"] = {name: score for name, score in final_ranking}

    print()
    for rank, (name, score) in enumerate(final_ranking, 1):
        bar = "█" * int(score / max(1, max(feature_scores.values())) * 30)
        print(f"  {rank}. {name:<22} score={score:>3}  {bar}")

    # Save JSON report
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"\n✅ Full report saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
