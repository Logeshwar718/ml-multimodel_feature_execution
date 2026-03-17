"""
Dependency Resolver — Builds and analyzes a DAG of feature dependencies.
Uses NetworkX for graph construction, cycle detection, and topological ordering.
"""

from typing import List, Set
import networkx as nx

from execution_engine.feature_registry import FEATURE_REGISTRY


class DependencyResolver:
    """
    Constructs a minimal feature DAG for the requested set of features
    and resolves execution order with parallel groups.
    """

    def __init__(self):
        self.full_graph = self._build_full_graph()

    def _build_full_graph(self) -> nx.DiGraph:
        """Build complete feature dependency graph from the registry."""
        G = nx.DiGraph()
        for feature, meta in FEATURE_REGISTRY.items():
            G.add_node(feature, **{
                "category": meta.get("category", "unknown"),
                "description": meta.get("description", ""),
                "dependencies": meta["dependencies"],
            })
            for dep in meta["dependencies"]:
                G.add_edge(dep, feature)  # dep → feature (dep must run first)
        return G

    def get_required_features(self, root_features: List[str]) -> Set[str]:
        """
        Compute the transitive closure of features needed
        to satisfy all root_features (including their dependencies).
        """
        required: Set[str] = set()
        stack = list(root_features)
        while stack:
            feat = stack.pop()
            if feat not in required:
                required.add(feat)
                deps = FEATURE_REGISTRY.get(feat, {}).get("dependencies", [])
                stack.extend(deps)
        return required

    def build_subgraph(self, required_features: Set[str]) -> nx.DiGraph:
        """Return the induced subgraph for only the required features."""
        return self.full_graph.subgraph(required_features).copy()

    def detect_cycles(self, graph: nx.DiGraph) -> List:
        """Raise ValueError if any cycle is detected."""
        cycles = list(nx.simple_cycles(graph))
        if cycles:
            raise ValueError(f"Circular dependency detected: {cycles}")
        return []

    def get_parallel_execution_groups(self, required_features: Set[str]) -> List[List[str]]:
        """
        Group features into parallel waves based on dependency levels.
        All features in a wave can be executed simultaneously.
        
        Wave 0 → no dependencies (raw features)
        Wave 1 → depends only on wave 0 features
        Wave N → depends on features from waves 0..N-1
        """
        subgraph = self.build_subgraph(required_features)
        self.detect_cycles(subgraph)

        levels: dict[str, int] = {}
        
        # Topological sort to assign levels
        for node in nx.topological_sort(subgraph):
            preds = list(subgraph.predecessors(node))
            if not preds:
                levels[node] = 0
            else:
                levels[node] = max(levels[p] for p in preds) + 1

        max_level = max(levels.values()) if levels else 0
        groups = []
        for level in range(max_level + 1):
            group = [f for f, l in levels.items() if l == level]
            if group:
                groups.append(sorted(group))
        return groups

    def topological_order(self, required_features: Set[str]) -> List[str]:
        """Return all features in a valid single-threaded execution order."""
        subgraph = self.build_subgraph(required_features)
        return list(nx.topological_sort(subgraph))

    def get_graph_json(self, required_features: Set[str], execution_results: dict = None) -> dict:
        """
        Serialize the subgraph into D3.js-compatible JSON format.
        Includes node positions (levels), colors by category, and edge info.
        """
        subgraph = self.build_subgraph(required_features)
        groups = self.get_parallel_execution_groups(required_features)

        # Assign level to each node
        node_level: dict[str, int] = {}
        for level_idx, group in enumerate(groups):
            for feat in group:
                node_level[feat] = level_idx

        nodes = []
        for node in subgraph.nodes():
            meta = FEATURE_REGISTRY.get(node, {})
            result_info = execution_results.get(node, {}) if execution_results else {}
            nodes.append({
                "id": node,
                "label": node.replace("_", " ").title(),
                "category": meta.get("category", "unknown"),
                "description": meta.get("description", ""),
                "level": node_level.get(node, 0),
                "execution_time_ms": result_info.get("execution_time_ms", 0),
                "from_cache": result_info.get("from_cache", False),
                "value": result_info.get("value", None),
            })

        edges = []
        for src, dst in subgraph.edges():
            edges.append({
                "source": src,
                "target": dst,
                "label": f"{src} → {dst}",
            })

        return {
            "nodes": nodes,
            "edges": edges,
            "parallel_groups": groups,
            "total_levels": len(groups),
        }
