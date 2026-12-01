#!/usr/bin/env python3
"""Join FDP pickup export + transition_map.csv → Excel before/after dashboard."""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
DEFAULT_RAW = ROOT / "pickup_performance_export.csv"
MAP = ROOT / "transition_map.csv"
OUT = ROOT / "ph_transition_pickup_dashboard.xlsx"

COUNT_COLS = [
    "shipment_count",
    "d0_shipments",
    "d1_shipments",
    "d2_shipments",
    "d3_shipments",
    "gt_d3_shipments",
    "not_picked_up",
]
PCT_COLS = [
    "d0_percent",
    "d1_percent",
    "d2_percent",
    "d3_percent",
    "gt_d3_percent",
    "not_picked_up_percent",
]
RAW_KEEP_COLS = {"pickup_city", "ph_name", "seller_id", "created_date", *COUNT_COLS}


def read_raw_csv(source) -> pd.DataFrame:
    """Read only the columns required for pickup aggregation."""
    return pd.read_csv(source, usecols=lambda c: c.lower() in RAW_KEEP_COLS)


def clean_raw(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns=str.lower)
    for c in ("ph_name", "seller_id"):
        if c in df.columns:
            df[c] = df[c].replace({"null": None, "NULL": None, "": None})
    df["created_date"] = pd.to_datetime(df["created_date"], errors="coerce").dt.normalize()
    for c in COUNT_COLS:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0).astype(int)
    df = df.dropna(subset=["seller_id", "created_date"])
    for c in ("pickup_city", "ph_name"):
        if c in df.columns:
            df[c] = df[c].astype("category")
    return df


def normalize_map(tm: pd.DataFrame) -> pd.DataFrame:
    need = {"city", "seller_id", "old_ph", "new_ph", "transition_date"}
    miss = need - set(tm.columns)
    if miss:
        raise ValueError(f"transition map missing columns: {sorted(miss)}")
    tm = tm.copy()
    if "wave" not in tm.columns:
        tm["wave"] = ""
    tm["transition_date"] = pd.to_datetime(tm["transition_date"], errors="coerce").dt.normalize()
    return tm.dropna(subset=["seller_id", "transition_date"])


def load_map(path: Path) -> pd.DataFrame:
    return normalize_map(pd.read_csv(path, dtype=str))


def infer_ph_transitions(
    raw: pd.DataFrame,
    *,
    min_prior_days: int = 3,
    min_post_days: int = 1,
    latest_per_seller: bool = True,
) -> pd.DataFrame:
    """Detect old_ph → new_ph switches from daily dominant ph_name in the export."""
    cols = ["city", "seller_id", "old_ph", "new_ph", "transition_date", "wave"]
    if raw.empty or "ph_name" not in raw.columns:
        return pd.DataFrame(columns=cols)
    need = {"pickup_city", "seller_id", "created_date", "ph_name", "shipment_count"}
    if need - set(raw.columns):
        return pd.DataFrame(columns=cols)

    base = raw.dropna(subset=["pickup_city", "seller_id", "created_date", "ph_name"]).copy()
    daily = (
        base.groupby(["pickup_city", "seller_id", "created_date", "ph_name"], as_index=False, observed=True)[
            "shipment_count"
        ].sum()
    )
    pick = daily.groupby(["pickup_city", "seller_id", "created_date"], sort=False, observed=True)[
        "shipment_count"
    ].idxmax()
    dom = (
        daily.loc[pick, ["pickup_city", "seller_id", "created_date", "ph_name"]]
        .rename(columns={"pickup_city": "city", "ph_name": "ph"})
        .sort_values(["city", "seller_id", "created_date"])
        .reset_index(drop=True)
    )
    if dom.empty:
        return pd.DataFrame(columns=cols)
    dom["city"] = dom["city"].astype(str)
    dom["ph"] = dom["ph"].astype(str)

    grp_csp = ["city", "seller_id", "ph"]
    cum_ph = dom.groupby(grp_csp, sort=False).cumcount()
    tot_ph = dom.groupby(grp_csp, sort=False)["ph"].transform("size")

    same_cs = (dom["city"] == dom["city"].shift(1)) & (dom["seller_id"] == dom["seller_id"].shift(1))
    prev_ph = dom["ph"].shift(1)
    n_prior = cum_ph.shift(1) + 1
    # Count days on new_ph strictly after D0 so single-day noise isn't flagged with an empty Post window.
    n_post = tot_ph - cum_ph - 1
    mask = same_cs & (dom["ph"] != prev_ph) & (n_prior >= min_prior_days) & (n_post >= min_post_days)
    if not mask.any():
        return pd.DataFrame(columns=cols)

    out = pd.DataFrame(
        {
            "city": dom.loc[mask, "city"],
            "seller_id": dom.loc[mask, "seller_id"],
            "old_ph": prev_ph.loc[mask],
            "new_ph": dom.loc[mask, "ph"],
            "transition_date": pd.to_datetime(dom.loc[mask, "created_date"], errors="coerce").dt.normalize(),
            "wave": "inferred",
        }
    )
    out = out.dropna(subset=["transition_date"]).sort_values(["city", "transition_date", "seller_id"])
    if latest_per_seller:
        out = out.drop_duplicates(subset=["city", "seller_id"], keep="last")
    return out.reset_index(drop=True)


def tag_pickup(raw: pd.DataFrame, tm: pd.DataFrame, window: int) -> pd.DataFrame:
    tagged = raw.merge(normalize_map(tm), on="seller_id", how="inner")
    tagged = tagged[tagged["pickup_city"].str.casefold() == tagged["city"].str.casefold()]
    tagged["period"] = bucket_period(tagged["created_date"], tagged["transition_date"], window)
    return tagged


def weighted_pct(g: pd.DataFrame, num_col: str, den_col: str = "shipment_count") -> float:
    den = g[den_col].sum()
    if den == 0:
        return 0.0
    return round(100.0 * g[num_col].sum() / den, 2)


def bucket_period(created: pd.Series, tdate: pd.Series, window: int) -> pd.Series:
    rel = (created - tdate).dt.days
    out = pd.Series("Out_of_window", index=created.index)
    out[(rel >= -window) & (rel <= -1)] = "Pre"
    out[rel == 0] = "Transition"
    out[(rel >= 1) & (rel <= window)] = "Post"
    return out


def add_pct_cols(df: pd.DataFrame) -> pd.DataFrame:
    """Attach volume-weighted percentage columns computed from COUNT_COLS."""
    den = df["shipment_count"].replace(0, pd.NA)
    for num, pct in zip(COUNT_COLS[1:], PCT_COLS):
        df[pct] = (100.0 * df[num] / den).fillna(0.0).round(2)
    df["d0_plus_d1_pct"] = (100.0 * (df["d0_shipments"] + df["d1_shipments"]) / den).fillna(0.0).round(2)
    return df


def agg_grouped(df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    """Group by group_cols, sum COUNT_COLS, and compute volume-weighted percentages."""
    if df.empty:
        return pd.DataFrame(columns=group_cols + COUNT_COLS + PCT_COLS + ["d0_plus_d1_pct"])
    g = df.groupby(group_cols, as_index=False, dropna=False, observed=True)[COUNT_COLS].sum()
    return add_pct_cols(g)


def agg_period(g: pd.DataFrame) -> pd.Series:
    row = {"shipment_count": int(g["shipment_count"].sum())}
    for c in COUNT_COLS[1:]:
        row[c] = int(g[c].sum())
    for num, pct in zip(COUNT_COLS[1:], PCT_COLS):
        row[pct] = weighted_pct(g, num)
    row["d0_plus_d1_pct"] = round(
        100.0 * (g["d0_shipments"].sum() + g["d1_shipments"].sum()) / max(g["shipment_count"].sum(), 1),
        2,
    )
    return pd.Series(row)


def pre_post_table(tagged: pd.DataFrame, keys: list[str], window: int) -> pd.DataFrame:
    use = tagged[tagged["period"].isin(["Pre", "Post"])]
    wide = agg_grouped(use, keys + ["period"])
    if wide.empty:
        return wide

    idx = keys

    def pivot_metric(metric: str) -> pd.DataFrame:
        p = wide.pivot_table(index=idx, columns="period", values=metric, aggfunc="first")
        return p.reindex(columns=["Pre", "Post"], fill_value=pd.NA).reset_index()

    out = pivot_metric("shipment_count").rename(
        columns={"Pre": "pre_shipment_count", "Post": "post_shipment_count"}
    )
    for metric, pre_c, post_c, delta_c in [
        ("d0_percent", "pre_d0_pct", "post_d0_pct", "delta_d0_pct"),
        ("d1_percent", "pre_d1_pct", "post_d1_pct", "delta_d1_pct"),
        ("d0_plus_d1_pct", "pre_d0d1_pct", "post_d0d1_pct", "delta_d0d1_pct"),
        ("gt_d3_percent", "pre_gt_d3_pct", "post_gt_d3_pct", "delta_gt_d3_pct"),
        ("not_picked_up_percent", "pre_not_picked_pct", "post_not_picked_pct", "delta_not_picked_pct"),
    ]:
        p = pivot_metric(metric).rename(columns={"Pre": pre_c, "Post": post_c})
        out = out.merge(p, on=idx, how="left")
        out[delta_c] = (out[post_c].fillna(0) - out[pre_c].fillna(0)).round(2)

    out["pre_window_days"] = window
    out["post_window_days"] = window
    return out


def seller_pre_post(tagged: pd.DataFrame, window: int) -> pd.DataFrame:
    keys = ["city", "seller_id", "old_ph", "new_ph", "transition_date", "wave"]
    out = pre_post_table(tagged, keys, window)
    if out.empty:
        return out
    return out.sort_values(["city", "delta_d0_pct"], ascending=[True, False])


def seller_pre_post_snapshots(tagged: pd.DataFrame, seller_id: str) -> tuple[pd.Series, pd.Series, pd.Series]:
    sub = tagged[tagged["seller_id"] == seller_id]
    if sub.empty:
        raise ValueError("Seller not in transitioned cohort")
    meta = sub.iloc[0][["city", "old_ph", "new_ph", "transition_date", "wave"]]
    pre = agg_period(sub[sub["period"] == "Pre"]) if (sub["period"] == "Pre").any() else pd.Series(dtype=float)
    post = agg_period(sub[sub["period"] == "Post"]) if (sub["period"] == "Post").any() else pd.Series(dtype=float)
    return meta, pre, post


def daily_trend(tagged: pd.DataFrame) -> pd.DataFrame:
    use = tagged[tagged["period"].isin(["Pre", "Post", "Transition"])].copy()
    if use.empty:
        return pd.DataFrame()
    use["rel_day"] = (use["created_date"] - use["transition_date"]).dt.days
    out = agg_grouped(use, ["city", "wave", "rel_day"])
    out["period"] = out["rel_day"].map(lambda r: "Pre" if r < 0 else ("Post" if r > 0 else "Transition"))
    return out.sort_values(["city", "rel_day"]).reset_index(drop=True)


def city_summary(seller_tbl: pd.DataFrame) -> pd.DataFrame:
    agg = {
        "pre_shipment_count": "sum",
        "post_shipment_count": "sum",
        "pre_d0_pct": "mean",
        "post_d0_pct": "mean",
        "delta_d0_pct": "mean",
        "pre_d0d1_pct": "mean",
        "post_d0d1_pct": "mean",
        "delta_d0d1_pct": "mean",
    }
    cols = [c for c in agg if c in seller_tbl.columns]
    return (
        seller_tbl.groupby("city", as_index=False)[cols]
        .agg({k: agg[k] for k in cols})
        .round(2)
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, default=DEFAULT_RAW, help="FDP pickup CSV export")
    ap.add_argument("--map", type=Path, default=MAP)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--window", type=int, default=14, help="Symmetric pre/post days (excl. D0)")
    args = ap.parse_args()

    raw = clean_raw(read_raw_csv(args.raw))
    tm = load_map(args.map)
    tagged = tag_pickup(raw, tm, args.window)

    seller_tbl = seller_pre_post(tagged, args.window)
    trend = daily_trend(tagged)
    city_tbl = city_summary(seller_tbl)

    readme = pd.DataFrame(
        {
            "item": [
                "transition_map.csv",
                "raw pickup export",
                "pre_window",
                "post_window",
                "period rules",
            ],
            "value": [
                "Edit city, seller_id, old_ph, new_ph, transition_date, wave; re-run script.",
                str(args.raw.name),
                f"D-{args.window} … D-1",
                f"D+1 … D+{args.window}",
                "D0 = Transition (excluded from Pre/Post summary).",
            ],
        }
    )

    with pd.ExcelWriter(args.out, engine="openpyxl") as xw:
        readme.to_excel(xw, sheet_name="README", index=False)
        tm.to_excel(xw, sheet_name="Transition_Map", index=False)
        seller_tbl.to_excel(xw, sheet_name="Seller_PrePost", index=False)
        city_tbl.to_excel(xw, sheet_name="City_Summary", index=False)
        trend.to_excel(xw, sheet_name="Daily_Trend", index=False)
        tagged[tagged["seller_id"].isin(tm["seller_id"])].to_excel(
            xw, sheet_name="Tagged_Raw", index=False
        )

    print(
        f"wrote {args.out} | sellers in map={len(tm)} | matched rows={len(tagged)} | "
        f"seller pre/post rows={len(seller_tbl)}"
    )


if __name__ == "__main__":
    main()