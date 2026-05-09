import plotly.graph_objects as go
import pandas as pd
from config.constants import INCOME_LABELS, RISK_COLORS, INCOME_COLORS
from config.constants import RISKY_CATS, SAFE_CATS, MODERATE_CATS, ASSET_LABELS


def _fmt(v: float) -> str:
    if v >= 1_000_000: return f"${v/1_000_000:.2f}M"
    if v >= 1_000:     return f"${v/1_000:.0f}K"
    return f"${v:.0f}"


_RISKY_NAMES    = " · ".join(ASSET_LABELS.get(c, c) for c in RISKY_CATS)
_SAFE_NAMES     = " · ".join(ASSET_LABELS.get(c, c) for c in SAFE_CATS)
_MODERATE_NAMES = " · ".join(ASSET_LABELS.get(c, c) for c in MODERATE_CATS)


def render_risk_chart(
    risk_df: pd.DataFrame,
    selected_keys: list,
    group_labels: dict = None,
    group_colors: dict = None,
    alloc_df: pd.DataFrame = None,   # optional — unlocks dollar amounts
) -> go.Figure:
    lbl_map = group_labels if group_labels is not None else INCOME_LABELS
    subset  = risk_df[risk_df["inccat"].isin(selected_keys)].sort_values("inccat")
    x_labels = [lbl_map.get(i, str(i)) for i in subset["inccat"]]

    # Compute dollar amounts per risk tier if alloc_df provided
    def _tier_amt(inccat, cats):
        if alloc_df is None:
            return "N/A"
        rows = alloc_df[(alloc_df["inccat"] == inccat) & (alloc_df["asset_cat"].isin(cats))]
        return _fmt(rows["wmean_value"].sum()) if "wmean_value" in rows.columns else "N/A"

    risky_amts    = [_tier_amt(k, RISKY_CATS)    for k in subset["inccat"]]
    safe_amts     = [_tier_amt(k, SAFE_CATS)      for k in subset["inccat"]]
    moderate_amts = [_tier_amt(k, MODERATE_CATS)  for k in subset["inccat"]]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Risky Assets",
        x=x_labels,
        y=(subset["risky_pct"] * 100).round(1),
        customdata=list(zip(risky_amts, [_RISKY_NAMES]*len(subset))),
        marker_color=RISK_COLORS["Risky"],
        hovertemplate=(
            "<b>%{x} — Risky Assets</b><br>"
            "Share of portfolio: <b>%{y:.1f}%</b><br>"
            "Avg amount: <b>%{customdata[0]}</b><br>"
            "<i>Includes: %{customdata[1]}</i>"
            "<extra></extra>"
        ),
    ))
    fig.add_trace(go.Bar(
        name="Moderate Assets",
        x=x_labels,
        y=(subset["moderate_pct"] * 100).round(1),
        customdata=list(zip(moderate_amts, [_MODERATE_NAMES]*len(subset))),
        marker_color=RISK_COLORS["Moderate"],
        hovertemplate=(
            "<b>%{x} — Moderate Assets</b><br>"
            "Share of portfolio: <b>%{y:.1f}%</b><br>"
            "Avg amount: <b>%{customdata[0]}</b><br>"
            "<i>Includes: %{customdata[1]}</i>"
            "<extra></extra>"
        ),
    ))
    fig.add_trace(go.Bar(
        name="Safe Assets",
        x=x_labels,
        y=(subset["safe_pct"] * 100).round(1),
        customdata=list(zip(safe_amts, [_SAFE_NAMES]*len(subset))),
        marker_color=RISK_COLORS["Safe"],
        hovertemplate=(
            "<b>%{x} — Safe Assets</b><br>"
            "Share of portfolio: <b>%{y:.1f}%</b><br>"
            "Avg amount: <b>%{customdata[0]}</b><br>"
            "<i>Includes: %{customdata[1]}</i>"
            "<extra></extra>"
        ),
    ))
    fig.update_layout(
        barmode="stack",
        title=dict(text="Asset Risk Profile", font=dict(size=18)),
        yaxis_title="% of Total Assets",
        plot_bgcolor="#0e1117", paper_bgcolor="#0e1117",
        font=dict(color="white"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        height=420, margin=dict(t=80, b=60),
    )
    fig.update_yaxes(range=[0, 100], gridcolor="#1f2937", ticksuffix="%")
    fig.update_xaxes(showgrid=False)
    return fig


def render_risk_willingness(
    risk_df: pd.DataFrame,
    group_labels: dict = None,
    group_colors: dict = None,
) -> go.Figure:
    lbl_map = group_labels if group_labels is not None else INCOME_LABELS
    clr_map = group_colors if group_colors is not None else INCOME_COLORS
    df      = risk_df.sort_values("inccat")
    x_labels   = [lbl_map.get(i, str(i)) for i in df["inccat"]]
    bar_colors = [clr_map.get(i, "#888")  for i in df["inccat"]]
    nw_fmts    = [_fmt(v) for v in df["avg_networth"]]

    fig = go.Figure(go.Bar(
        x=x_labels,
        y=(df["pct_take_risk"] * 100).round(1),
        customdata=list(zip(nw_fmts, (df["pct_take_risk"] * 100).round(1))),
        marker_color=bar_colors,
        hovertemplate=(
            "<b>%{x}</b><br>"
            "Willing to take above-avg risk: <b>%{y:.1f}%</b><br>"
            "Avg net worth: <b>%{customdata[0]}</b>"
            "<extra></extra>"
        ),
    ))
    fig.update_layout(
        title=dict(text="% Willing to Take Above-Average Financial Risk", font=dict(size=16)),
        yaxis_title="% of households",
        plot_bgcolor="#0e1117", paper_bgcolor="#0e1117",
        font=dict(color="white"), height=350, margin=dict(t=60, b=60), showlegend=False,
    )
    fig.update_yaxes(gridcolor="#1f2937", ticksuffix="%")
    fig.update_xaxes(showgrid=False)
    return fig
