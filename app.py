import streamlit as st
import pandas as pd
import os
import sys

from config.constants import (
    INCOME_LABELS, INCOME_COLORS, INCOME_BRACKET_LABELS, DIMENSION_CONFIG,
)
from components.network_graph       import render_network
from components.dot_animation       import render_dot_animation
from components.risk_chart          import render_risk_chart, render_risk_willingness
from components.portfolio_breakdown import render_treemap, render_stacked_bar_all

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Where Does the Money Go?",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
  .stApp { background-color: #0e1117; }
  .nyt-sentence {
    font-size: 1.2rem;
    font-family: Georgia, 'Times New Roman', serif;
    color: #e5e7eb;
    line-height: 2.6rem;
    display: inline;
  }
  .stSelectbox > label { display: none; }
  div[data-baseweb="select"] > div {
    background-color: #1f2937 !important;
    border: 1px solid #4b5563 !important;
    border-radius: 6px !important;
    color: white !important;
  }
  [data-testid="stMetricValue"] { color: #2a9d8f; font-size: 2rem; }
  [data-testid="stSidebar"] { background-color: #111827; }
  hr { border-color: #1f2937; }
</style>
""", unsafe_allow_html=True)

# ── Data loading ──────────────────────────────────────────────────────────────
DATA_DIR = os.path.join(os.path.dirname(__file__), "data", "processed")

DIMENSION_PREFIX = {
    "Income Class":    "income",
    "Age Group":       "age",
    "Education Level": "edu",
}
SAMPLE_COL = {
    "Income Class":    "inccat",
    "Age Group":       "agecl",
    "Education Level": "edcl",
}


@st.cache_data(show_spinner="Loading data…")
def load_dimension(prefix: str):
    alloc = pd.read_csv(os.path.join(DATA_DIR, f"asset_allocation_{prefix}.csv"))
    risk  = pd.read_csv(os.path.join(DATA_DIR, f"risk_profile_{prefix}.csv"))
    # Normalize column names so components always see "inccat"
    alloc = alloc.rename(columns={"group_key": "inccat", "group_label": "income_label"})
    risk  = risk.rename(columns={"group_key": "inccat", "group_label": "income_label"})
    return alloc, risk


@st.cache_data(show_spinner="Loading sample…")
def load_sample():
    return pd.read_csv(os.path.join(DATA_DIR, "raw_sample.csv"))


def data_ready() -> bool:
    for pfx in DIMENSION_PREFIX.values():
        for kind in ["asset_allocation", "risk_profile"]:
            if not os.path.exists(os.path.join(DATA_DIR, f"{kind}_{pfx}.csv")):
                return False
    return os.path.exists(os.path.join(DATA_DIR, "raw_sample.csv"))


def run_preprocessing(uploaded_bytes: bytes) -> None:
    import io
    sys.path.insert(0, os.path.dirname(__file__))
    from data.preprocess import (
        build_asset_cols, build_allocation, build_risk, build_raw_sample,
        DIMENSIONS,
    )

    os.makedirs(DATA_DIR, exist_ok=True)
    df = pd.read_csv(io.BytesIO(uploaded_bytes), low_memory=False)
    if "Y1" in df.columns:
        df = df[df["Y1"].astype(str).str.endswith("1")].copy()
    elif "YY1" in df.columns:
        df = df.drop_duplicates(subset="YY1", keep="first").copy()

    df = build_asset_cols(df)
    for group_col, label_dict, prefix in DIMENSIONS:
        build_allocation(df, group_col, label_dict, prefix, out_dir=DATA_DIR)
        build_risk(df, group_col, label_dict, prefix, out_dir=DATA_DIR)
    build_raw_sample(df, out_dir=DATA_DIR)


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("📊 FDV Dashboard")
    st.caption("Survey of Consumer Finances 2022")
    st.divider()

    view = st.radio(
        "Choose a view",
        ["🕸️  Network: Where Does Money Go?",
         "🎬  Flow: Wealth Journey",
         "⚠️  Risk Profile",
         "🗂️  Portfolio Breakdown",
         "❓  Questions & Answers"],
        index=0,
    )

    st.divider()
    st.markdown("**Group households by:**")
    dimension = st.radio(
        "Dimension",
        list(DIMENSION_PREFIX.keys()),
        index=0,
        label_visibility="collapsed",
    )
    st.divider()
    st.caption(
        "Data: Federal Reserve Survey of Consumer Finances 2022. "
        "All values use survey-weighted means."
    )

# ── Guard / Upload ────────────────────────────────────────────────────────────
if not data_ready():
    st.markdown("## 💰 Where Does the Money Go?")
    st.info(
        "**Processed data not found.** Upload the raw SCF 2022 CSV to generate it, "
        "or run `python data/preprocess.py` locally if you have the file on disk."
    )
    uploaded = st.file_uploader(
        "Upload **SCFP2022.csv** (download from federalreserve.gov/econres/scfindex.htm)",
        type=["csv"],
        help="21 MB file from the Federal Reserve. Not stored — processed CSVs are saved instead.",
    )
    if uploaded is not None:
        with st.spinner("Processing SCF data — this takes about 30 seconds…"):
            try:
                run_preprocessing(uploaded.read())
                st.cache_data.clear()
                st.success("Done! Reload the page to view the dashboard.")
                st.rerun()
            except Exception as e:
                st.error(f"Preprocessing failed: {e}")
    st.stop()

# ── Load dimension data ───────────────────────────────────────────────────────
prefix  = DIMENSION_PREFIX[dimension]
dim_cfg = DIMENSION_CONFIG[dimension]
grp_lbl = dim_cfg["labels"]     # {key: "Label string"}
grp_clr = dim_cfg["colors"]     # {key: "#hex"}
sublbls = dim_cfg.get("sublabels")
hint    = dim_cfg["hint"]

alloc_df, risk_df = load_dimension(prefix)
sample_df = load_sample()

all_keys = sorted(grp_lbl.keys())


def fmt(k: int) -> str:
    base = grp_lbl.get(k, str(k))
    return f"{base}  ({sublbls[k]})" if sublbls and k in sublbls else base


# Dimension badge
BADGE_COLOR = {"Income Class": "#2a9d8f", "Age Group": "#0096c7", "Education Level": "#e76f51"}
bc = BADGE_COLOR[dimension]
badge = (
    f'<span style="display:inline-block;padding:2px 10px;border-radius:12px;'
    f'font-size:0.78rem;font-weight:bold;background:{bc}22;'
    f'color:{bc};border:1px solid {bc};margin-left:6px">{dimension}</span>'
)


# ═══════════════════════════════════════════════════════════════════════════════
# VIEW 1 — Network Graph
# ═══════════════════════════════════════════════════════════════════════════════
if "Network" in view:
    st.markdown(f"## 🕸️ Where Does the Money Go? {badge}", unsafe_allow_html=True)
    st.markdown(
        f"Interactive network: **{hint}** groups → asset categories. "
        "Edge thickness = portfolio share. Drag nodes, hover edges for percentages."
    )
    st.divider()

    st.markdown(
        f'<p class="nyt-sentence">Show me how households in the following '
        f'<b>{dimension.lower()}</b> group(s) allocate their wealth:</p>',
        unsafe_allow_html=True,
    )
    c1, c2 = st.columns([4, 2])
    with c1:
        selected = st.multiselect(
            "Groups", all_keys, format_func=fmt,
            default=all_keys[:1] + all_keys[-1:],
            label_visibility="collapsed",
        )
    with c2:
        min_edge = st.slider("Min edge weight", 0.01, 0.15, 0.03, 0.01)

    if selected:
        render_network(alloc_df, selected, min_proportion=min_edge)
        with st.expander("📖 How to read this chart"):
            st.markdown(
                "- **Left nodes** = selected groups (color-coded)\n"
                "- **Right boxes** = asset categories\n"
                "- **Line thickness** = proportion of portfolio\n"
                "- Drag, zoom, hover for exact percentages"
            )
    else:
        st.info("Select at least one group above.")


# ═══════════════════════════════════════════════════════════════════════════════
# VIEW 2 — Dot Animation
# ═══════════════════════════════════════════════════════════════════════════════
elif "Flow" in view:
    st.markdown(f"## 🎬 Where Does the Money Flow? {badge}", unsafe_allow_html=True)
    st.markdown(
        "Each dot represents a share of the household portfolio. "
        "Dots fan out from center into asset category columns — column width reflects "
        "how much of the portfolio goes there. **Loops continuously.** "
        "Hover any dot for asset name, %, and dollar amount. Hit ⏸ to pause."
    )
    st.divider()

    st.markdown(
        f'<p class="nyt-sentence">Show me where <b>{dimension.lower()}</b> group</p>',
        unsafe_allow_html=True,
    )
    c1, c2 = st.columns([3, 4])
    with c1:
        selected_group = st.selectbox(
            "Group", all_keys, format_func=fmt,
            index=0, label_visibility="collapsed",
        )
    with c2:
        st.markdown(
            f'<span class="nyt-sentence">households put their money</span>',
            unsafe_allow_html=True,
        )

    render_dot_animation(
        alloc_df, selected_group,
        group_labels=grp_lbl, group_colors=grp_clr,
    )

    c = grp_clr.get(selected_group, "#2a9d8f")
    st.markdown(
        f"<div style='border-left:4px solid {c};padding-left:12px'>"
        f"<b style='color:{c}'>{fmt(selected_group)}</b> — "
        f"each column's dot density reflects portfolio share</div>",
        unsafe_allow_html=True,
    )


# ═══════════════════════════════════════════════════════════════════════════════
# VIEW 3 — Risk Profile
# ═══════════════════════════════════════════════════════════════════════════════
elif "Risk" in view:
    st.markdown(f"## ⚠️ Risk Profile by {dimension} {badge}", unsafe_allow_html=True)
    st.markdown(
        "**Risky** = stocks, business equity, non-primary real estate. "
        "**Safe** = savings, bonds, primary home. "
        "**Moderate** = retirement accounts, vehicles."
    )
    st.divider()

    selected = st.multiselect(
        f"Select {dimension.lower()} groups:", all_keys,
        format_func=fmt, default=all_keys,
    )

    if selected:
        fig_risk = render_risk_chart(risk_df, selected, group_labels=grp_lbl, group_colors=grp_clr, alloc_df=alloc_df)
        st.plotly_chart(fig_risk, use_container_width=True)

        with st.expander("📖 Asset risk classification"):
            c1, c2, c3 = st.columns(3)
            with c1:
                st.markdown("🔴 **Risky**\n- Stocks & Mutual Funds\n- Business Equity\n- Other Real Estate")
            with c2:
                st.markdown("🟡 **Moderate**\n- Retirement Accounts\n- Vehicles\n- Other")
            with c3:
                st.markdown("🟢 **Safe**\n- Liquid Savings\n- Bonds\n- Life Insurance\n- Primary Home")

        st.divider()
        st.markdown("#### Self-reported willingness to take financial risk")
        fig_will = render_risk_willingness(risk_df, group_labels=grp_lbl, group_colors=grp_clr)
        st.plotly_chart(fig_will, use_container_width=True)
        st.caption("SCF question: willing to take above-average or substantial financial risk?")

        st.divider()
        st.markdown("#### Average Net Worth")
        subset = risk_df[risk_df["inccat"].isin(selected)].sort_values("inccat")
        cols = st.columns(len(selected))
        for col, (_, row) in zip(cols, subset.iterrows()):
            with col:
                nw = row["avg_networth"]
                lbl = f"${nw/1_000_000:.2f}M" if nw >= 1_000_000 else f"${nw/1_000:.0f}K"
                st.metric(grp_lbl.get(int(row["inccat"]), str(row["inccat"])), lbl)
    else:
        st.info("Select at least one group above.")


# ═══════════════════════════════════════════════════════════════════════════════
# VIEW 4 — Portfolio Breakdown
# ═══════════════════════════════════════════════════════════════════════════════
elif "Portfolio" in view:
    st.markdown(f"## 🗂️ Portfolio Breakdown by {dimension} {badge}", unsafe_allow_html=True)
    st.divider()

    tab1, tab2 = st.tabs(["Single Group — Treemap", "All Groups — Stacked Bar"])

    with tab1:
        c1, _ = st.columns([2, 5])
        with c1:
            sel = st.selectbox("Group", all_keys, format_func=fmt, index=0)
        fig_tree = render_treemap(alloc_df, sel, group_labels=grp_lbl)
        st.plotly_chart(fig_tree, use_container_width=True)
        st.caption("Tile size = share of total portfolio. Hover for exact %.")

    with tab2:
        fig_bar = render_stacked_bar_all(
            alloc_df,
            group_labels=grp_lbl,
            title=f"Asset Allocation — All {dimension} Groups",
        )
        st.plotly_chart(fig_bar, use_container_width=True)
        st.caption("Each bar sums to 100%.")


# ═══════════════════════════════════════════════════════════════════════════════
# VIEW 5 — Auto-Answer Questions
# ═══════════════════════════════════════════════════════════════════════════════
elif "Questions" in view:
    st.markdown(f"## ❓ Questions & Answers {badge}", unsafe_allow_html=True)
    st.markdown(
        f"Data-driven answers about **{hint.lower()}** groups — computed directly from "
        "the 2022 Survey of Consumer Finances. Click any question to reveal the answer."
    )
    st.divider()

    from config.constants import ASSET_LABELS, RISKY_CATS, SAFE_CATS
    import plotly.graph_objects as go

    def _fmt(v):
        if v >= 1_000_000: return f"${v/1_000_000:.2f}M"
        if v >= 1_000:     return f"${v/1_000:.0f}K"
        return f"${v:.0f}"

    # Pre-compute answers from the loaded data
    alloc_sorted = alloc_df.sort_values(["inccat", "proportion"], ascending=[True, False])
    risk_sorted  = risk_df.sort_values("inccat")

    def top_asset(key):
        row = alloc_sorted[alloc_sorted["inccat"] == key].iloc[0]
        return ASSET_LABELS.get(row["asset_cat"], row["asset_cat"]), row["proportion"], row.get("wmean_value", 0)

    def total_portfolio(key):
        return alloc_df[alloc_df["inccat"] == key]["wmean_value"].sum() \
               if "wmean_value" in alloc_df.columns else 0

    def risk_row(key):
        r = risk_df[risk_df["inccat"] == key]
        return r.iloc[0] if len(r) else None

    # ── SECTION 1: Where does money go? ──────────────────────────────────────
    st.markdown("### 💰 Where Does the Money Go?")

    with st.expander("**Q: What is the #1 asset for each group?**"):
        rows = []
        for k in all_keys:
            asset, pct, amt = top_asset(k)
            rows.append({"Group": fmt(k), "Top Asset": asset,
                         "Portfolio Share": f"{pct*100:.1f}%", "Avg Amount": _fmt(amt)})
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    with st.expander("**Q: Which group holds the most wealth overall?**"):
        totals = [(k, total_portfolio(k)) for k in all_keys]
        totals.sort(key=lambda x: -x[1])
        winner_k, winner_v = totals[0]
        loser_k,  loser_v  = totals[-1]
        st.markdown(
            f"**{fmt(winner_k)}** has the highest average portfolio: **{_fmt(winner_v)}**  \n"
            f"**{fmt(loser_k)}** has the lowest: **{_fmt(loser_v)}**  \n"
            f"That's a **{winner_v/max(loser_v,1):.0f}× difference** between top and bottom."
        )
        fig = go.Figure(go.Bar(
            x=[fmt(k) for k, _ in totals],
            y=[v/1000 for _, v in totals],
            marker_color=[grp_clr.get(k, "#888") for k, _ in totals],
            hovertemplate="<b>%{x}</b><br>Avg portfolio: $%{y:.0f}K<extra></extra>",
        ))
        fig.update_layout(yaxis_title="Avg Portfolio ($K)", plot_bgcolor="#0e1117",
                          paper_bgcolor="#0e1117", font=dict(color="white"),
                          height=320, margin=dict(t=20, b=40), showlegend=False)
        fig.update_yaxes(gridcolor="#1f2937")
        st.plotly_chart(fig, use_container_width=True)

    with st.expander("**Q: How much do different groups put into stocks?**"):
        stock_rows = alloc_df[alloc_df["asset_cat"] == "cat_stocks"].sort_values("inccat")
        fig = go.Figure(go.Bar(
            x=[grp_lbl.get(k, str(k)) for k in stock_rows["inccat"]],
            y=(stock_rows["proportion"] * 100).round(1),
            customdata=stock_rows["wmean_value"].apply(_fmt) if "wmean_value" in stock_rows.columns else ["N/A"]*len(stock_rows),
            marker_color=[grp_clr.get(k, "#e63946") for k in stock_rows["inccat"]],
            hovertemplate="<b>%{x}</b><br>Stocks: <b>%{y:.1f}%</b> of portfolio<br>Avg: <b>%{customdata}</b><extra></extra>",
        ))
        fig.update_layout(yaxis_title="% of Portfolio in Stocks", plot_bgcolor="#0e1117",
                          paper_bgcolor="#0e1117", font=dict(color="white"),
                          height=320, margin=dict(t=20, b=40), showlegend=False)
        fig.update_yaxes(gridcolor="#1f2937", ticksuffix="%")
        st.plotly_chart(fig, use_container_width=True)
        best = stock_rows.sort_values("proportion", ascending=False).iloc[0]
        st.caption(f"**{grp_lbl.get(int(best['inccat']), '?')}** allocates the most to stocks "
                   f"({best['proportion']*100:.1f}% of portfolio).")

    with st.expander("**Q: What share goes into a primary home across groups?**"):
        home_rows = alloc_df[alloc_df["asset_cat"] == "cat_home"].sort_values("inccat")
        fig = go.Figure(go.Bar(
            x=[grp_lbl.get(k, str(k)) for k in home_rows["inccat"]],
            y=(home_rows["proportion"] * 100).round(1),
            customdata=home_rows["wmean_value"].apply(_fmt) if "wmean_value" in home_rows.columns else ["N/A"]*len(home_rows),
            marker_color=[grp_clr.get(k, "#f4a261") for k in home_rows["inccat"]],
            hovertemplate="<b>%{x}</b><br>Home equity: <b>%{y:.1f}%</b> of portfolio<br>Avg home value: <b>%{customdata}</b><extra></extra>",
        ))
        fig.update_layout(yaxis_title="% of Portfolio in Primary Home", plot_bgcolor="#0e1117",
                          paper_bgcolor="#0e1117", font=dict(color="white"),
                          height=320, margin=dict(t=20, b=40), showlegend=False)
        fig.update_yaxes(gridcolor="#1f2937", ticksuffix="%")
        st.plotly_chart(fig, use_container_width=True)

    with st.expander("**Q: How much goes into retirement accounts?**"):
        ret_rows = alloc_df[alloc_df["asset_cat"] == "cat_retirement"].sort_values("inccat")
        fig = go.Figure(go.Bar(
            x=[grp_lbl.get(k, str(k)) for k in ret_rows["inccat"]],
            y=(ret_rows["proportion"] * 100).round(1),
            customdata=ret_rows["wmean_value"].apply(_fmt) if "wmean_value" in ret_rows.columns else ["N/A"]*len(ret_rows),
            marker_color=[grp_clr.get(k, "#7b2d8b") for k in ret_rows["inccat"]],
            hovertemplate="<b>%{x}</b><br>Retirement accts: <b>%{y:.1f}%</b> of portfolio<br>Avg balance: <b>%{customdata}</b><extra></extra>",
        ))
        fig.update_layout(yaxis_title="% of Portfolio in Retirement Accounts", plot_bgcolor="#0e1117",
                          paper_bgcolor="#0e1117", font=dict(color="white"),
                          height=320, margin=dict(t=20, b=40), showlegend=False)
        fig.update_yaxes(gridcolor="#1f2937", ticksuffix="%")
        st.plotly_chart(fig, use_container_width=True)

    st.divider()
    # ── SECTION 2: Risk ───────────────────────────────────────────────────────
    st.markdown("### ⚠️ How Much Risk Do They Take?")

    with st.expander("**Q: Which group takes the most financial risk?**"):
        riskiest = risk_df.sort_values("risky_pct", ascending=False).iloc[0]
        safest   = risk_df.sort_values("risky_pct").iloc[0]
        st.markdown(
            f"**{grp_lbl.get(int(riskiest['inccat']), '?')}** puts the most into risky assets: "
            f"**{riskiest['risky_pct']*100:.1f}%** of their portfolio.  \n"
            f"**{grp_lbl.get(int(safest['inccat']), '?')}** is the most conservative: "
            f"only **{safest['risky_pct']*100:.1f}%** in risky assets."
        )

    with st.expander("**Q: Do richer/older/more-educated households take more risk?**"):
        corr_df = risk_df[["inccat", "risky_pct"]].copy()
        direction = "increase" if corr_df["risky_pct"].corr(corr_df["inccat"]) > 0 else "decrease"
        fig = go.Figure(go.Scatter(
            x=[grp_lbl.get(k, str(k)) for k in corr_df["inccat"]],
            y=(corr_df["risky_pct"] * 100).round(1),
            mode="lines+markers",
            line=dict(color="#e63946", width=3),
            marker=dict(size=10, color="#e63946"),
            hovertemplate="<b>%{x}</b><br>Risky assets: %{y:.1f}%<extra></extra>",
        ))
        fig.update_layout(yaxis_title="% in Risky Assets", plot_bgcolor="#0e1117",
                          paper_bgcolor="#0e1117", font=dict(color="white"),
                          height=300, margin=dict(t=20, b=40))
        fig.update_yaxes(gridcolor="#1f2937", ticksuffix="%")
        st.plotly_chart(fig, use_container_width=True)
        st.caption(f"Risk allocation tends to **{direction}** as {hint.lower()} increases.")

    with st.expander("**Q: Which group is most willing to take risk (self-reported)?**"):
        willing = risk_df.sort_values("pct_take_risk", ascending=False)
        top3 = willing.head(3)
        rows = [{"Group": grp_lbl.get(int(r["inccat"]), "?"),
                 "% Willing to Take Risk": f"{r['pct_take_risk']*100:.1f}%",
                 "Avg Net Worth": _fmt(r["avg_networth"])}
                for _, r in top3.iterrows()]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    with st.expander("**Q: How does net worth vary across groups?**"):
        nw_rows = risk_df.sort_values("avg_networth", ascending=False)
        fig = go.Figure(go.Bar(
            x=[grp_lbl.get(k, str(k)) for k in nw_rows["inccat"]],
            y=[v/1000 for v in nw_rows["avg_networth"]],
            marker_color=[grp_clr.get(k, "#888") for k in nw_rows["inccat"]],
            hovertemplate="<b>%{x}</b><br>Avg net worth: $%{y:.0f}K<extra></extra>",
        ))
        fig.update_layout(yaxis_title="Avg Net Worth ($K)", plot_bgcolor="#0e1117",
                          paper_bgcolor="#0e1117", font=dict(color="white"),
                          height=320, margin=dict(t=20, b=40), showlegend=False)
        fig.update_yaxes(gridcolor="#1f2937")
        st.plotly_chart(fig, use_container_width=True)

    st.divider()
    # ── SECTION 3: Comparisons ────────────────────────────────────────────────
    st.markdown("### 🔍 Cross-Group Comparisons")

    with st.expander("**Q: Which asset category is most unequally distributed across groups?**"):
        spread = alloc_df.groupby("asset_cat")["proportion"].agg(lambda x: x.max() - x.min())
        spread.index = [ASSET_LABELS.get(c, c) for c in spread.index]
        spread = spread.sort_values(ascending=False)
        fig = go.Figure(go.Bar(
            x=spread.index,
            y=(spread * 100).round(1),
            marker_color="#e63946",
            hovertemplate="<b>%{x}</b><br>Max spread across groups: %{y:.1f}pp<extra></extra>",
        ))
        fig.update_layout(yaxis_title="Max–Min spread (percentage points)", plot_bgcolor="#0e1117",
                          paper_bgcolor="#0e1117", font=dict(color="white"),
                          height=360, margin=dict(t=20, b=100), showlegend=False)
        fig.update_yaxes(gridcolor="#1f2937", ticksuffix="pp")
        fig.update_xaxes(tickangle=-35)
        st.plotly_chart(fig, use_container_width=True)
        st.caption(
            f"**{spread.index[0]}** has the biggest gap between groups "
            f"({spread.iloc[0]*100:.1f} percentage points) — "
            "meaning this asset is distributed most unequally."
        )

    with st.expander("**Q: Which group relies most on their home as an asset?**"):
        home_dep = alloc_df[alloc_df["asset_cat"] == "cat_home"].sort_values("proportion", ascending=False)
        top = home_dep.iloc[0]
        lbl = grp_lbl.get(int(top["inccat"]), "?")
        st.markdown(
            f"**{lbl}** is most dependent on their primary home, "
            f"which makes up **{top['proportion']*100:.1f}%** of their portfolio.  \n"
            "Home equity is often the only major asset for lower-wealth groups, "
            "making them more vulnerable to housing market swings."
        )

    with st.expander("**Q: Business equity — who owns it?**"):
        biz_rows = alloc_df[alloc_df["asset_cat"] == "cat_business"].sort_values("proportion", ascending=False)
        fig = go.Figure(go.Bar(
            x=[grp_lbl.get(k, str(k)) for k in biz_rows["inccat"]],
            y=(biz_rows["proportion"] * 100).round(1),
            customdata=biz_rows["wmean_value"].apply(_fmt) if "wmean_value" in biz_rows.columns else ["N/A"]*len(biz_rows),
            marker_color=[grp_clr.get(k, "#e76f51") for k in biz_rows["inccat"]],
            hovertemplate="<b>%{x}</b><br>Business equity: <b>%{y:.1f}%</b><br>Avg: <b>%{customdata}</b><extra></extra>",
        ))
        fig.update_layout(yaxis_title="% of Portfolio in Business Equity", plot_bgcolor="#0e1117",
                          paper_bgcolor="#0e1117", font=dict(color="white"),
                          height=320, margin=dict(t=20, b=40), showlegend=False)
        fig.update_yaxes(gridcolor="#1f2937", ticksuffix="%")
        st.plotly_chart(fig, use_container_width=True)

    with st.expander("**Q: How diversified is each group's portfolio?**"):
        # Diversification = 1 - sum(proportion²) — Herfindahl index inverted
        div_scores = []
        for k in all_keys:
            grp = alloc_df[alloc_df["inccat"] == k]["proportion"].values
            hhi = (grp ** 2).sum()
            div_scores.append({"Group": fmt(k), "Diversification Score": round(1 - hhi, 3),
                               "Interpretation": "More diversified" if 1-hhi > 0.85 else "Less diversified"})
        div_df = pd.DataFrame(div_scores).sort_values("Diversification Score", ascending=False)
        st.dataframe(div_df, use_container_width=True, hide_index=True)
        st.caption(
            "Score = 1 − Herfindahl index. 1.0 = perfectly even spread. "
            "Higher = wealth spread across more asset types."
        )
