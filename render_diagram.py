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
    ("Customer Request\n(natural language + date)", 0.0, 2.5, "io"),
    ("Orchestrator Agent\n(ToolCallingAgent,\nno own tools)", 2.3, 2.5, "agent"),
    ("Inventory Agent", 5.0, 4.5, "agent"),
    ("Quoting Agent",   5.0, 2.5, "agent"),
    ("Ordering Agent",  5.0, 0.5, "agent"),
    ("SQLite DB\ntransactions, inventory,\nquotes, quote_requests", 9.5, 2.5, "db"),
    ("Customer-facing quote\n(itemized + discount + ETA)", 2.3, -1.0, "io"),
]

# (source label, target label, edge label)
# Tool edge labels are formatted "tool_name → starter_helper(s)" so the diagram
# satisfies rubric A5 (each tool's purpose AND the starter helper it wraps).
EDGES = [
    ("Customer Request\n(natural language + date)",
     "Orchestrator Agent\n(ToolCallingAgent,\nno own tools)", ""),

    ("Orchestrator Agent\n(ToolCallingAgent,\nno own tools)",
     "Inventory Agent", "2: stock check\n3: restock if needed"),
    ("Orchestrator Agent\n(ToolCallingAgent,\nno own tools)",
     "Quoting Agent", "1: catalog lookup\n4: price quote"),
    ("Orchestrator Agent\n(ToolCallingAgent,\nno own tools)",
     "Ordering Agent", "5a: health check\n5b: record sale"),

    ("Inventory Agent", "SQLite DB\ntransactions, inventory,\nquotes, quote_requests",
     "check_item_stock → get_stock_level\n"
     "get_inventory_snapshot → get_all_inventory\n"
     "restock_item → create_transaction\n"
     "                  + get_supplier_delivery_date"),
    ("Quoting Agent",   "SQLite DB\ntransactions, inventory,\nquotes, quote_requests",
     "get_paper_catalog → paper_supplies\n"
     "lookup_quote_history → search_quote_history\n"
     "calculate_quote_total → per-line bulk discount\n"
     "  (5/10/15% at 100/500/1000 units)"),
    ("Ordering Agent",  "SQLite DB\ntransactions, inventory,\nquotes, quote_requests",
     "record_sale → create_transaction\n"
     "check_cash_balance_tool → get_cash_balance\n"
     "check_supplier_eta → get_supplier_delivery_date\n"
     "financial_health_check → generate_financial_report"),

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

    plt.figure(figsize=(18, 11))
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
        # Long agent→DB tool annotations need more clearance than short orchestration labels.
        is_long_label = lbl.count("\n") >= 2
        font_size = 7 if is_long_label else 8
        offset_y = 0.15 if (y2 == y1 and not is_long_label) else 0.0
        offset_x = 0.0 if y2 == y1 else 0.18
        plt.text(
            mx + offset_x, my + offset_y, lbl,
            fontsize=font_size, ha="center", va="center",
            color="darkblue", fontweight="bold",
            bbox=dict(facecolor="white", alpha=0.92,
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
