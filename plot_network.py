"""Draw the directed Stack Overflow network from the node and edge tables."""

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import networkx as nx


NODE_AREA = 36
EDGE_WIDTH = 1.7
NODE_COLOR = "#087f83"
EDGE_COLOR = "#475569"


def load_network(nodes_path, edges_path):
    graph = nx.DiGraph()
    with nodes_path.open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            graph.add_node(int(row["user_id"]), activity=int(row["activity"]))
    with edges_path.open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            graph.add_edge(int(row["answerer_id"]), int(row["asker_id"]), weight=int(row["weight"]))
    return graph


def draw_network(graph, output):
    if not graph:
        raise ValueError("The network has no users to draw.")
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
    nodes = list(visible)
    activities = [visible.nodes[user]["activity"] for user in nodes]
    areas = [NODE_AREA * activity for activity in activities]
    weights = [weight for _, _, weight in visible.edges(data="weight")]

    figure, axis = plt.subplots(figsize=(11, 8))
    figure.subplots_adjust(top=0.82, bottom=0.13, left=0.07, right=0.93)
    figure.text(0.07, 0.94, "Stack Overflow answer network", fontsize=23, weight="bold", color="#13243b")
    figure.text(0.07, 0.895, f"{len(visible)} of {len(graph)} users · "
                f"{visible.number_of_edges()} of {graph.number_of_edges()} directed edges",
                fontsize=12, color=EDGE_COLOR)
    axis.set_axis_off()
    nx.draw_networkx_nodes(visible, positions, nodelist=nodes, node_size=areas,
                           node_color=NODE_COLOR, edgecolors="white", ax=axis)
    nx.draw_networkx_edges(visible, positions, nodelist=nodes, node_size=areas,
                           width=[EDGE_WIDTH * weight for weight in weights],
                           edge_color=EDGE_COLOR, arrowsize=13, arrowstyle="-|>",
                           connectionstyle="arc3,rad=0.10", ax=axis)
    for user, area in zip(nodes, areas):
        if area >= 800:
            axis.annotate(str(user), positions[user], ha="center", va="center",
                          fontsize=5.5, color="white", weight="bold")
            continue
        axis.annotate(str(user), positions[user], xytext=(0, -(area ** 0.5 / 2 + 4)),
                      textcoords="offset points", ha="center", va="top", fontsize=8,
                      color="#13243b", bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.6})
    axis.set_xlim(-1.18, 1.18)
    isolate_rows = (len(isolates) + 9) // 10
    lower_limit = -1.72 - 0.28 * (isolate_rows - 1) if isolate_rows else -1.18
    axis.set_ylim(lower_limit, 1.16)

    handles = [
        Line2D([], [], linestyle="none", marker="o", markerfacecolor=NODE_COLOR,
               markeredgecolor="white", markersize=(NODE_AREA * activity) ** 0.5,
               label=f"{activity} {'post' if activity == 1 else 'posts'}")
        for activity in sorted({min(activities), max(activities)})
    ]
    handles.extend(Line2D([], [], color=EDGE_COLOR, linewidth=EDGE_WIDTH * weight,
                          label=f"{weight} {'question' if weight == 1 else 'questions'} answered")
                   for weight in sorted(set(weights)))
    figure.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.065),
                  ncol=len(handles), frameon=False)
    figure.text(0.5, 0.047, "Arrows point from answerer to asker. Users ranked by posts, ties by numeric ID.",
                ha="center", fontsize=10, color=EDGE_COLOR)

    output.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output, dpi=180)
    plt.close(figure)
    print(f"Drew {len(visible)} users and {visible.number_of_edges()} directed edges.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nodes", type=Path)
    parser.add_argument("edges", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    draw_network(load_network(args.nodes, args.edges), args.output)
