"""Explicit two-branch semantic graph construction and validation."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import networkx as nx

from src.config import SceneConfig
from src.errors import GenerationError


class SemanticRole(str, Enum):
    SPAWN = "spawn"
    FORK = "fork"
    ROUTE_SHORT = "route_short"
    ROUTE_LONG = "route_long"
    MERGE = "merge"
    EXTRACTION = "extraction"


@dataclass(frozen=True, slots=True)
class SemanticNode:
    node_id: str
    role: SemanticRole
    tags: frozenset[str] = frozenset()


@dataclass(frozen=True, slots=True)
class SemanticGraph:
    """NetworkX-independent domain view of the generated route graph."""

    nodes: tuple[SemanticNode, ...]
    edges: tuple[tuple[str, str], ...]
    short_branch: tuple[str, ...]
    long_branch: tuple[str, ...]
    spawn_id: str = "spawn"
    fork_id: str = "fork"
    merge_id: str = "merge"
    extraction_id: str = "extraction"

    @property
    def node_ids(self) -> frozenset[str]:
        return frozenset(node.node_id for node in self.nodes)

    @property
    def short_length(self) -> int:
        return len(self.short_branch) - 1

    @property
    def long_length(self) -> int:
        return len(self.long_branch) - 1


def build_semantic_graph(config: SceneConfig) -> SemanticGraph:
    """Build and verify two internally node-disjoint branches by construction."""

    nodes = [
        SemanticNode("spawn", SemanticRole.SPAWN),
        SemanticNode("fork", SemanticRole.FORK),
    ]
    short_ids: list[str] = []
    for index in range(config.short_route_length):
        node_id = f"short_{index + 1}"
        tags = frozenset({"guard_risk"}) if index == config.short_route_length // 2 else frozenset()
        nodes.append(SemanticNode(node_id, SemanticRole.ROUTE_SHORT, tags))
        short_ids.append(node_id)

    long_ids: list[str] = []
    for index in range(config.long_route_length):
        node_id = f"long_{index + 1}"
        tags = frozenset({"keycard"}) if index == 0 else frozenset()
        nodes.append(SemanticNode(node_id, SemanticRole.ROUTE_LONG, tags))
        long_ids.append(node_id)

    nodes.extend(
        [
            SemanticNode("merge", SemanticRole.MERGE),
            SemanticNode(
                "extraction", SemanticRole.EXTRACTION, frozenset({"locked", "requires_keycard"})
            ),
        ]
    )
    short_branch = ("fork", *short_ids, "merge")
    long_branch = ("fork", *long_ids, "merge")
    edges = [("spawn", "fork")]
    edges.extend(zip(short_branch[:-1], short_branch[1:], strict=True))
    edges.extend(zip(long_branch[:-1], long_branch[1:], strict=True))
    edges.append(("merge", "extraction"))

    result = SemanticGraph(
        nodes=tuple(nodes),
        edges=tuple(edges),
        short_branch=short_branch,
        long_branch=long_branch,
    )
    _validate_graph(result)
    return result


def _validate_graph(graph: SemanticGraph) -> None:
    nx_graph = nx.Graph()
    nx_graph.add_nodes_from(graph.node_ids)
    nx_graph.add_edges_from(graph.edges)
    errors: list[str] = []
    if not nx.has_path(nx_graph, graph.spawn_id, graph.extraction_id):
        errors.append("spawn is not connected to extraction")
    if set(graph.short_branch[1:-1]) & set(graph.long_branch[1:-1]):
        errors.append("route branches intersect before merge")
    if graph.short_length >= graph.long_length:
        errors.append("semantic short route is not shorter than long route")
    disjoint_paths = list(
        nx.node_disjoint_paths(nx_graph, graph.fork_id, graph.merge_id)
    )
    if len(disjoint_paths) != 2:
        errors.append(f"expected exactly two fork-to-merge branches, found {len(disjoint_paths)}")
    if errors:
        raise GenerationError("invalid semantic graph: " + "; ".join(errors))
