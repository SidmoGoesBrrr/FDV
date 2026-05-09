# Financial Data Visualization Dashboard

Interactive Streamlit dashboard exploring the **Survey of Consumer Finances (SCF) 2022** — a Federal Reserve survey of ~4,600 U.S. households.

Built by Nandini Goswami, Chaewon Jung, Nysa Maru, and Hailey Chin.

## Questions answered

- Where do different income/age/education classes put their money?
- How much financial risk do different groups take?
- How does portfolio composition differ across demographic groups?

## Views

| View | Description |
|---|---|
| 🕸️ Network | Bipartite graph — income groups → asset categories, edge thickness = portfolio share |
| 🎬 Flow | Animated dots showing where a group's money flows across asset categories |
| ⚠️ Risk Profile | Stacked bar of risky/moderate/safe assets + self-reported risk appetite |
| 🗂️ Portfolio Breakdown | Treemap and stacked bar of full asset allocation |
| ❓ Q&A | Auto-answered data questions with charts |

All views switch between **Income Class**, **Age Group**, and **Education Level** groupings via the sidebar.

## Setup

### 1. Get the raw data

Download `SCFP2022.csv` from the Federal Reserve:
> https://www.federalreserve.gov/econres/scfindex.htm

Place it in the project root directory.

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Preprocess the data

```bash
python data/preprocess.py
```

This generates small processed CSVs in `data/processed/` (already included for convenience).

### 4. Run the dashboard

```bash
streamlit run app.py
```

Open http://localhost:8501 in your browser.

## Data

**Survey of Consumer Finances 2022** — Federal Reserve Board  
4,595 households, survey-weighted means used throughout.  
Raw data not included in this repo (21 MB). Processed CSVs are included.

## Tech stack

- [Streamlit](https://streamlit.io) — dashboard framework
- [Plotly](https://plotly.com/python/) — interactive charts and animations
- [pyvis](https://pyvis.readthedocs.io) — network graph
- [pandas](https://pandas.pydata.org) / [numpy](https://numpy.org) — data processing
