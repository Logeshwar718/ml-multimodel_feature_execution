# Dynamic Multi-Model Feature Execution Engine

A production-style ML platform prototype that orchestrates feature computation across multiple ML models using DAG-based dependency resolution, parallel execution, and intelligent caching.

## Architecture

```
┌──────────────────────────────────────┐
│         React Frontend (5173)        │
│  ModelSelector · GraphViz · Timeline │
│  ResultsPanel  · MetricsPanel        │
└──────────────┬───────────────────────┘
               │ REST API
┌──────────────▼───────────────────────┐
│        FastAPI Backend (8000)        │
│                                      │
│  ┌────────────┐  ┌────────────────┐  │
│  │ Feature    │  │ Dependency     │  │
│  │ Registry   │  │ Resolver (DAG) │  │
│  └────────────┘  └────────────────┘  │
│  ┌────────────┐  ┌────────────────┐  │
│  │ Feature    │  │ Execution      │  │
│  │ Cache      │  │ Engine         │  │
│  └────────────┘  └────────────────┘  │
│  ┌─────────────────────────────────┐ │
│  │  ML Models (sklearn-style)      │ │
│  │  Purchase · Recommend · Segment │ │
│  │  Fraud Detection                │ │
│  └─────────────────────────────────┘ │
└──────────────────────────────────────┘
```

## Quick Start

### Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

# Install dependencies
pip install -r requirements.txt

# Start the server
uvicorn main:app --reload --port 8000
```

API docs available at: http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open: http://localhost:5173

### Docker (optional)

```bash
docker build -f docker/Dockerfile -t feature-engine .
docker run -p 8000:8000 feature-engine
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/execute` | Run feature engine + ML inference |
| `POST` | `/api/v1/graph` | Get DAG graph for models |
| `GET`  | `/api/v1/metrics` | Aggregate system metrics |
| `GET`  | `/api/v1/models` | List available models |
| `GET`  | `/api/v1/features` | List all features |
| `POST` | `/api/v1/cache/clear` | Reset feature cache |

### Example Request

```bash
curl -X POST http://localhost:8000/api/v1/execute \
  -H "Content-Type: application/json" \
  -d '{
    "models": ["purchase_model", "recommendation_model"],
    "user_data": {
      "age": 30,
      "browsing_time": 12,
      "purchase_count": 4,
      "purchase_history": 150,
      "device_type": "mobile",
      "location": "metro"
    }
  }'
```

## Features

| Feature | Dependencies | Category |
|---------|-------------|----------|
| `age` | — | Raw |
| `browsing_time` | — | Raw |
| `purchase_count` | — | Raw |
| `purchase_history` | — | Raw |
| `device_type` | — | Raw |
| `location_score` | — | Raw |
| `avg_spend` | `purchase_history`, `purchase_count` | Derived |
| `engagement_score` | `browsing_time`, `device_type` | Derived |
| `customer_value` | `avg_spend`, `purchase_count`, `location_score` | Derived |
| `purchase_probability_feature` | `engagement_score`, `customer_value`, `age` | Derived |
| `recency_score` | `engagement_score`, `purchase_count` | Derived |

## ML Models

| Model | Features Required | Output |
|-------|------------------|--------|
| `purchase_model` | age, engagement_score, customer_value | `purchase_probability` (0–1) |
| `recommendation_model` | purchase_history, avg_spend, engagement_score | `recommended_products` |
| `segmentation_model` | age, avg_spend, customer_value, location_score | `customer_segment` |
| `fraud_model` | purchase_count, engagement_score, avg_spend | `fraud_risk_score` (0–1) |

## Project Structure

```
dynamic-feature-execution-engine/
├── frontend/
│   └── src/
│       ├── components/
│       │   ├── ModelSelector.jsx       # Model selection cards
│       │   ├── UserDataForm.jsx        # Input form
│       │   ├── GraphVisualization.jsx  # D3.js DAG rendering
│       │   ├── ExecutionTimeline.jsx   # Gantt-style timeline
│       │   ├── ResultsPanel.jsx        # Model output cards
│       │   └── MetricsPanel.jsx        # Observability metrics
│       ├── App.jsx
│       └── index.css
├── backend/
│   ├── main.py
│   ├── api/routes.py
│   ├── execution_engine/
│   │   ├── feature_registry.py     # Feature catalog
│   │   ├── dependency_resolver.py  # NetworkX DAG engine
│   │   ├── feature_cache.py        # Thread-safe cache
│   │   └── execution_engine.py     # Core orchestrator
│   ├── models/
│   │   ├── purchase_model.py
│   │   ├── recommendation_model.py
│   │   ├── segmentation_model.py
│   │   └── fraud_model.py
│   └── visualization/
│       └── graph_visualizer.py
├── database/schema.sql
├── docker/Dockerfile
└── README.md
```
