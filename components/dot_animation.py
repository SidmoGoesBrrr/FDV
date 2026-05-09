"""
Dot animation: shows where a group's money flows.
N dots fan out from center to asset-category columns, density proportional to portfolio share.
Loops continuously: fan-out → drift → gather → repeat.
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit.components.v1 as components
from config.constants import ASSET_LABELS, ASSET_COLORS, INCOME_LABELS, INCOME_COLORS

N_DOTS    = 200   # total dots representing the portfolio
N_FANOUT  = 40
N_DRIFT   = 25
N_GATHER  = 28
DOT_SIZE  = 6

# Asset column positions (left to right)
ASSET_COLS_ORDERED = [
    "cat_home", "cat_liquid", "cat_retirement", "cat_stocks",
    "cat_business", "cat_other_re", "cat_insurance",
    "cat_vehicles", "cat_bonds", "cat_other",
]
N_COLS = len(ASSET_COLS_ORDERED)
COL_X  = {col: (i + 0.5) / N_COLS for i, col in enumerate(ASSET_COLS_ORDERED)}


def _fmt(v: float) -> str:
    if v >= 1_000_000: return f"${v/1_000_000:.2f}M"
    if v >= 1_000:     return f"${v/1_000:.0f}K"
    return f"${v:.0f}"


def _ease(t: float) -> float:
    if t < 0.5: return 4 * t * t * t
    return 1 - (-2 * t + 2) ** 3 / 2


def _assign_positions(dot_df: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Assign final x, y for each dot based on which asset column it belongs to."""
    dot_df = dot_df.copy()
    dot_df["x_final"] = 0.0
    dot_df["y_final"] = 0.0
    for col in ASSET_COLS_ORDERED:
        mask = dot_df["asset_col"] == col
        n = mask.sum()
        if n == 0:
            continue
        x_center = COL_X[col]
        y_vals   = np.linspace(0.10, 0.88, n)
        x_jitter = rng.uniform(-0.025, 0.025, n)
        dot_df.loc[mask, "x_final"] = x_center + x_jitter
        dot_df.loc[mask, "y_final"] = y_vals
    return dot_df


def _build_dots(alloc_row_dict: dict) -> pd.DataFrame:
    """
    Create N_DOTS rows, distributed across asset columns by portfolio proportion.
    alloc_row_dict: {asset_cat → {'proportion': float, 'wmean_value': float}}
    """
    rows = []
    remaining = N_DOTS
    items = [(c, alloc_row_dict.get(c, {})) for c in ASSET_COLS_ORDERED]
    for i, (col, info) in enumerate(items):
        prop = info.get("proportion", 0)
        wm   = info.get("wmean_value", 0)
        n    = round(prop * N_DOTS) if i < len(items) - 1 else remaining
        n    = max(0, min(n, remaining))
        for _ in range(n):
            rows.append({
                "asset_col":   col,
                "asset_label": ASSET_LABELS.get(col, col),
                "proportion":  prop,
                "wmean_value": wm,
                "color":       ASSET_COLORS.get(col, "#888"),
            })
        remaining -= n
    return pd.DataFrame(rows)


def render_dot_animation(
    alloc_df: pd.DataFrame,
    selected_key: int,
    group_labels: dict = None,
    group_colors: dict = None,
) -> None:
    """
    Render continuously looping dot animation showing asset allocation.
    alloc_df must have columns: inccat, asset_cat, proportion, wmean_value
    """
    lbl = group_labels if group_labels is not None else INCOME_LABELS
    clr = group_colors if group_colors is not None else INCOME_COLORS

    group_name  = lbl.get(selected_key, str(selected_key))
    group_color = clr.get(selected_key, "#2a9d8f")

    grp = alloc_df[alloc_df["inccat"] == selected_key]
    if grp.empty:
        components.html("<p style='color:white'>No data for selected group.</p>", height=100)
        return

    alloc_map = {
        row["asset_cat"]: {
            "proportion": row["proportion"],
            "wmean_value": row.get("wmean_value", 0),
        }
        for _, row in grp.iterrows()
    }

    rng    = np.random.default_rng(42)
    dot_df = _build_dots(alloc_map)
    dot_df = _assign_positions(dot_df, rng)
    dot_df["x_start"] = 0.5
    dot_df["y_start"] = 0.5

    # Per-dot hover
    hover_tpl = (
        "<b>%{customdata[0]}</b><br>"
        "Portfolio share: <b>%{customdata[1]:.1f}%</b><br>"
        "Avg household amount: <b>%{customdata[2]}</b>"
        "<extra></extra>"
    )
    customdata = [
        [r["asset_label"], r["proportion"] * 100, _fmt(r["wmean_value"])]
        for _, r in dot_df.iterrows()
    ]

    # Per-dot gentle drift
    rng2      = np.random.default_rng(7)
    drift_amp = 0.011
    phase     = rng2.uniform(0, 2 * np.pi, len(dot_df))
    freq      = rng2.uniform(0.8, 1.4, len(dot_df))

    dot_colors = dot_df["color"].tolist()

    frames = []

    # Phase 1: fan-out from center
    for i in range(N_FANOUT + 1):
        t  = _ease(i / N_FANOUT)
        x  = (dot_df["x_start"] + t * (dot_df["x_final"] - dot_df["x_start"])).values
        y  = (dot_df["y_start"] + t * (dot_df["y_final"] - dot_df["y_start"])).values
        frames.append(go.Frame(name=f"out_{i}", data=[go.Scatter(
            x=x, y=y, mode="markers", customdata=customdata,
            hovertemplate=hover_tpl,
            marker=dict(color=dot_colors, size=DOT_SIZE, opacity=0.88,
                        line=dict(color="rgba(255,255,255,0.3)", width=0.5)),
        )]))

    # Phase 2: gentle drift at final positions
    for i in range(N_DRIFT):
        angle = 2 * np.pi * i / N_DRIFT
        x = dot_df["x_final"].values + drift_amp * np.sin(freq * angle + phase)
        y = dot_df["y_final"].values + drift_amp * 0.6 * np.cos(freq * angle + phase + 1.2)
        frames.append(go.Frame(name=f"drift_{i}", data=[go.Scatter(
            x=x, y=y, mode="markers", customdata=customdata,
            hovertemplate=hover_tpl,
            marker=dict(color=dot_colors, size=DOT_SIZE, opacity=0.88,
                        line=dict(color="rgba(255,255,255,0.3)", width=0.5)),
        )]))

    # Phase 3: gather back to center
    for i in range(N_GATHER + 1):
        t  = _ease(i / N_GATHER)
        x  = (dot_df["x_final"] + t * (dot_df["x_start"] - dot_df["x_final"])).values
        y  = (dot_df["y_final"] + t * (dot_df["y_start"] - dot_df["y_final"])).values
        frames.append(go.Frame(name=f"in_{i}", data=[go.Scatter(
            x=x, y=y, mode="markers", customdata=customdata,
            hovertemplate=hover_tpl,
            marker=dict(color=dot_colors, size=DOT_SIZE, opacity=0.88,
                        line=dict(color="rgba(255,255,255,0.3)", width=0.5)),
        )]))

    # Column label annotations
    annotations = []
    for col in ASSET_COLS_ORDERED:
        prop = alloc_map.get(col, {}).get("proportion", 0)
        amt  = alloc_map.get(col, {}).get("wmean_value", 0)
        short_label = ASSET_LABELS.get(col, col).replace(" & ", "<br>& ")
        annotations.append(dict(
            x=COL_X[col], y=1.01,
            text=f"<b>{short_label}</b><br>{prop*100:.1f}%",
            xref="x", yref="paper", showarrow=False,
            font=dict(size=10, color="#ccc"), align="center",
        ))

    # Vertical dividers
    xs = sorted(COL_X.values())
    vlines = []
    for i in range(len(xs) - 1):
        vlines.append(dict(
            type="line", x0=(xs[i]+xs[i+1])/2, x1=(xs[i]+xs[i+1])/2,
            y0=0, y1=1, xref="x", yref="paper",
            line=dict(color="#1f2937", width=1),
        ))

    # Color legend patches via filled rectangles at top of each column
    total_portfolio = sum(v.get("wmean_value", 0) for v in alloc_map.values())

    fig = go.Figure(
        data=frames[0].data,
        frames=frames,
        layout=go.Layout(
            title=dict(
                text=(
                    f"Where does <span style='color:{group_color}'>{group_name}</span>"
                    f" household money flow?  "
                    f"<span style='font-size:0.85em;color:#aaa'>"
                    f"Avg portfolio: {_fmt(total_portfolio)}</span>"
                ),
                font=dict(size=16), x=0.5, xanchor="center",
            ),
            xaxis=dict(range=[-0.01, 1.01], showticklabels=False, showgrid=False, zeroline=False),
            yaxis=dict(range=[0.02, 0.98],  showticklabels=False, showgrid=False, zeroline=False),
            plot_bgcolor="#0e1117", paper_bgcolor="#0e1117",
            font=dict(color="white"), height=520,
            showlegend=False,
            annotations=annotations,
            shapes=vlines,
            margin=dict(t=100, b=20, l=20, r=20),
            updatemenus=[dict(
                type="buttons", showactive=False, y=1.18, x=0.5, xanchor="center",
                buttons=[dict(
                    label="⏸  Pause", method="animate",
                    args=[[None], {"frame": {"duration": 0, "redraw": False},
                                   "mode": "immediate", "transition": {"duration": 0}}],
                )],
                bgcolor="#1f2937", font=dict(color="white"), bordercolor="#374151",
            )],
        ),
    )

    html = fig.to_html(include_plotlyjs="cdn", full_html=True)
    loop_js = """
<script>
(function waitForPlotly() {
  var el = document.querySelector('.plotly-graph-div');
  if (!el) { setTimeout(waitForPlotly, 100); return; }
  function play() {
    Plotly.animate(el, null, {
      frame: { duration: 45, redraw: true },
      transition: { duration: 30, easing: 'cubic-in-out' },
      mode: 'afterall'
    }).then(play);
  }
  play();
})();
</script>
"""
    html = html.replace("</body>", loop_js + "</body>")
    components.html(html, height=560, scrolling=False)
