import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from config.constants import INCOME_LABELS, INCOME_COLORS, ASSET_LABELS, ASSET_COLORS


def _fmt(v: float) -> str:
    if v >= 1_000_000: return f"${v/1_000_000:.2f}M"
    if v >= 1_000:     return f"${v/1_000:.0f}K"
    return f"${v:.0f}"


def render_treemap(
    alloc_df: pd.DataFrame,
    inccat: int,
    group_labels: dict = None,
) -> go.Figure:
    lbl_map = group_labels if group_labels is not None else INCOME_LABELS
    subset = alloc_df[alloc_df["inccat"] == inccat].copy().sort_values("proportion", ascending=False)
    subset["label"]    = subset["asset_cat"].map(ASSET_LABELS)
    subset["pct"]      = (subset["proportion"] * 100).round(1)
    subset["amt_fmt"]  = subset["wmean_value"].apply(_fmt) if "wmean_value" in subset.columns else "N/A"
    # Rank within this group
    subset["rank"]     = range(1, len(subset) + 1)

    fig = px.treemap(
        subset,
        path=["label"],
        values="proportion",
        color="label",
        color_discrete_map={row["label"]: ASSET_COLORS[row["asset_cat"]]
                            for _, row in subset.iterrows()},
        custom_data=["pct", "amt_fmt", "rank"],
    )
    fig.update_traces(
        texttemplate="<b>%{label}</b><br>%{customdata[0]:.1f}%",
        hovertemplate=(
            "<b>%{label}</b><br>"
            "Portfolio share: <b>%{customdata[0]:.1f}%</b><br>"
            "Avg household amount: <b>%{customdata[1]}</b><br>"
            "Ranked #%{customdata[2]} largest asset for this group"
            "<extra></extra>"
        ),
        textfont=dict(size=14),
    )
    group_name = lbl_map.get(inccat, str(inccat))
    total = subset["wmean_value"].sum() if "wmean_value" in subset.columns else 0
    fig.update_layout(
        title=dict(
            text=f"Portfolio Breakdown — {group_name}  (avg total: {_fmt(total)})",
            font=dict(size=18),
        ),
        paper_bgcolor="#0e1117",
        font=dict(color="white"),
        height=460,
        margin=dict(t=70, b=10, l=10, r=10),
    )
    return fig


def render_stacked_bar_all(
    alloc_df: pd.DataFrame,
    group_labels: dict = None,
    title: str = "Asset Allocation Across All Groups",
) -> go.Figure:
    lbl_map = group_labels if group_labels is not None else INCOME_LABELS
    has_amt = "wmean_value" in alloc_df.columns

    pivot_pct = alloc_df.pivot_table(
        index="inccat", columns="asset_cat", values="proportion", aggfunc="sum"
    ).fillna(0)
    pivot_amt = alloc_df.pivot_table(
        index="inccat", columns="asset_cat", values="wmean_value", aggfunc="sum"
    ).fillna(0) if has_amt else None

    x_labels = [lbl_map.get(i, str(i)) for i in pivot_pct.index]

    fig = go.Figure()
    for col in pivot_pct.columns:
        asset_name = ASSET_LABELS.get(col, col)
        pct_vals   = (pivot_pct[col] * 100).round(1)
        amt_vals   = pivot_amt[col].apply(_fmt) if has_amt else ["N/A"] * len(pivot_pct)

        fig.add_trace(go.Bar(
            name=asset_name,
            x=x_labels,
            y=pct_vals,
            customdata=list(zip(amt_vals, pct_vals)),
            marker_color=ASSET_COLORS.get(col, "#888"),
            hovertemplate=(
                f"<b>%{{x}} — {asset_name}</b><br>"
                "Share of portfolio: <b>%{customdata[1]:.1f}%</b><br>"
                "Avg household amount: <b>%{customdata[0]}</b>"
                "<extra></extra>"
            ),
        ))

    fig.update_layout(
        barmode="stack",
        title=dict(text=title, font=dict(size=18)),
        yaxis_title="% of Portfolio",
        plot_bgcolor="#0e1117",
        paper_bgcolor="#0e1117",
        font=dict(color="white"),
        legend=dict(orientation="h", yanchor="top", y=-0.2, xanchor="center", x=0.5),
        height=500,
        margin=dict(t=60, b=160),
    )
    fig.update_yaxes(range=[0, 100], gridcolor="#1f2937", ticksuffix="%")
    fig.update_xaxes(showgrid=False)
    return fig
