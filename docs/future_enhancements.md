# Future Project Enhancements

This document outlines potential roadmap items to evolve the Dynamic Feature Execution Engine into a production-grade ML Platform.

---

## 🏗️ 1. Scaling & Infrastructure

### Distributed Execution
*   **Current:** Local `ThreadPoolExecutor`.
*   **Future:** Integrate **Ray** or **Celery**. Distribute feature computation tasks across a cluster of workers.
*   **Benefit:** Handle billion-row datasets and complex DAGs that exceed a single machine's RAM.

### External Feature Store
*   **Current:** Hardcoded `feature_registry.py`.
*   **Future:** Integrate with **Feast** or **Hopsworks**.
*   **Benefit:** Standardize feature definitions across training and serving, preventing "Training-Serving Skew."

### Redis-backed Caching
*   **Current:** In-memory `dict`.
*   **Future:** Use **Redis** for the `FeatureCache`.
*   **Benefit:** Persistence across restarts and shared state between multiple API instances.

---

## 🧠 2. Model Intelligence

### Explainable AI (XAI)
*   **Goal:** Tell the user *why* a model made a decision.
*   **Tooling:** **SHAP** or **LIME**.
*   **UI:** Add a "Why?" button next to each prediction that shows a waterfall chart of feature contributions.

### Automated Drift Detection
*   **Goal:** Alert when "Real World" data diverges from "Training" data.
*   **Metric:** Kolmogorov-Smirnov test or Population Stability Index (PSI).
*   **Action:** Automatically trigger a retraining pipeline when drift exceeds a threshold.

### Multi-Model Ensembling
*   **Goal:** Combine multiple models (Random Forest + XGBoost + Logistic Regression) into a single "Super Model."
*   **Benefit:** Usually provides higher accuracy than any single model alone.

---

## ⚡ 3. Real-Time Capabilities

### Streaming Ingestion
*   **Goal:** Update features based on live events.
*   **Architecture:** Connect to **Apache Kafka**. Use **Flink** to compute windowed features (e.g., "Avg spend in last 10 minutes").
*   **Benefit:** Detect fraud and offer recommendations based on behavior occurring *right now*.

### gRPC Support
*   **Goal:** Minimize latency for microservice communication.
*   **Benefit:** Binary serialization is much faster than JSON for high-throughput model serving.

---

## 🎨 4. Developer & User Experience

### No-Code Registry
*   **Goal:** Allow non-developers (Data Analysts) to add features.
*   **UI:** A "Feature Builder" where users can write SQL or select mathematical transforms (Log, Square, Mix) to create new features.

### Versioned Models
*   **Goal:** Keep track of model history.
*   **Tooling:** **MLflow**.
*   **UI:** A dashboard showing the accuracy of every model version over time and the ability to "Roll Back" to a previous version if a new one fails.

---

## 📈 5. Database Integration
*   **Goal:** Move away from `dataset.csv`.
*   **Action:** Implement the PostgreSQL schema defined in `database/schema.sql`.
*   **Benefit:** Proper data management, relations, and historical audit logs of every model execution.
