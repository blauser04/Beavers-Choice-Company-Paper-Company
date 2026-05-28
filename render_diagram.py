"""
Render the Munder Difflin agent workflow diagram as a PNG.

Mirrors the structure encoded in `workflow_diagram.mmd` but uses matplotlib
so the diagram is viewable without any Mermaid renderer installed.

Run: python render_diagram.py
"""

import matplotlib.pyplot as plt
import networkx as nx

OUTPUT = "workflow_diagram.png"

# (label, x, y, type) — types: io, agent, db
NODES = [
    ("Customer Request\n(natural language + date)", 0.0, 2.0, "io"),
    ("Orchestrator Agent\n(ToolCallingAgent,\nno own tools)", 2.0, 2.0, "agent"),
    ("Inventory Agent", 4.0, 3.5, "agent"),
    ("Quoting Agent",   4.0, 2.0, "agent"),
    ("Ordering Agent",  4.0, 0.5, "agent"),
    ("SQLite DB\ntransactions, inventory,\nquotes, quote_requests", 6.5, 2.0, "db"),
    ("Customer-facing quote\n(itemized + discount + ETA)", 2.0, 0.0, "io"),
]

# (source label, target label, edge label)
EDGES = [
    ("Customer Request\n(natural language + date)",
     "Orchestrator Agent\n(ToolCallingAgent,\nno own tools)", ""),

    ("Orchestrator Agent\n(ToolCallingAgent,\nno own tools)",
     "Inventory Agent", "2: stock check /\nrestock"),
    ("Orchestrator Agent\n(ToolCallingAgent,\nno own tools)",
     "Quoting Agent", "1: catalog lookup\n4: price quote"),
    ("Orchestrator Agent\n(ToolCallingAgent,\nno own tools)",
     "Ordering Agent", "5: record sale"),

    ("Inventory Agent", "SQLite DB\ntransactions, inventory,\nquotes, quote_requests",
     "check_item_stock\nget_inventory_snapshot\nrestock_item"),
    ("Quoting Agent",   "SQLite DB\ntransactions, inventory,\nquotes, quote_requests",
     "get_paper_catalog\nlookup_quote_history\ncalculate_quote_total"),
    ("Ordering Agent",  "SQLite DB\ntransactions, inventory,\nquotes, quote_requests",
     "record_sale\ncheck_cash_balance\ncheck_supplier_eta"),

    ("Orchestrator Agent\n(ToolCallingAgent,\nno own tools)",
     "Customer-facing quote\n(itemized + discount + ETA)", "final answer"),
]


def color_for(node_type: str) -> str:
    return {
        "io":    "#FF6347",
        "agent": "#6495ED",
        "db":    "#90EE90",
    }[node_type]


def shape_for(node_type: str) -> str:
    return {
        "io":    "d",  # diamond
        "agent": "o",  # circle
        "db":    "h",  # hexagon
    }[node_type]


def size_for(node_type: str) -> int:
    return {
        "io":    7500,
        "agent": 7500,
        "db":    8500,
    }[node_type]


def main():
    g = nx.DiGraph()
    pos = {}
    types = {}
    for label, x, y, t in NODES:
        g.add_node(label)
        pos[label] = (x, y)
        types[label] = t
    for src, dst, _ in EDGES:
        g.add_edge(src, dst)

    plt.figure(figsize=(15, 10))
    plt.title("Munder Difflin Multi-Agent System — Workflow",
              fontsize=16, fontweight="bold", pad=20)

    for label in g.nodes():
        t = types[label]
        nx.draw_networkx_nodes(
            g, pos, nodelist=[label],
            node_color=[color_for(t)],
            node_shape=shape_for(t),
            node_size=size_for(t),
            edgecolors="black", linewidths=1.5, alpha=0.9,
        )

    nx.draw_networkx_edges(
        g, pos, edge_color="black", arrowsize=22,
        width=1.8, alpha=0.85, arrowstyle="-|>",
        connectionstyle="arc3,rad=0.08",
        node_size=[size_for(types[n]) for n in g.nodes()],
    )

    for label, (x, y) in pos.items():
        plt.text(
            x, y, label,
            fontsize=9, ha="center", va="center", fontweight="bold",
            bbox=dict(facecolor="white", alpha=0.85,
                      edgecolor="lightgray", boxstyle="round,pad=0.4"),
        )

    edge_label_map = {(s, d): lbl for s, d, lbl in EDGES if lbl}
    for (src, dst), lbl in edge_label_map.items():
        x1, y1 = pos[src]
        x2, y2 = pos[dst]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        # Nudge labels off the line to avoid overlapping the arc.
        offset_y = 0.18 if y2 == y1 else 0.0
        offset_x = 0.0 if y2 == y1 else 0.18
        plt.text(
            mx + offset_x, my + offset_y, lbl,
            fontsize=8, ha="center", va="center",
            color="darkblue", fontweight="bold",
            bbox=dict(facecolor="white", alpha=0.9,
                      edgecolor="blue", boxstyle="round,pad=0.25"),
        )

    legend_elements = [
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor="#6495ED",
                   markersize=14, label="Agent"),
        plt.Line2D([0], [0], marker="h", color="w", markerfacecolor="#90EE90",
                   markersize=14, label="Database"),
        plt.Line2D([0], [0], marker="d", color="w", markerfacecolor="#FF6347",
                   markersize=14, label="Input / Output"),
    ]
    plt.legend(handles=legend_elements, loc="upper right", fontsize=11)

    plt.axis("off")
    plt.tight_layout()
    plt.savefig(OUTPUT, dpi=200, bbox_inches="tight")
    plt.close()
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
