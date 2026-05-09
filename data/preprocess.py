"""
Run this script once to generate processed CSVs from the raw SCF 2022 data.
Usage: python data/preprocess.py
Expects SCFP2022.csv in the project root.
"""

import sys
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_PATH = os.path.join(ROOT, "SCFP2022.csv")
OUT_DIR  = os.path.join(ROOT, "data", "processed")

os.makedirs(OUT_DIR, exist_ok=True)

sys.path.insert(0, ROOT)
from config.constants import (
    INCOME_LABELS, AGE_LABELS, EDU_LABELS,
    RISKY_CATS, SAFE_CATS, MODERATE_CATS,
)

# Each dimension: (SCF group column, label dict, output file prefix)
DIMENSIONS = [
    ("INCCAT", INCOME_LABELS, "income"),
    ("AGECL",  AGE_LABELS,    "age"),
    ("EDCL",   EDU_LABELS,    "edu"),
]


def load_raw():
    print("Loading raw SCF data...")
    df = pd.read_csv(RAW_PATH, low_memory=False)
    if "Y1" in df.columns:
        df = df[df["Y1"].astype(str).str.endswith("1")].copy()
    elif "YY1" in df.columns:
        df = df.drop_duplicates(subset="YY1", keep="first").copy()
    print(f"  {len(df):,} households after deduplication")
    return df


def build_asset_cols(df):
    extra = [c for c in ["OTHFIN"] if c in df.columns]
    df = df.copy()
    df["cat_liquid"]     = df[["LIQ", "CDS", "SAVBND"]].clip(lower=0).sum(axis=1)
    df["cat_stocks"]     = df[["STOCKS", "NMMF"]].clip(lower=0).sum(axis=1)
    df["cat_bonds"]      = df[["BOND"]].clip(lower=0).sum(axis=1)
    df["cat_retirement"] = df[["RETQLIQ"]].clip(lower=0).sum(axis=1)
    df["cat_insurance"]  = df[["CASHLI", "ANNUIT", "TRUSTS"]].clip(lower=0).sum(axis=1)
    df["cat_home"]       = df[["HOUSES"]].clip(lower=0).sum(axis=1)
    df["cat_other_re"]   = df[["ORESRE", "NNRESRE"]].clip(lower=0).sum(axis=1)
    df["cat_business"]   = df[["BUS"]].clip(lower=0).sum(axis=1)
    df["cat_vehicles"]   = df[["VEHIC"]].clip(lower=0).sum(axis=1)
    df["cat_other"]      = df[[c for c in ["OTHNFIN"] + extra if c in df.columns]].clip(lower=0).sum(axis=1)
    return df


ASSET_COLS = [
    "cat_liquid", "cat_stocks", "cat_bonds", "cat_retirement",
    "cat_insurance", "cat_home", "cat_other_re", "cat_business",
    "cat_vehicles", "cat_other",
]


def weighted_mean(values, weights):
    w = np.array(weights, dtype=float)
    v = np.array(values, dtype=float)
    total = w.sum()
    return float((v * w).sum() / total) if total > 0 else 0.0


def build_allocation(df, group_col, label_dict, prefix, out_dir=None):
    out_dir = out_dir or OUT_DIR
    fname = f"asset_allocation_{prefix}.csv"
    print(f"Building {fname}...")
    records = []
    for key, grp in df.groupby(group_col):
        wgt = grp["WGT"]
        wmeans = {col: weighted_mean(grp[col], wgt) for col in ASSET_COLS}
        total = sum(wmeans.values())
        for col, wm in wmeans.items():
            records.append({
                "group_key":   int(key),
                "group_label": label_dict.get(int(key), str(key)),
                "asset_cat":   col,
                "wmean_value": round(wm, 2),
                "proportion":  round(wm / total, 6) if total > 0 else 0.0,
            })
    out = pd.DataFrame(records)
    out.to_csv(os.path.join(out_dir, fname), index=False)
    print(f"  Saved {len(out)} rows")
    return out


def build_risk(df, group_col, label_dict, prefix, out_dir=None):
    out_dir = out_dir or OUT_DIR
    fname = f"risk_profile_{prefix}.csv"
    print(f"Building {fname}...")
    records = []
    for key, grp in df.groupby(group_col):
        wgt = grp["WGT"]
        risky    = weighted_mean(grp[RISKY_CATS].clip(lower=0).sum(axis=1), wgt)
        safe     = weighted_mean(grp[SAFE_CATS].clip(lower=0).sum(axis=1), wgt)
        moderate = weighted_mean(grp[MODERATE_CATS].clip(lower=0).sum(axis=1), wgt)
        total    = risky + safe + moderate
        pct_risk = weighted_mean(grp["YESFINRISK"], wgt) if "YESFINRISK" in grp else 0.0
        avg_nw   = weighted_mean(grp["NETWORTH"], wgt) if "NETWORTH" in grp else 0.0
        records.append({
            "group_key":     int(key),
            "group_label":   label_dict.get(int(key), str(key)),
            "risky_pct":     round(risky    / total, 6) if total > 0 else 0.0,
            "safe_pct":      round(safe     / total, 6) if total > 0 else 0.0,
            "moderate_pct":  round(moderate / total, 6) if total > 0 else 0.0,
            "pct_take_risk": round(pct_risk, 4),
            "avg_networth":  round(avg_nw, 2),
        })
    out = pd.DataFrame(records)
    out.to_csv(os.path.join(out_dir, fname), index=False)
    print(f"  Saved {len(out)} rows")
    return out


def build_raw_sample(df, n_per_group=100, out_dir=None):
    """One stratified sample covering all three dimensions simultaneously."""
    fname = "raw_sample.csv"
    print(f"Building {fname}...")
    id_col = "YY1" if "YY1" in df.columns else df.columns[0]
    extra_cols = [c for c in ["INCOME", "NETWORTH", "NWCAT"] if c in df.columns]

    pieces = []
    for inccat, grp in df.groupby("INCCAT"):
        n = min(n_per_group, len(grp))
        probs = grp["WGT"] / grp["WGT"].sum()
        sample = grp.sample(n=n, weights=probs, random_state=42)
        keep = [id_col, "INCCAT", "AGECL", "EDCL", "WGT"] + extra_cols
        pieces.append(sample[[c for c in keep if c in sample.columns]])

    out = pd.concat(pieces, ignore_index=True)
    out.columns = [c.lower() for c in out.columns]
    save_dir = out_dir or OUT_DIR
    out.to_csv(os.path.join(save_dir, fname), index=False)
    print(f"  Saved {len(out)} rows")
    return out


if __name__ == "__main__":
    if not os.path.exists(RAW_PATH):
        print(f"ERROR: Raw data not found at {RAW_PATH}")
        sys.exit(1)

    df = load_raw()
    df = build_asset_cols(df)

    for group_col, label_dict, prefix in DIMENSIONS:
        build_allocation(df, group_col, label_dict, prefix)
        build_risk(df, group_col, label_dict, prefix)

    build_raw_sample(df)
    print("\nDone! All processed files saved to data/processed/")
