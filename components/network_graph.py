import os
import tempfile
import pandas as pd
import streamlit.components.v1 as components
from pyvis.network import Network
from config.constants import INCOME_LABELS, INCOME_COLORS, ASSET_LABELS, ASSET_COLORS


def _fmt(v: float) -> str:
    if v >= 1_000_000: return f"${v/1_000_000:.2f}M"
    if v >= 1_000:     return f"${v/1_000:.0f}K"
    return f"${v:.0f}"


def render_network(alloc_df: pd.DataFrame, selected_inccats: list, min_proportion: float = 0.02):
    """
    True bipartite layout:
      Left column  → income group nodes (circles, pinned at fixed x=-400)
      Right column → asset category nodes (circles, pinned at fixed x=+400)
      All positions fixed, physics OFF — clean bipartite look.
    """
    HEIGHT = 700
    net = Network(height=f"{HEIGHT}px", width="100%", bgcolor="#0e1117",
                  font_color="white", directed=False)

    # Physics OFF — we pin everything manually
    net.set_options("""
    var options = {
      "physics": { "enabled": false },
      "nodes": {
        "shape": "circle",
        "borderWidth": 2,
        "shadow": { "enabled": true, "color": "rgba(0,0,0,0.6)", "size": 10 },
        "font": { "size": 13, "bold": true, "color": "#ffffff" }
      },
      "edges": {
        "smooth": { "enabled": true, "type": "curvedCW", "roundness": 0.15 },
        "shadow": false
      },
      "interaction": {
        "hover": true,
        "tooltipDelay": 60,
        "dragNodes": false,
        "zoomView": false
      }
    }
    """)

    # ── Left column: income group nodes ──────────────────────────────────────
    # Space them evenly across the canvas height
    n_income = len(selected_inccats)
    income_keys_sorted = sorted(selected_inccats)

    # Canvas coordinate space in pyvis is roughly -500 to +500 vertically
    span      = min(900, n_income * 160)
    y_start   = -span / 2
    y_step    = span / max(n_income - 1, 1)

    total_by_group = (
        alloc_df[alloc_df["inccat"].isin(selected_inccats)]
        .groupby("inccat")["wmean_value"].sum().to_dict()
        if "wmean_value" in alloc_df.columns else {}
    )

    for idx, inccat in enumerate(income_keys_sorted):
        label  = INCOME_LABELS.get(inccat, str(inccat))
        total  = total_by_group.get(inccat, 0)
        y_pos  = y_start + idx * y_step if n_income > 1 else 0
        tip = (
            f"{label}\n"
            f"Avg total portfolio: {_fmt(total)}\n"
            f"Hover edges to see breakdown"
        )
        net.add_node(
            label,
            label=label,
            color={
                "background": INCOME_COLORS.get(inccat, "#555"),
                "border": "#ffffff",
                "highlight": {"background": "#ffffff", "border": "#ffffff"},
            },
            size=38,
            x=-420,
            y=int(y_pos),
            fixed={"x": True, "y": True},
            title=tip,
            shape="circle",
            borderWidth=3,
        )

    # ── Right column: asset category nodes ───────────────────────────────────
    # Collect which asset cats appear with sufficient weight across selected groups
    subset = alloc_df[alloc_df["inccat"].isin(selected_inccats)]
    asset_max_prop = subset.groupby("asset_cat")["proportion"].max()
    visible_assets = [a for a in ASSET_LABELS.keys()
                      if asset_max_prop.get(a, 0) >= min_proportion]

    n_assets  = len(visible_assets)
    span_a    = min(900, n_assets * 80)
    ya_start  = -span_a / 2
    ya_step   = span_a / max(n_assets - 1, 1)

    for idx, asset_key in enumerate(visible_assets):
        asset_label = ASSET_LABELS.get(asset_key, asset_key)
        y_pos       = ya_start + idx * ya_step if n_assets > 1 else 0
        tip = f"{asset_label}\nHover edges to see allocation by group"
        net.add_node(
            asset_label,
            label=asset_label,
            color={
                "background": ASSET_COLORS.get(asset_key, "#555"),
                "border": "#ffffff",
                "highlight": {"background": "#ffffff", "border": "#ffffff"},
            },
            size=26,
            x=420,
            y=int(y_pos),
            fixed={"x": True, "y": True},
            title=tip,
            shape="circle",
            borderWidth=2,
        )

    # ── Edges ─────────────────────────────────────────────────────────────────
    for inccat in income_keys_sorted:
        income_label = INCOME_LABELS.get(inccat, str(inccat))
        grp = subset[subset["inccat"] == inccat].sort_values("proportion", ascending=False)
        grp_total = total_by_group.get(inccat, 1)

        # Rank edges for this group
        rank_map = {row["asset_cat"]: i + 1 for i, (_, row) in enumerate(grp.iterrows())}

        for _, row in grp.iterrows():
            if row["proportion"] < min_proportion:
                continue
            asset_key   = row["asset_cat"]
            asset_label = ASSET_LABELS.get(asset_key, asset_key)
            if asset_label not in [n for n in net.get_nodes()]:
                continue

            wm   = row.get("wmean_value", 0)
            rank = rank_map.get(asset_key, 99)
            rank_suffix = {1: "st", 2: "nd", 3: "rd"}.get(rank, "th")

            tip = (
                f"{income_label} → {asset_label}\n"
                f"Portfolio share: {row['proportion']*100:.1f}%\n"
                f"Avg household amount: {_fmt(wm)}\n"
                f"Ranked {rank}{rank_suffix} largest asset for this group"
            )
            edge_width = max(2, row["proportion"] * 32)

            # Use the income group color for the edge
            base_color = INCOME_COLORS.get(inccat, "#aaa")
            net.add_edge(
                income_label, asset_label,
                width=edge_width,
                title=tip,
                color={"color": base_color, "opacity": 0.65,
                       "highlight": "#ffffff"},
            )

    # ── Embed ─────────────────────────────────────────────────────────────────
    with tempfile.NamedTemporaryFile(delete=False, suffix=".html", mode="w") as f:
        tmp = f.name
    net.save_graph(tmp)
    with open(tmp) as f:
        html = f.read()
    os.unlink(tmp)

    # Inject custom CSS to clean up the pyvis canvas
    style = """
    <style>
      body { margin: 0; background: #0e1117; }
      #mynetwork {
        border: 1px solid #1f2937 !important;
        border-radius: 12px !important;
        background: #0e1117 !important;
      }
      div.vis-tooltip {
        background: #1f2937 !important;
        color: white !important;
        border: 1px solid #374151 !important;
        border-radius: 8px !important;
        padding: 8px 12px !important;
        font-size: 13px !important;
        line-height: 1.6 !important;
        max-width: 260px !important;
      }
    </style>
    """
    html = html.replace("</head>", style + "</head>")

    # Legend strip injected above the canvas
    legend_items = "".join(
        f'<span style="display:inline-flex;align-items:center;gap:5px;margin:0 10px 6px 0">'
        f'<span style="width:14px;height:14px;border-radius:50%;background:{INCOME_COLORS.get(k,"#888")};border:2px solid #fff;flex-shrink:0"></span>'
        f'<span style="font-size:12px;color:#ccc">{INCOME_LABELS.get(k,str(k))}</span></span>'
        for k in income_keys_sorted
    )
    legend = (
        f'<div style="padding:8px 12px 4px;font-family:sans-serif;background:#0e1117;'
        f'border-bottom:1px solid #1f2937;flex-wrap:wrap;display:flex;align-items:center">'
        f'<span style="font-size:12px;color:#6b7280;margin-right:12px">Income groups →</span>'
        f'{legend_items}</div>'
    )
    html = html.replace("<body>", "<body>" + legend)

    components.html(html, height=HEIGHT + 56, scrolling=False)
