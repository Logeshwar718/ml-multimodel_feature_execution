
import time
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Dict, List, Any

from execution_engine.execution_engine import FeatureExecutionEngine
from execution_engine.feature_cache import global_cache
from execution_engine.feature_registry import FEATURE_REGISTRY, MODEL_FEATURE_MAP
from visualization.graph_visualizer import GraphVisualizer

router = APIRouter()
visualizer = GraphVisualizer()

class ExecuteRequest(BaseModel):
    models: List[str] = Field(
        ...,
        example=["purchase_model", "recommendation_model"],
        description="List of model names to run",
    )
    user_data: Dict[str, Any] = Field(
        ...,
        example={
            "age": 30,
            "browsing_time": 12,
            "purchase_count": 4,
            "purchase_history": 150.0,
            "device_type": "mobile",
            "location": "metro",
        },
    )
    use_cache: bool = Field(True, description="Whether to use the global feature cache")
    fresh_run: bool = Field(False, description="If True, clears the cache before execution")


class GraphRequest(BaseModel):
    models: List[str]


# ─────────────────────────────────────────────────────────
# In-memory aggregate metrics storage
# ─────────────────────────────────────────────────────────

_aggregate_metrics = {
    "total_requests": 0,
    "total_features_executed": 0,
    "total_cache_hits": 0,
    "total_execution_time_ms": 0.0,
    "request_history": [],
}


# ─────────────────────────────────────────────────────────
# Endpoints
# ─────────────────────────────────────────────────────────

@router.post("/execute")
async def execute(req: ExecuteRequest):
    """
    Main execution endpoint.
    Accepts model list + user data, runs the Feature Execution Engine,
    returns model predictions + execution metrics + graph/timeline data.
    """
    if not req.models:
        raise HTTPException(status_code=400, detail="At least one model must be selected.")

    valid_models = set(MODEL_FEATURE_MAP.keys())
    invalid = [m for m in req.models if m not in valid_models]
    if invalid:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown models: {invalid}. Valid: {sorted(valid_models)}",
        )

    try:
        engine = FeatureExecutionEngine(use_fresh_cache=req.fresh_run)
        result = engine.execute(models=req.models, user_data=req.user_data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Execution engine error: {str(e)}")

    # Build flat response from model outputs
    response = {
        "models_executed": req.models,
        "results": {},
        "metrics": {
            "total_features_requested": result.metrics.total_features_requested,
            "total_features_executed": result.metrics.total_features_executed,
            "features_from_cache": result.metrics.features_from_cache,
            "features_computed_fresh": result.metrics.features_computed_fresh,
            "parallel_waves": result.metrics.parallel_waves,
            "max_parallel_tasks": result.metrics.max_parallel_tasks,
            "total_execution_time_ms": result.metrics.total_execution_time_ms,
            "cache_hit_rate": result.metrics.cache_hit_rate,
            "model_inference_time_ms": result.metrics.model_inference_time_ms,
        },
        "execution_timeline": result.execution_timeline,
        "graph_data": result.graph_data,
        "errors": result.errors,
        "feature_values": {
            name: {
                "value": fr.value,
                "execution_time_ms": fr.execution_time_ms,
                "from_cache": fr.from_cache,
                "wave": fr.wave,
                "error": fr.error,
            }
            for name, fr in result.feature_results.items()
        },
    }

    # Merge model outputs into results
    for model, output in result.model_outputs.items():
        response["results"][model] = output

    # Update aggregate metrics
    _aggregate_metrics["total_requests"] += 1
    _aggregate_metrics["total_features_executed"] += result.metrics.total_features_executed
    _aggregate_metrics["total_cache_hits"] += result.metrics.features_from_cache
    _aggregate_metrics["total_execution_time_ms"] += result.metrics.total_execution_time_ms
    _aggregate_metrics["request_history"].append({
        "timestamp": time.time(),
        "models": req.models,
        "execution_time_ms": result.metrics.total_execution_time_ms,
        "features_executed": result.metrics.total_features_executed,
        "cache_hits": result.metrics.features_from_cache,
    })
    # Keep last 50 requests
    _aggregate_metrics["request_history"] = _aggregate_metrics["request_history"][-50:]

    return response


@router.post("/graph")
async def get_graph(req: GraphRequest):
    """Return DAG visualization data for a list of models."""
    valid_models = set(MODEL_FEATURE_MAP.keys())
    invalid = [m for m in req.models if m not in valid_models]
    if invalid:
        raise HTTPException(status_code=400, detail=f"Unknown models: {invalid}")

    graph_data = visualizer.get_model_graph_json(req.models)
    return graph_data


@router.get("/graph/full")
async def get_full_graph():
    """Return the complete feature dependency graph (all features)."""
    return visualizer.get_full_graph_json()


@router.get("/metrics")
async def get_metrics():
    """Return aggregate system metrics across all requests."""
    total_reqs = _aggregate_metrics["total_requests"]
    total_hits = _aggregate_metrics["total_cache_hits"]
    total_feats = _aggregate_metrics["total_features_executed"]
    total_time = _aggregate_metrics["total_execution_time_ms"]

    return {
        "total_requests": total_reqs,
        "total_features_executed": total_feats,
        "total_cache_hits": total_hits,
        "global_cache_hit_rate": global_cache.cache_hit_rate,
        "avg_execution_time_ms": round(total_time / max(1, total_reqs), 2),
        "current_cache_size": len(global_cache.cached_keys),
        "cached_features": global_cache.cached_keys,
        "cache_stats": global_cache.get_stats(),
        "request_history": _aggregate_metrics["request_history"][-10:],
    }


@router.get("/models")
async def get_models():
    """Return all available models and their required features."""
    return {
        "models": visualizer.get_model_info(),
        "available": sorted(MODEL_FEATURE_MAP.keys()),
    }


@router.get("/features")
async def get_features():
    """Return all registered features with their metadata."""
    return {
        "features": {
            name: {
                "dependencies": meta["dependencies"],
                "description": meta.get("description", ""),
                "category": meta.get("category", "unknown"),
            }
            for name, meta in FEATURE_REGISTRY.items()
        },
        "total": len(FEATURE_REGISTRY),
    }


@router.post("/cache/clear")
async def clear_cache():
    """Clear the global feature cache."""
    global_cache.clear()
    return {"message": "Cache cleared successfully", "cache_size": 0}


@router.get("/health")
async def health():
    return {"status": "ok", "version": "1.0.0", "engine": "Feature Execution Engine"}
