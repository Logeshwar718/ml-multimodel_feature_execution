"""
Graph Visualizer — Converts NetworkX DAG to frontend-ready formats.
Provides Graphviz-style layout metadata and analytics.
"""

from typing import Any, Dict, List, Set
import networkx as nx
from execution_engine.feature_registry import FEATURE_REGISTRY, MODEL_FEATURE_MAP


CATEGORY_COLORS = {
    "raw": "#4A9EFF",        # Blue - raw input features
    "derived": "#00C896",    # Green - computed features
    "unknown": "#888888",    # Gray - fallback
}

STATUS_COLORS = {
    "computed": "#00C896",
    "cached": "#FFD700",
    "error": "#FF6B6B",
    "pending": "#888888",
}


class GraphVisualizer:
    """Provides graph layout and metadata for frontend D3.js rendering."""

    def __init__(self):
        self._full_graph = self._build_full_graph()

    def _build_full_graph(self) -> nx.DiGraph:
        G = nx.DiGraph()
        for feat, meta in FEATURE_REGISTRY.items():
            G.add_node(feat, category=meta.get("category", "unknown"))
            for dep in meta.get("dependencies", []):
                G.add_edge(dep, feat)
        return G

    def get_full_graph_json(self) -> dict:
        """Return the complete feature graph (all features)."""
        nodes = []
        for node in self._full_graph.nodes():
            meta = FEATURE_REGISTRY.get(node, {})
            nodes.append({
                "id": node,
                "label": node.replace("_", " ").title(),
                "category": meta.get("category", "unknown"),
                "color": CATEGORY_COLORS.get(meta.get("category", "unknown"), "#888"),
                "description": meta.get("description", ""),
                "dependencies": meta.get("dependencies", []),
            })

        edges = [
            {"source": s, "target": t}
            for s, t in self._full_graph.edges()
        ]
        return {"nodes": nodes, "edges": edges}

    def get_model_graph_json(self, models: List[str], execution_results: Dict = None) -> dict:
        """Return graph filtered to features needed by specified models."""
        required: Set[str] = set()
        for model in models:
            feats = MODEL_FEATURE_MAP.get(model, [])
            stack = list(feats)
            while stack:
                f = stack.pop()
                if f not in required:
                    required.add(f)
                    stack.extend(FEATURE_REGISTRY.get(f, {}).get("dependencies", []))

        subgraph = self._full_graph.subgraph(required).copy()

        # Compute level (wave) for each node
        levels: dict[str, int] = {}
        for node in nx.topological_sort(subgraph):
            preds = list(subgraph.predecessors(node))
            levels[node] = 0 if not preds else max(levels[p] for p in preds) + 1

        nodes = []
        for node in subgraph.nodes():
            meta = FEATURE_REGISTRY.get(node, {})
            exec_info = (execution_results or {}).get(node, {})
            status = (
                "cached" if exec_info.get("from_cache")
                else "computed" if "value" in exec_info
                else "pending"
            )
            nodes.append({
                "id": node,
                "label": node.replace("_", " ").title(),
                "category": meta.get("category", "unknown"),
                "color": STATUS_COLORS.get(status, "#888"),
                "base_color": CATEGORY_COLORS.get(meta.get("category", "unknown"), "#888"),
                "status": status,
                "level": levels.get(node, 0),
                "description": meta.get("description", ""),
                "dependencies": meta.get("dependencies", []),
                "execution_time_ms": exec_info.get("execution_time_ms", 0),
                "from_cache": exec_info.get("from_cache", False),
            })

        edges = [
            {"source": s, "target": t}
            for s, t in subgraph.edges()
        ]

        # Parallel groups for visualization
        max_level = max(levels.values()) if levels else 0
        parallel_groups = [
            [n for n, l in levels.items() if l == wave]
            for wave in range(max_level + 1)
        ]

        return {
            "nodes": nodes,
            "edges": edges,
            "parallel_groups": parallel_groups,
            "required_features": sorted(list(required)),
            "model_feature_map": {m: MODEL_FEATURE_MAP.get(m, []) for m in models},
        }

    def get_model_info(self) -> dict:
        """Return metadata about all available models."""
        return {
            model: {
                "required_features": feats,
                "feature_count": len(feats),
            }
            for model, feats in MODEL_FEATURE_MAP.items()
        }
