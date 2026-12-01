"""Compute centrality and weighted HITS measures on the full directed network."""

import argparse
import csv
from pathlib import Path


DISPLAYED_LIMIT = 20


def load_network(nodes_path, edges_path):
    nodes = {}
    with nodes_path.open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            nodes[int(row["user_id"])] = int(row["activity"])

    edges = []
    with edges_path.open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            answerer = int(row["answerer_id"])
            asker = int(row["asker_id"])
            weight = int(row["weight"])
            if answerer not in nodes or asker not in nodes:
                raise ValueError(f"Edge ({answerer}, {asker}) references a user missing from {nodes_path}.")
            edges.append((answerer, asker, weight))
    return nodes, edges


def compute_degree_centrality(node_ids, edges):
    in_degree = {user: 0 for user in node_ids}
    out_degree = {user: 0 for user in node_ids}
    for answerer, asker, _ in edges:
        out_degree[answerer] += 1
        in_degree[asker] += 1

    scale = len(node_ids) - 1
    if scale <= 0:
        in_cent = {user: 0.0 for user in node_ids}
        out_cent = {user: 0.0 for user in node_ids}
    else:
        in_cent = {user: in_degree[user] / scale for user in node_ids}
        out_cent = {user: out_degree[user] / scale for user in node_ids}
    return in_degree, out_degree, in_cent, out_cent


def compute_weighted_hits(node_ids, edges, max_iter=1000, tol=1e-12):
    """Compute weighted HITS hub and authority scores with L1 normalization."""
    if not node_ids or not edges:
        zeros = {user: 0.0 for user in node_ids}
        return zeros, dict(zeros)

    hubs = {user: 1.0 / len(node_ids) for user in node_ids}
    authorities = {user: 0.0 for user in node_ids}

    for _ in range(max_iter):
        next_auth = {user: 0.0 for user in node_ids}
        for answerer, asker, weight in edges:
            next_auth[asker] += weight * hubs[answerer]

        next_hubs = {user: 0.0 for user in node_ids}
        for answerer, asker, weight in edges:
            next_hubs[answerer] += weight * next_auth[asker]

        auth_sum = sum(next_auth.values())
        if auth_sum > 0:
            next_auth = {user: score / auth_sum for user, score in next_auth.items()}

        hub_sum = sum(next_hubs.values())
        if hub_sum > 0:
            next_hubs = {user: score / hub_sum for user, score in next_hubs.items()}

        diff = (
            sum(abs(next_hubs[user] - hubs[user]) for user in node_ids)
            + sum(abs(next_auth[user] - authorities[user]) for user in node_ids)
        )
        hubs = next_hubs
        authorities = next_auth
        if diff < tol:
            break
    else:
        raise RuntimeError(f"Weighted HITS did not converge within {max_iter} iterations.")

    return hubs, authorities


def compute_metrics(nodes_path, edges_path, output_path):
    nodes, edges = load_network(nodes_path, edges_path)
    ranked = sorted(nodes, key=lambda user: (-nodes[user], user))
    displayed = set(ranked[:DISPLAYED_LIMIT])

    in_degree, out_degree, in_cent, out_cent = compute_degree_centrality(ranked, edges)
    hubs, authorities = compute_weighted_hits(ranked, edges)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.writer(target)
        writer.writerow([
            "user_id",
            "activity",
            "displayed",
            "in_degree",
            "out_degree",
            "in_degree_centrality",
            "out_degree_centrality",
            "hub_score",
            "authority_score",
        ])
        for user in ranked:
            writer.writerow([
                user,
                nodes[user],
                "true" if user in displayed else "false",
                in_degree[user],
                out_degree[user],
                f"{in_cent[user]:.6f}",
                f"{out_cent[user]:.6f}",
                f"{hubs[user]:.6f}",
                f"{authorities[user]:.6f}",
            ])

    print(
        f"Computed metrics for {len(ranked)} users ({min(len(ranked), DISPLAYED_LIMIT)} displayed) "
        f"and {len(edges)} directed edges."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nodes", type=Path, help="Input node table CSV")
    parser.add_argument("edges", type=Path, help="Input edge table CSV")
    parser.add_argument("output", type=Path, help="Destination CSV for network metrics")
    args = parser.parse_args()
    compute_metrics(args.nodes, args.edges, args.output)
