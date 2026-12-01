"""Draw the Bloom-labeled Stack Overflow network as a six-panel small multiples figure."""

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import networkx as nx

from build_bloom_edges import BLOOM_LEVELS
from plot_network import EDGE_COLOR, EDGE_WIDTH, NODE_AREA, NODE_COLOR, load_network


MUTED_NODE = "#cbd5e1"
MUTED_TEXT = "#94a3b8"
DARK_TEXT = "#13243b"
LEVEL_COLORS = {
    "Remembering": "#64748b",
    "Understanding": "#2563eb",
    "Applying": "#0891b2",
    "Analyzing": "#d97706",
    "Evaluating": "#9333ea",
    "Creating": "#dc2626",
}


def compute_layout(graph):
    """Compute the same top-20 user selection and positions used in plot_network.py."""
    ranked = sorted(graph, key=lambda user: (-graph.nodes[user]["activity"], user))
    visible = graph.subgraph(ranked[:20])
    isolates = sorted(nx.isolates(visible))
    connected = visible.subgraph(set(visible) - set(isolates))
    positions = nx.spring_layout(connected.to_undirected(), seed=42, weight=None)
    vertical_extent = max((abs(y) for _, y in positions.values()), default=0)
    if vertical_extent:
        positions = {user: (x, 0.86 * y / vertical_extent) for user, (x, y) in positions.items()}
    for index, user in enumerate(isolates):
        row, column = divmod(index, 10)
        row_size = min(10, len(isolates) - row * 10)
        positions[user] = (-0.95 + 1.9 * (column + 0.5) / row_size, -1.25 - 0.28 * row)
    return visible, positions, isolates


def load_bloom_edges(path):
    edges_by_level = {level: [] for level in BLOOM_LEVELS}
    with path.open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            edges_by_level[row["bloom_level"]].append(
                (int(row["answerer_id"]), int(row["asker_id"]), int(row["weight"]))
            )
    return edges_by_level


def draw_bloom_network(nodes_path, edges_path, bloom_edges_path, output):
    graph = load_network(nodes_path, edges_path)
    if not graph:
        raise ValueError("The network has no users to draw.")

    visible, positions, isolates = compute_layout(graph)
    visible_nodes = list(visible)
    visible_set = set(visible_nodes)
    activities = [visible.nodes[user]["activity"] for user in visible_nodes]
    panel_node_scale = 0.64
    areas = [NODE_AREA * panel_node_scale * activity for activity in activities]
    area_by_user = dict(zip(visible_nodes, areas))

    edges_by_level = load_bloom_edges(bloom_edges_path)
    total_bloom_edges = sum(len(items) for items in edges_by_level.values())
    displayed_bloom_edges = sum(
        1
        for items in edges_by_level.values()
        for answerer, asker, _ in items
        if answerer in visible_set and asker in visible_set
    )
    all_weights = [
        weight
        for items in edges_by_level.values()
        for answerer, asker, weight in items
        if answerer in visible_set and asker in visible_set
    ]
    legend_weights = sorted({1, *(all_weights or [1])})

    figure, axes = plt.subplots(2, 3, figsize=(15.5, 10.2))
    figure.subplots_adjust(top=0.84, bottom=0.12, left=0.04, right=0.96, wspace=0.14, hspace=0.26)
    figure.text(
        0.04,
        0.945,
        "Stack Overflow answer network by Bloom’s taxonomy level",
        fontsize=21,
        weight="bold",
        color=DARK_TEXT,
    )
    figure.text(
        0.04,
        0.905,
        f"{len(visible_nodes)} of {len(graph)} users · "
        f"{displayed_bloom_edges} of {total_bloom_edges} Bloom-labeled directed edges",
        fontsize=12,
        color=EDGE_COLOR,
    )

    isolate_rows = (len(isolates) + 9) // 10
    lower_limit = -1.72 - 0.28 * (isolate_rows - 1) if isolate_rows else -1.18

    for axis, level in zip(axes.flat, BLOOM_LEVELS):
        full_edges = edges_by_level[level]
        panel_edges = [
            (answerer, asker, weight)
            for answerer, asker, weight in full_edges
            if answerer in visible_set and asker in visible_set
        ]

        panel_graph = nx.DiGraph()
        panel_graph.add_nodes_from(visible_nodes)
        for answerer, asker, weight in panel_edges:
            panel_graph.add_edge(answerer, asker, weight=weight)

        active_users = {user for answerer, asker, _ in panel_edges for user in (answerer, asker)}
        node_colors = [NODE_COLOR if user in active_users else MUTED_NODE for user in visible_nodes]
        accent = LEVEL_COLORS[level]

        axis.set_facecolor("#f8fafc")
        for spine in axis.spines.values():
            spine.set_edgecolor("#e2e8f0")
            spine.set_linewidth(1.0)
        axis.set_xticks([])
        axis.set_yticks([])

        axis.set_title(
            f"{level}  ({len(panel_edges)} shown · {len(full_edges)} total)",
            fontsize=11.5,
            weight="bold",
            color=DARK_TEXT,
            pad=8,
            loc="left",
        )

        nx.draw_networkx_nodes(
            panel_graph,
            positions,
            nodelist=visible_nodes,
            node_size=areas,
            node_color=node_colors,
            edgecolors="white",
            linewidths=0.9,
            ax=axis,
        )

        if panel_edges:
            weights = [panel_graph[u][v]["weight"] for u, v in panel_graph.edges()]
            nx.draw_networkx_edges(
                panel_graph,
                positions,
                nodelist=visible_nodes,
                node_size=areas,
                width=[EDGE_WIDTH * weight for weight in weights],
                edge_color=accent,
                arrowsize=11,
                arrowstyle="-|>",
                connectionstyle="arc3,rad=0.12",
                ax=axis,
            )
        else:
            axis.text(
                0.5,
                0.08,
                "No directed edges at this level",
                transform=axis.transAxes,
                ha="center",
                va="center",
                fontsize=9.2,
                style="italic",
                color=EDGE_COLOR,
                bbox={"facecolor": "white", "edgecolor": "#e2e8f0", "pad": 3.5},
            )

        for user in visible_nodes:
            area = area_by_user[user]
            is_active = user in active_users
            if area >= 400:
                axis.annotate(
                    str(user),
                    positions[user],
                    ha="center",
                    va="center",
                    fontsize=4.2,
                    color="white" if is_active else EDGE_COLOR,
                    weight="bold",
                )
                continue
            if not is_active:
                continue
            _, y_pos = positions[user]
            if y_pos > 0.35:
                offset_y = area ** 0.5 / 2 + 4.0
                va = "bottom"
            else:
                offset_y = -(area ** 0.5 / 2 + 4.0)
                va = "top"
            axis.annotate(
                str(user),
                positions[user],
                xytext=(0, offset_y),
                textcoords="offset points",
                ha="center",
                va=va,
                fontsize=7.2,
                color=DARK_TEXT,
                weight="bold",
                bbox={"facecolor": "#f8fafc", "edgecolor": "none", "pad": 0.4, "alpha": 0.85},
            )

        axis.set_xlim(-1.24, 1.24)
        axis.set_ylim(lower_limit, 1.18)

    handles = [
        Line2D(
            [],
            [],
            linestyle="none",
            marker="o",
            markerfacecolor=NODE_COLOR,
            markeredgecolor="white",
            markersize=(NODE_AREA * panel_node_scale * activity) ** 0.5,
            label=f"{activity} {'post' if activity == 1 else 'posts'} (active)",
        )
        for activity in sorted({min(activities), max(activities)})
    ]
    handles.append(
        Line2D(
            [],
            [],
            linestyle="none",
            marker="o",
            markerfacecolor=MUTED_NODE,
            markeredgecolor="white",
            markersize=6,
            label="No edge in level",
        )
    )
    handles.extend(
        Line2D(
            [],
            [],
            color=EDGE_COLOR,
            linewidth=EDGE_WIDTH * weight,
            label=f"{weight} {'question' if weight == 1 else 'questions'} answered",
        )
        for weight in legend_weights
    )
    figure.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.5, 0.052),
        ncol=len(handles),
        frameon=False,
        fontsize=9.5,
    )
    figure.text(
        0.5,
        0.025,
        "Same 20 users, node positions, and width scale as the aggregate network (results/network.png). "
        "Arrows point from answerer to asker; active endpoints are labeled in each panel.",
        ha="center",
        fontsize=9.5,
        color=EDGE_COLOR,
    )

    output.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output, dpi=180)
    plt.close(figure)
    print(
        f"Drew {len(visible_nodes)} users across {len(BLOOM_LEVELS)} Bloom panels "
        f"({displayed_bloom_edges} of {total_bloom_edges} Bloom edges shown)."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nodes", type=Path, help="Input node table CSV")
    parser.add_argument("edges", type=Path, help="Input aggregate edge table CSV (for consistent layout)")
    parser.add_argument("bloom_edges", type=Path, help="Input Bloom-labeled edge table CSV")
    parser.add_argument("output", type=Path, help="Destination PNG for the Bloom network figure")
    args = parser.parse_args()
    draw_bloom_network(args.nodes, args.edges, args.bloom_edges, args.output)
