"""
Flux RepoMap for BIM 4D/5D/Procurement/Docs Graph (T5.1)
Computes PageRank over the cross-domain entity graph and renders a compact
token-budgeted map.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable

from flux_core.retrieval import count_tokens_offline


def compute_pagerank(
    nodes: Iterable[str],
    edges: Iterable[tuple[str, str]],
    damping: float = 0.85,
    iterations: int = 20,
) -> dict[str, float]:
    node_list = list(dict.fromkeys(nodes))
    n = len(node_list)
    if n == 0:
        return {}
    adj: dict[str, list[str]] = defaultdict(list)
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)

    ranks = {node: 1.0 / n for node in node_list}
    for _ in range(iterations):
        new_ranks = {node: (1.0 - damping) / n for node in node_list}
        for u in node_list:
            neighbors = adj.get(u, [])
            if neighbors:
                share = damping * (ranks[u] / len(neighbors))
                for v in neighbors:
                    if v in new_ranks:
                        new_ranks[v] += share
        ranks = new_ranks
    return ranks


def render_bim_repomap(
    nodes: dict[str, str],
    edges: list[tuple[str, str]],
    max_tokens: int = 600,
) -> str:
    ranks = compute_pagerank(nodes.keys(), edges)
    sorted_ids = sorted(nodes.keys(), key=lambda k: ranks.get(k, 0.0), reverse=True)
    lines: list[str] = []
    used = 0
    for nid in sorted_ids:
        line = f"- {nid} ({ranks.get(nid, 0.0):.3f}): {nodes[nid]}"
        t = count_tokens_offline(line)
        if used + t > max_tokens:
            break
        lines.append(line)
        used += t
    return "\n".join(lines)
