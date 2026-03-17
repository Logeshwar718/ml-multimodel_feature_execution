
import os
import sys
import csv
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import confusion_matrix, classification_report, accuracy_score, precision_score, recall_score, f1_score

# Add parent dir so we can import project modules if needed
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "dataset.csv")

# Same features used in the production purchase_model.py
FEATURE_COLS = ["age", "engagement_score", "customer_value"]
TARGET_COL = "purchased"

def load_data():
    """Load the dataset and return features and target."""
    if not os.path.exists(DATA_PATH):
        print(f"❌ Error: Dataset not found at {DATA_PATH}")
        sys.exit(1)
        
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    X = np.array([[float(row[col]) for col in FEATURE_COLS] for row in rows])
    y = np.array([int(row[TARGET_COL]) for row in rows])
    return X, y

def print_confusion_matrix(cm, labels):
    """Print a pretty confusion matrix to the console."""
    print("                Predicted")
    print(f"               {labels[0]:<10} {labels[1]:<10}")
    print(f"Actual {labels[0]:<5} | {cm[0][0]:<10} {cm[0][1]:<10} |")
    print(f"       {labels[1]:<5} | {cm[1][0]:<10} {cm[1][1]:<10} |")
    print("-" * 45)

def main():
    report_path = os.path.join(os.path.dirname(__file__), "verification_report.txt")
    with open(report_path, "w", encoding="utf-8") as report_file:
        def log(msg):
            print(msg)
            report_file.write(msg + "\n")

        log("╔══════════════════════════════════════════════════════════╗")
        log("║   MODEL PERFORMANCE & CONFUSION MATRIX VERIFICATION     ║")
        log("╚══════════════════════════════════════════════════════════╝")
        
        X, y = load_data()
        log(f"\nLoaded {len(X)} samples with {len(FEATURE_COLS)} features: {FEATURE_COLS}")
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # Scale features
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        # Define models to compare
        models = [
            ("Logistic Regression (Production)", LogisticRegression(max_iter=1000, random_state=42)),
            ("Random Forest", RandomForestClassifier(n_estimators=100, random_state=42)),
            ("Gradient Boosting", GradientBoostingClassifier(random_state=42))
        ]
        
        results = []
        for name, model in models:
            log(f"\nEvaluating: {name}...")
            model.fit(X_train_scaled, y_train)
            y_pred = model.predict(X_test_scaled)
            
            acc = accuracy_score(y_test, y_pred)
            prec = precision_score(y_test, y_pred)
            rec = recall_score(y_test, y_pred)
            f1 = f1_score(y_test, y_pred)
            cm = confusion_matrix(y_test, y_pred)
            
            log(f"  Accuracy:  {acc:.4f}")
            log(f"  Precision: {prec:.4f}")
            log(f"  Recall:    {rec:.4f}")
            log(f"  F1-Score:  {f1:.4f}")
            log("\n  Confusion Matrix:")
            
            # Inline print_confusion_matrix logic
            log("                Predicted")
            log(f"               {'No Buy':<10} {'Buy':<10}")
            log(f"Actual No Buy | {cm[0][0]:<10} {cm[0][1]:<10} |")
            log(f"       Buy    | {cm[1][0]:<10} {cm[1][1]:<10} |")
            log("-" * 45)
            
            results.append({
                "name": name,
                "accuracy": acc,
                "f1": f1
            })
        
        # Final Comparison Summary
        log("\n" + "=" * 60)
        log("SUMMARY COMPARISON")
        log("=" * 60)
        log(f"{'Model Name':<35} | {'Accuracy':<10} | {'F1-Score':<10}")
        log("-" * 60)
        
        # Sort results by accuracy
        results.sort(key=lambda x: x["accuracy"], reverse=True)
        
        for res in results:
            indicator = "⭐ MOST ACCURATE" if res == results[0] else ""
            log(f"{res['name']:<35} | {res['accuracy']:<10.4f} | {res['f1']:<10.4f} {indicator}")

        log(f"\n✅ Verification complete. Report saved to {report_path}")

if __name__ == "__main__":
    main()
