# Code Explanation — Beginner's Guide to Every Python File

> **Dataset Reference:**
> - UCI: https://archive.ics.uci.edu/dataset/468/online+shoppers+purchasing+intention+dataset
> - Kaggle: https://www.kaggle.com/datasets/imakash3011/online-shoppers-purchasing-intention-dataset

---

## Table of Contents

1. [How the System Works (Overview)](#1-how-the-system-works)
2. [feature_registry.py — The Feature Catalog](#2-feature_registrypy)
3. [dependency_resolver.py — Building the DAG](#3-dependency_resolverpy)
4. [feature_cache.py — Avoiding Duplicate Work](#4-feature_cachepy)
5. [execution_engine.py — Parallel Execution](#5-execution_enginepy)
6. [Purchase Model — LogisticRegression](#6-purchase-model)
7. [Recommendation Model — KNeighborsClassifier](#7-recommendation-model)
8. [Segmentation Model — KMeans](#8-segmentation-model)
9. [Fraud Model — IsolationForest](#9-fraud-model)
10. [Feature Importance Verification](#10-feature-importance)
11. [Python Concepts Explained](#11-python-concepts)

---

## 1. How the System Works

```
User clicks "Execute" in the browser
        │
        ▼
Frontend sends JSON → { models: [...], user_data: {...} }
        │
        ▼
Backend receives the request (FastAPI)
        │
        ▼
┌─── Execution Engine ──────────────────────────┐
│ Step 1: Identify which features are needed     │
│ Step 2: Build a dependency graph (DAG)         │
│ Step 3: Sort features by dependency order      │
│ Step 4: Execute features in parallel waves     │
│ Step 5: Cache computed features                │
│ Step 6: Feed features to ML models             │
│ Step 7: Return predictions                     │
└────────────────────────────────────────────────┘
        │
        ▼
Frontend displays results, graph, timeline, metrics
```

---

## 2. feature_registry.py

**Purpose:** A catalog of ALL computable features.

### What is a "Feature" in ML?

A feature is a **measurable property** used by the model. Think of it as a column in a spreadsheet.

| Feature | Type | Example Value | Meaning |
|---------|------|--------------|---------|
| `age` | Raw | 30 | User's age (comes from input) |
| `browsing_time` | Raw | 12.5 | Minutes spent browsing |
| `avg_spend` | Derived | 37.5 | purchase_history ÷ purchase_count |
| `engagement_score` | Derived | 61.25 | browsing_time × 4.5 + device_bonus |

### Key Code Explained

```python
# Each feature has: (1) dependencies, (2) compute function
FEATURE_REGISTRY = {
    "age": {
        "dependencies": [],       # No dependencies — raw input
        "compute": _compute_age,  # Function that returns the value
    },
    "avg_spend": {
        "dependencies": ["purchase_history", "purchase_count"],  # Needs these first!
        "compute": _compute_avg_spend,
    },
}
```

**Why dependencies matter:**
You can't compute `avg_spend` until you have `purchase_history` and `purchase_count`. This creates a chain:

```
purchase_history ──┐
                   ├──→ avg_spend ──→ customer_value
purchase_count  ──┘
```

### Compute Functions

```python
def _compute_avg_spend(user_data: dict, features: dict) -> float:
    # user_data = the original JSON from the user
    # features = features that have already been computed
    purchase_history = features["purchase_history"]  # Already computed!
    purchase_count = features["purchase_count"]       # Already computed!
    if float(purchase_count) == 0:
        return 0.0
    return purchase_history / float(purchase_count)   # Simple division
```

### Model → Feature Mapping

```python
MODEL_FEATURE_MAP = {
    "purchase_model": ["age", "engagement_score", "customer_value", ...],
    "fraud_model":    ["purchase_count", "engagement_score", "avg_spend", ...],
}
```

This tells the system: "If the user selects `fraud_model`, compute these features."

---

## 3. dependency_resolver.py

**Purpose:** Builds a Directed Acyclic Graph (DAG) — a tree-like structure showing which features depend on which.

### What is a DAG?

A DAG is a graph with arrows (directed) and NO CYCLES (acyclic). It's like a family tree — parents come before children, and no one is their own ancestor.

```
        age        browsing_time    purchase_count    purchase_history
         │              │                │                 │
         │              ▼                │                 ▼
         │      engagement_score         │            avg_spend
         │              │                │                │
         │              │                ▼                │
         │              │         customer_value ◄────────┘
         │              │                │
         ▼              ▼                ▼
         purchase_probability_feature
```

### Key Code Explained

```python
import networkx as nx  # A Python library for graph operations

class DependencyResolver:
    def _build_full_graph(self) -> nx.DiGraph:
        G = nx.DiGraph()  # Create an empty directed graph
        for feature, meta in FEATURE_REGISTRY.items():
            G.add_node(feature)  # Add "avg_spend" as a node
            for dep in meta["dependencies"]:
                # dep → feature means "dep must run before feature"
                G.add_edge(dep, feature)
        return G
```

### Parallel Groups (Waves)

```python
def get_parallel_execution_groups(self, required_features):
    # Wave 0: age, browsing_time, purchase_count (no dependencies)
    # Wave 1: avg_spend, engagement_score (depend on wave 0)
    # Wave 2: customer_value (depends on wave 1)
    # Wave 3: purchase_probability_feature (depends on waves 1+2)
    
    # Features in the SAME wave can run AT THE SAME TIME!
```

### Topological Sort

```python
# "Topological sort" = arrange nodes so every dependency comes first
# Example: [age, browsing_time, purchase_count, avg_spend, engagement_score, ...]
order = list(nx.topological_sort(graph))
```

---

## 4. feature_cache.py

**Purpose:** Stores computed features so we don't compute them twice.

### Why Caching Matters

If `purchase_model` and `fraud_model` both need `engagement_score`:
- **Without cache:** Compute it twice (wasteful)
- **With cache:** Compute once, reuse the result (fast!)

### Key Code

```python
class FeatureCache:
    def __init__(self):
        self._store = {}     # Dictionary: feature_name → value
        self._lock = threading.Lock()  # Prevents race conditions
        self._hit_count = 0  # How many times we found a cached value
        self._miss_count = 0 # How many times we had to compute fresh

    def get(self, key):
        with self._lock:     # Lock so only one thread reads at a time
            if key in self._store:
                self._hit_count += 1   # Cache HIT
                return self._store[key]
            self._miss_count += 1       # Cache MISS
            return None

    def set(self, key, value):
        with self._lock:
            self._store[key] = value    # Save for later reuse
```

---

## 5. execution_engine.py

**Purpose:** The "brain" that coordinates everything.

### Step-by-Step Execution

```python
def execute(self, models, user_data):
    # Step 1: Find all features needed by all models
    all_features = union of each model's required features

    # Step 2: Expand to include dependencies
    required = resolver.get_required_features(all_features)
    # If model needs "customer_value", this adds "avg_spend", "purchase_count", etc.

    # Step 3: Get parallel execution groups
    waves = resolver.get_parallel_execution_groups(required)
    # waves = [
    #   ["age", "browsing_time", "purchase_count"],  # Wave 0
    #   ["avg_spend", "engagement_score"],             # Wave 1
    #   ["customer_value"],                            # Wave 2
    # ]

    # Step 4: Execute each wave
    for wave in waves:
        # All features in this wave run IN PARALLEL
        with ThreadPoolExecutor(max_workers=8) as executor:
            # Submit all features to the thread pool
            for feature in wave:
                executor.submit(compute_feature, feature)

    # Step 5: Run ML models
    for model in models:
        output = run_model(model, computed_features)
```

### ThreadPoolExecutor Explained

```python
from concurrent.futures import ThreadPoolExecutor

# Think of a thread pool like a team of workers:
# - max_workers=8 → 8 workers available
# - submit(task) → give a task to a free worker
# - as_completed(futures) → collect results as workers finish

with ThreadPoolExecutor(max_workers=8) as executor:
    future1 = executor.submit(compute, "age")      # Worker 1 computes age
    future2 = executor.submit(compute, "browsing")  # Worker 2 computes browsing
    # Both run AT THE SAME TIME on different CPU threads!
```

---

## 6. Purchase Model

**Algorithm:** LogisticRegression

**In plain English:**
Logistic Regression draws a "decision line" through the data. Users on one side = likely to buy. Users on the other side = not likely.

```python
# Step 1: Load data from CSV
X = [[30, 61.25, 45.0], [22, 35.0, 20.0], ...]  # Features
y = [1, 0, ...]                                     # 1=bought, 0=didn't

# Step 2: Normalize (make all numbers similar scale)
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)
# Before: age=30, engagement=61.25 (different scales!)
# After:  age=0.12, engagement=0.85 (both near 0, between -3 and +3)

# Step 3: Train
model = LogisticRegression()
model.fit(X_scaled, y)  # "Learn the pattern"

# Step 4: Predict
probabilities = model.predict_proba([[30, 61.25, 45.0]])
# Returns: [[0.35, 0.65]]
#           ^^^^  ^^^^
#           |     └─ 65% chance of buying (class 1)
#           └─ 35% chance of NOT buying (class 0)
```

---

## 7. Recommendation Model

**Algorithm:** KNeighborsClassifier (KNN)

**In plain English:**
"Find the 7 most similar past users. What did they buy? Recommend the same thing."

```python
# K=7 means: look at the 7 nearest neighbors
model = KNeighborsClassifier(n_neighbors=7, weights='distance')

# Training: just stores all the data
model.fit(X_train, y_train)

# Prediction: find 7 similar users and their product tier
# If 5 out of 7 neighbors bought "tech" products → recommend tech
```

---

## 8. Segmentation Model

**Algorithm:** KMeans Clustering

**In plain English:**
"Group all users into 5 clusters. Users in the same cluster behave similarly."

```python
model = KMeans(n_clusters=5)    # Create 5 groups
model.fit(X_scaled)              # Find the best grouping

# Each cluster center represents a "typical" user for that group
# Cluster 0 center: [age=32, avg_spend=150, value=180] → "Premium Champion"
# Cluster 1 center: [age=28, avg_spend=50,  value=60]  → "Regular Loyal"
```

---

## 9. Fraud Model

**Algorithm:** IsolationForest

**In plain English:**
"Try to isolate each user. If they're easy to isolate → they're unusual → possibly fraud."

```python
model = IsolationForest(contamination=0.05)  # Expect 5% fraud
model.fit(X_scaled)

# prediction = +1 → normal
# prediction = -1 → ANOMALY (potential fraud)
```

---

## 10. Feature Importance

### Why We Need This

When someone asks "Why does your model use these features?", you need PROOF.

### The 4 Tests We Run

| Test | Question it Answers |
|------|-------------------|
| **Correlation** | "Is there a linear relationship between this feature and buying?" |
| **Random Forest** | "How much does each feature contribute to prediction accuracy?" |
| **Permutation** | "If I scramble this feature, how much worse does the model get?" |
| **ANOVA F-test** | "Is the average of this feature significantly different for buyers vs non-buyers?" |

### Running the Tests

```bash
python verification/feature_importance.py
```

This outputs a ranked list showing which features matter most. If `engagement_score` is ranked #1 across all 4 tests, you can confidently say: *"Engagement score is the most important predictor of purchases."*

---

## 11. Python Concepts Explained

### Decorators (`@router.post(...)`)
```python
@router.post("/execute")
async def execute(req):
    ...
# The @ symbol is a "decorator". It wraps the function.
# @router.post("/execute") means:
#   "When someone sends a POST request to /execute, run this function"
```

### Dataclasses (`@dataclass`)
```python
@dataclass
class FeatureResult:
    name: str
    value: Any
    execution_time_ms: float
# A dataclass auto-generates __init__, __repr__, etc.
# Instead of writing:
#   def __init__(self, name, value, execution_time_ms):
#       self.name = name
#       ...
```

### Type Hints (`def foo(x: int) -> str`)
```python
def predict(features: dict) -> dict:
# This means: "features should be a dict, and the function returns a dict"
# Python won't enforce this — it's just documentation for humans and IDEs
```

### `async def` (Asynchronous Functions)
```python
async def execute(req):
    ...
# "async" means this function can PAUSE while waiting for something
# (like a database query) without blocking other requests.
# FastAPI uses this to handle many users at once.
```

### `with` Statement (Context Manager)
```python
with ThreadPoolExecutor(max_workers=8) as executor:
    ...
# "with" ensures cleanup happens automatically.
# When the block ends, all threads are properly shut down.
# Similar to: try...finally, but cleaner.
```

### `threading.Lock` (Thread Safety)
```python
self._lock = threading.Lock()
with self._lock:
    self._store[key] = value
# A Lock prevents TWO threads from modifying the same variable
# at the same time (which would cause bugs/corruption).
# "with self._lock" = "wait for the lock, do work, release lock"
```

### List Comprehension
```python
# Normal loop:
results = []
for row in rows:
    results.append(float(row["age"]))

# List comprehension (same thing, one line):
results = [float(row["age"]) for row in rows]
```

### numpy Arrays
```python
import numpy as np
X = np.array([[30, 12, 4], [25, 8, 2]])
# A numpy array is like a spreadsheet in memory.
# Row 0: [age=30, browsing=12, purchases=4]
# Row 1: [age=25, browsing=8,  purchases=2]
# numpy is MUCH faster than regular Python lists for math.
```
