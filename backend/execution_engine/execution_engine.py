"""
Execution Engine — Core orchestrator for feature computation.
Manages parallel execution, caching, retry logic, and metrics collection.
"""

import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

from execution_engine.feature_registry import FEATURE_REGISTRY, MODEL_FEATURE_MAP
from execution_engine.dependency_resolver import DependencyResolver
from execution_engine.feature_cache import global_cache
from feast import FeatureStore


@dataclass
class FeatureResult:
    """Result of computing a single feature."""
    name: str
    value: Any
    execution_time_ms: float
    from_cache: bool
    from_feast: bool = False
    error: Optional[str] = None
    wave: int = 0


@dataclass
class ExecutionMetrics:
    """Aggregate metrics for a full engine execution run."""
    total_features_requested: int = 0
    total_features_executed: int = 0
    features_from_cache: int = 0
    features_from_feast: int = 0
    features_computed_fresh: int = 0
    parallel_waves: int = 0
    max_parallel_tasks: int = 0
    total_execution_time_ms: float = 0.0
    cache_hit_rate: float = 0.0
    model_inference_time_ms: float = 0.0


@dataclass
class ExecutionResult:
    """Full result of an engine execution run."""
    feature_results: Dict[str, FeatureResult] = field(default_factory=dict)
    model_outputs: Dict[str, Any] = field(default_factory=dict)
    metrics: ExecutionMetrics = field(default_factory=ExecutionMetrics)
    execution_timeline: List[dict] = field(default_factory=list)
    graph_data: dict = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)


class FeatureExecutionEngine:
    """
    Orchestrates feature computation with:
    - Minimal feature set resolution
    - DAG-based dependency ordering
    - Parallel wave execution via ThreadPoolExecutor
    - Cache-first lookup
    - Automatic retry on transient failures
    - Model inference post feature computation
    """

    MAX_RETRY = 2

    def __init__(self, use_fresh_cache: bool = False):
        self.resolver = DependencyResolver()
        self.cache = global_cache
        if use_fresh_cache:
            self.cache.clear()
        self._result_lock = threading.Lock()
        
        # Initialize Feast
        try:
            repo_path = "c:/Users/loges/OneDrive/Documents/Projects/dynamic-feature-execution-engine - Copy/backend/feature_store"
            self.feast_store = FeatureStore(repo_path=repo_path)
        except Exception as e:
            print(f"Feast initialization failed: {e}")
            self.feast_store = None

    def execute(self, models: List[str], user_data: dict) -> ExecutionResult:
        """
        Main entry point. Accepts a list of model names and user input data.
        Returns ExecutionResult with feature values, model outputs, and metrics.
        """
        run_start = time.perf_counter()
        result = ExecutionResult()
        metrics = result.metrics

        # ── Step 1: Identify all required features across all models ────────
        all_model_features: Set[str] = set()
        invalid_models = [m for m in models if m not in MODEL_FEATURE_MAP]
        if invalid_models:
            result.errors.append(f"Unknown models: {invalid_models}")

        for model in models:
            if model in MODEL_FEATURE_MAP:
                all_model_features.update(MODEL_FEATURE_MAP[model])

        # Expand to include transitive dependencies
        required_features = self.resolver.get_required_features(list(all_model_features))
        metrics.total_features_requested = len(required_features)

        # ── Step 2: Get parallel execution groups (waves) ───────────────────
        try:
            waves = self.resolver.get_parallel_execution_groups(required_features)
        except ValueError as e:
            result.errors.append(str(e))
            return result

        metrics.parallel_waves = len(waves)
        metrics.max_parallel_tasks = max((len(w) for w in waves), default=0)

        computed: Dict[str, Any] = {}  # feature_name → value
        feature_results: Dict[str, FeatureResult] = {}

        # ── Step 3: Execute each wave in parallel ────────────────────────────
        for wave_idx, wave in enumerate(waves):
            wave_results = self._execute_wave(
                wave=wave,
                wave_idx=wave_idx,
                user_data=user_data,
                computed=computed,
                feature_results=feature_results,
            )
            # Merge wave results into computed dict
            for feat_name, feat_result in wave_results.items():
                computed[feat_name] = feat_result.value
                feature_results[feat_name] = feat_result

        # ── Step 4: Aggregate metrics ────────────────────────────────────────
        metrics.total_features_executed = len(feature_results)
        metrics.features_from_cache = sum(1 for r in feature_results.values() if r.from_cache)
        metrics.features_from_feast = sum(1 for r in feature_results.values() if r.from_feast)
        metrics.features_computed_fresh = metrics.total_features_executed - metrics.features_from_cache - metrics.features_from_feast
        metrics.cache_hit_rate = self.cache.cache_hit_rate

        result.feature_results = feature_results

        # ── Step 5: Run ML model inference ──────────────────────────────────
        infer_start = time.perf_counter()
        for model in models:
            if model in MODEL_FEATURE_MAP:
                try:
                    output = self._run_model(model, computed)
                    result.model_outputs[model] = output
                except Exception as e:
                    result.errors.append(f"Model {model} failed: {str(e)}")
                    result.model_outputs[model] = None
        metrics.model_inference_time_ms = round((time.perf_counter() - infer_start) * 1000, 2)

        # ── Step 6: Build execution timeline ────────────────────────────────
        result.execution_timeline = self._build_timeline(feature_results)

        # ── Step 7: Build graph data ─────────────────────────────────────────
        execution_meta = {
            name: {
                "execution_time_ms": fr.execution_time_ms,
                "from_cache": fr.from_cache,
                "value": str(fr.value)[:50] if fr.value is not None else None,
            }
            for name, fr in feature_results.items()
        }
        result.graph_data = self.resolver.get_graph_json(required_features, execution_meta)

        # Total time
        metrics.total_execution_time_ms = round((time.perf_counter() - run_start) * 1000, 2)

        return result

    def _execute_wave(
        self,
        wave: List[str],
        wave_idx: int,
        user_data: dict,
        computed: dict,
        feature_results: dict,
    ) -> Dict[str, FeatureResult]:
        """Execute all features in a wave concurrently using ThreadPoolExecutor."""
        wave_output: Dict[str, FeatureResult] = {}

        with ThreadPoolExecutor(max_workers=min(len(wave), 8)) as executor:
            future_to_feat = {
                executor.submit(
                    self._compute_feature,
                    feat_name=feat,
                    user_data=user_data,
                    computed=dict(computed),  # snapshot for thread safety
                    wave=wave_idx,
                ): feat
                for feat in wave
            }
            for future in as_completed(future_to_feat):
                feat_name = future_to_feat[future]
                try:
                    feat_result = future.result()
                    wave_output[feat_name] = feat_result
                except Exception as e:
                    wave_output[feat_name] = FeatureResult(
                        name=feat_name,
                        value=None,
                        execution_time_ms=0,
                        from_cache=False,
                        error=str(e),
                        wave=wave_idx,
                    )
        return wave_output

    def _compute_feature(
        self, feat_name: str, user_data: dict, computed: dict, wave: int
    ) -> FeatureResult:
        """Compute a single feature with cache-first lookup and retry."""
        # Cache check
        cached_val = self.cache.get(feat_name)
        if cached_val is not None:
            return FeatureResult(
                name=feat_name,
                value=cached_val,
                execution_time_ms=0.0,
                from_cache=True,
                wave=wave,
            )

        # Feast check (for raw features or pre-defined views)
        user_id = user_data.get("user_id")
        if self.feast_store and user_id:
            try:
                # We ask Feast for this specific feature
                # Note: In a real app, you'd batch this, but here we do it per-feature for the POC
                response = self.feast_store.get_online_features(
                    features=[f"user_stats:{feat_name}"] if feat_name in ["age", "browsing_time", "purchase_count", "purchase_history", "device_type", "location_score"] else [f"transformed_user_features:{feat_name}"],
                    entity_rows=[{"user_id": user_id}]
                ).to_dict()
                
                val = response.get(feat_name, [None])[0]
                if val is not None:
                    return FeatureResult(
                        name=feat_name,
                        value=val,
                        execution_time_ms=0.5, # Nominal retrieval time
                        from_cache=False,
                        from_feast=True,
                        wave=wave,
                    )
            except Exception:
                # Fallback to normal computation if Feast fails or feature not found
                pass

        # Compute with retry
        meta = FEATURE_REGISTRY[feat_name]
        compute_fn = meta["compute"]
        last_error = None

        for attempt in range(self.MAX_RETRY + 1):
            try:
                start = time.perf_counter()
                value = compute_fn(user_data, computed)
                elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
                self.cache.set(feat_name, value)
                return FeatureResult(
                    name=feat_name,
                    value=value,
                    execution_time_ms=elapsed_ms,
                    from_cache=False,
                    wave=wave,
                )
            except Exception as e:
                last_error = e
                if attempt < self.MAX_RETRY:
                    time.sleep(0.01 * (attempt + 1))  # brief backoff

        return FeatureResult(
            name=feat_name,
            value=None,
            execution_time_ms=0.0,
            from_cache=False,
            error=str(last_error),
            wave=wave,
        )

    def _run_model(self, model_name: str, computed: dict) -> Any:
        """Route to the appropriate ML model inference function."""
        from models.purchase_model import predict as purchase_predict
        from models.recommendation_model import predict as recommend_predict
        from models.segmentation_model import predict as segment_predict
        from models.fraud_model import predict as fraud_predict

        dispatch = {
            "purchase_model": purchase_predict,
            "recommendation_model": recommend_predict,
            "segmentation_model": segment_predict,
            "fraud_model": fraud_predict,
        }
        if model_name not in dispatch:
            raise ValueError(f"No inference function for model: {model_name}")
        return dispatch[model_name](computed)

    def _build_timeline(self, feature_results: Dict[str, FeatureResult]) -> List[dict]:
        """Build Gantt-style timeline data for the frontend."""
        timeline = []
        base_time = 0.0
        wave_offsets: Dict[int, float] = {}

        # Group by wave, accumulate start times
        waves: Dict[int, List[FeatureResult]] = {}
        for fr in feature_results.values():
            waves.setdefault(fr.wave, []).append(fr)

        cursor = 0.0
        for wave_idx in sorted(waves.keys()):
            wave_features = waves[wave_idx]
            wave_max_duration = max(fr.execution_time_ms for fr in wave_features) if wave_features else 0
            for fr in wave_features:
                timeline.append({
                    "feature": fr.name,
                    "label": fr.name.replace("_", " ").title(),
                    "start_ms": round(cursor, 2),
                    "end_ms": round(cursor + fr.execution_time_ms, 2),
                    "duration_ms": fr.execution_time_ms,
                    "wave": fr.wave,
                    "from_cache": fr.from_cache,
                    "from_feast": fr.from_feast,
                    "status": "cached" if fr.from_cache else ("feast" if fr.from_feast else ("error" if fr.error else "computed")),
                })
            cursor += wave_max_duration + 1  # 1ms gap between waves

        return sorted(timeline, key=lambda x: x["start_ms"])
