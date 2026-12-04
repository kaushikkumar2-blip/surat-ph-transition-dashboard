"""Streamlit: PH transition pickup — city → PH or seller, readable tables."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from build_ph_transition_dashboard import (
    MAP,
    ROOT,
    agg_grouped,
    clean_raw,
    infer_ph_transitions,
    load_map,
    normalize_map,
    read_raw_csv,
)

# Canonical cohort export (FDP → pickup_cohort_export.csv on GitHub)
DEFAULT_RAW = (ROOT / "pickup_cohort_export.csv").resolve()
COHORT_IDS = ROOT / "seller_cohort_ids.txt"
MAP_COLUMNS = ["city", "seller_id", "old_ph", "new_ph", "transition_date", "wave"]

PERF_COLS: list[tuple[str, str]] = [
    ("shipment_count", "Shipments"),
    ("d0_shipments", "D0 count"),
    ("d1_shipments", "D1 count"),
    ("d0_percent", "D0 %"),
    ("d1_percent", "D1 %"),
    ("d0_plus_d1_pct", "D0+D1 %"),
    ("gt_d3_percent", ">D3 %"),
    ("not_picked_up_percent", "Not picked %"),
]

st.set_page_config(page_title="PH transition pickup", layout="wide", initial_sidebar_state="collapsed")

st.markdown(
    """
    <style>
    div[data-testid="stDataFrame"] { font-size: 0.95rem; }
    .block-container { padding-top: 1rem; max-width: 1200px; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Loading pickup export…")
def load_raw(path: str, mtime: float) -> pd.DataFrame:
    return clean_raw(read_raw_csv(path))


@st.cache_data(show_spinner="Detecting PH switches…")
def cached_transitions(
    path: str,
    mtime: float,
    min_prior: int,
    min_post: int,
    all_switches: bool,
) -> pd.DataFrame:
    raw = load_raw(path, mtime)
    return infer_ph_transitions(
        raw,
        min_prior_days=min_prior,
        min_post_days=min_post,
        latest_per_seller=not all_switches,
    )


def ensure_map_columns(df: pd.DataFrame) -> pd.DataFrame:
    for c in MAP_COLUMNS:
        if c not in df.columns:
            df[c] = ""
    return df[MAP_COLUMNS]


def load_seller_cohort(path: Path = COHORT_IDS) -> set[str] | None:
    if not path.is_file():
        return None
    ids = {ln.strip() for ln in path.read_text().splitlines() if ln.strip()}
    return ids or None


def slice_city(raw: pd.DataFrame, city: str, d0: pd.Timestamp, d1: pd.Timestamp) -> pd.DataFrame:
    m = (
        raw["pickup_city"].str.casefold() == city.casefold()
    ) & (raw["created_date"] >= d0) & (raw["created_date"] <= d1)
    return raw.loc[m].copy()


def _hub_table(sub: pd.DataFrame, group_cols: list[str] | None = None) -> pd.DataFrame:
    if sub.empty:
        return sub
    keys = group_cols or ["ph_name"]
    g = agg_grouped(sub, keys)
    if "ph_name" in keys:
        g["ph_name"] = g["ph_name"].astype(object).fillna("(missing)")
    out = g.rename(columns={k: disp for k, disp in PERF_COLS})
    if "seller_id" in keys:
        out = out.rename(columns={"seller_id": "Seller"})
    for k, disp in PERF_COLS:
        if disp in out.columns and (k.endswith("_shipments") or k == "shipment_count"):
            out[disp] = out[disp].astype(int)
    if "Seller" in out.columns:
        return out.sort_values(["Seller", "Shipments"], ascending=[True, False]).reset_index(drop=True)
    return out.sort_values("Shipments", ascending=False).reset_index(drop=True)


@st.cache_data(show_spinner=False)
def hub_summary(city: str, d0: str, d1: str, raw_path: str, mtime: float) -> pd.DataFrame:
    raw = load_raw(raw_path, mtime)
    sub = slice_city(raw, city, pd.Timestamp(d0), pd.Timestamp(d1))
    return _hub_table(sub)


def seller_by_time(sub: pd.DataFrame, grain: str) -> pd.DataFrame:
    if sub.empty or grain == "—":
        return pd.DataFrame()
    t = sub.copy()
    if grain == "Week":
        t["Time bucket"] = t["created_date"].dt.to_period("W-SUN").astype(str)
    elif grain == "Month":
        t["Time bucket"] = t["created_date"].dt.to_period("M").astype(str)
    else:
        t["Time bucket"] = t["created_date"].dt.date.astype(str)
    time_keys = ["Time bucket", "ph_name"]
    if "seller_id" in t.columns and t["seller_id"].nunique() > 1:
        time_keys = ["seller_id", "Time bucket", "ph_name"]
    g = agg_grouped(t, time_keys)
    g["ph_name"] = g["ph_name"].astype(object).fillna("(missing)")
    g = g.rename(
        columns={
            "seller_id": "Seller",
            "ph_name": "Pickup hub",
            "shipment_count": "Shipments",
            "d0_percent": "D0 %",
            "d1_percent": "D1 %",
            "d0_plus_d1_pct": "D0+D1 %",
            "not_picked_up_percent": "Not picked %",
        }
    )
    g["Shipments"] = g["Shipments"].astype(int)
    cols = ["Time bucket", "Pickup hub", "Shipments", "D0 %", "D1 %", "D0+D1 %", "Not picked %"]
    if "Seller" in g.columns:
        cols = ["Seller"] + cols
    return g[cols].sort_values([c for c in cols if c != "Shipments"]).reset_index(drop=True)


def slice_seller(raw: pd.DataFrame, city: str, seller_id: str, d0: pd.Timestamp, d1: pd.Timestamp) -> pd.DataFrame:
    return raw[
        (raw["seller_id"] == seller_id)
        & (raw["pickup_city"].str.casefold() == city.casefold())
        & (raw["created_date"] >= d0)
        & (raw["created_date"] <= d1)
    ].copy()


tm = pd.DataFrame(columns=MAP_COLUMNS)

# —— Sidebar ——
with st.sidebar:
    st.header("Data")
    raw_path = st.text_input("Pickup CSV", str(DEFAULT_RAW))
    up = st.file_uploader("Or upload CSV", type=["csv"])
    if up is not None:
        raw = clean_raw(read_raw_csv(up))
        raw_mtime = 0.0
        raw_path_use = "__upload__"
    elif Path(raw_path).is_file():
        raw = load_raw(raw_path, Path(raw_path).stat().st_mtime)
        raw_mtime = Path(raw_path).stat().st_mtime
        raw_path_use = raw_path
    else:
        st.error("Pickup file not found.")
        st.stop()
    cohort = load_seller_cohort()
    src = up.name if up is not None else Path(raw_path).name
    if cohort:
        raw = raw[raw["seller_id"].isin(cohort)]
        st.caption(
            f"{len(raw):,} rows from `{src}` · **{len(cohort)}** sellers (`seller_cohort_ids.txt`)"
        )
    else:
        st.caption(f"{len(raw):,} rows from `{src}`")
    if st.button("Reload"):
        load_raw.clear()
        cached_transitions.clear()
        hub_summary.clear()
        hub_summary.clear()

    with st.expander("Optional · PH switch detection", expanded=False):
        transition_source = st.radio("Source", ["Inferred (ph_name)", "Manual CSV"], key="tx_src")
        if transition_source.startswith("Inferred"):
            min_prior = st.slider("Min days on old PH", 1, 14, 3)
            min_post = st.slider("Min days on new PH", 1, 14, 1)
            all_sw = st.checkbox("All switches per seller", False)
            if raw_path_use == "__upload__":
                tm = infer_ph_transitions(raw, min_prior, min_post, latest_per_seller=not all_sw)
            else:
                tm = cached_transitions(raw_path_use, raw_mtime, min_prior, min_post, all_sw)
        else:
            try:
                tm_file = load_map(MAP)
            except Exception:
                tm_file = pd.DataFrame(columns=MAP_COLUMNS)
            edited = st.data_editor(ensure_map_columns(tm_file), num_rows="dynamic", key="tx_edit")
            if st.button("Save CSV"):
                ensure_map_columns(edited).to_csv(MAP, index=False)
                st.success("Saved")
            tm = normalize_map(ensure_map_columns(edited))
        if cohort is not None:
            tm = tm[tm["seller_id"].isin(cohort)]

st.title("Pickup performance · PH transitions")
st.caption("Pick **city** + **date range**, then **hub** roll-up or **seller** (one row per pickup hub).")

cities = sorted(raw["pickup_city"].dropna().unique().tolist())
if not cities:
    st.warning("No cities in export.")
    st.stop()

dmin = raw["created_date"].min().date()
dmax = raw["created_date"].max().date()

c1, c2, c3 = st.columns([1, 1.2, 1])
with c1:
    city = st.selectbox("1 · City", cities, index=cities.index("Surat") if "Surat" in cities else 0)
with c2:
    dr = st.date_input(
        "2 · Date range (create date)",
        value=(dmin, dmax),
        min_value=dmin,
        max_value=dmax,
    )
with c3:
    view = st.radio("3 · View", ["By pickup hub (PH)", "By seller"], horizontal=True)

if not isinstance(dr, tuple) or len(dr) != 2:
    st.info("Select a start and end date.")
    st.stop()
d0, d1 = pd.Timestamp(dr[0]), pd.Timestamp(dr[1])

tm_city = tm[tm["city"].str.casefold() == city.casefold()] if not tm.empty else tm

with st.expander("How to read", expanded=False):
    st.markdown(
        "All metrics are for shipments **created** in the selected date range. "
        "**Seller view**: pick **one or more sellers** — each **pickup hub** row per seller in range."
    )

if view == "By pickup hub (PH)":
    st.subheader(f"{city} · hub performance")
    st.caption(f"Create dates {d0.date()} → {d1.date()} · volume-weighted %")
    if raw_path_use == "__upload__":
        tbl = _hub_table(slice_city(raw, city, d0, d1))
    else:
        tbl = hub_summary(city, str(d0.date()), str(d1.date()), raw_path_use, raw_mtime)
    if tbl.empty:
        st.warning("No rows for this city / range.")
    else:
        hubs = tbl["ph_name"].tolist()
        pick = st.selectbox("Focus hub (optional filter)", ["All hubs"] + hubs)
        show = tbl if pick == "All hubs" else tbl[tbl["ph_name"] == pick]
        st.dataframe(show.rename(columns={"ph_name": "Pickup hub"}), width="stretch", hide_index=True)

else:
    city_slice = slice_city(raw, city, d0, d1)
    if city_slice.empty:
        st.warning("No rows for this city / range.")
        st.stop()

    vols = city_slice.groupby("seller_id", observed=True)["shipment_count"].sum().sort_values(ascending=False)
    search = st.text_input("Filter seller ID", "").strip().lower()
    seller_ids = [s for s in vols.index.astype(str) if not search or search in s.lower()]
    if not seller_ids:
        st.warning("No seller matches filter.")
        st.stop()

    labels = {sid: f"{sid} ({int(vols[sid]):,} shipments)" for sid in seller_ids}
    label_list = [labels[s] for s in seller_ids]
    default_n = min(3, len(label_list))
    c_sel, c_all = st.columns([4, 1])
    with c_all:
        if st.button("All sellers", use_container_width=True):
            st.session_state["seller_multi"] = label_list
    picked_labels = st.multiselect(
        "Seller(s)",
        label_list,
        default=label_list[:default_n],
        key="seller_multi",
        placeholder="Choose one or more sellers",
    )
    if not picked_labels:
        st.info("Select at least one seller.")
        st.stop()
    picked_ids = [s for s, lbl in labels.items() if lbl in picked_labels]
    grain = st.selectbox("Time breakdown (optional)", ["—", "Day", "Week", "Month"])

    sub = city_slice[city_slice["seller_id"].isin(picked_ids)]
    multi = len(picked_ids) > 1
    group_keys = ["seller_id", "ph_name"] if multi else ["ph_name"]
    hub_tbl = _hub_table(sub, group_keys).rename(columns={"ph_name": "Pickup hub"})
    title = f"{len(picked_ids)} sellers · pickup hubs" if multi else f"{picked_ids[0]} · all pickup hubs"
    st.subheader(title)
    hub_n = len(hub_tbl) if multi else hub_tbl["Pickup hub"].nunique()
    st.caption(
        f"{d0.date()} → {d1.date()} · {int(sub['shipment_count'].sum()):,} shipments"
        + (f" · {hub_n} seller×hub rows" if multi else f" · {hub_n} hubs")
    )
    st.dataframe(hub_tbl, width="stretch", hide_index=True)

    if grain != "—":
        st.subheader(f"By {grain.lower()} × hub" + (" × seller" if multi else ""))
        brk = seller_by_time(sub, grain)
        st.dataframe(brk, width="stretch", hide_index=True)

if not tm_city.empty:
    with st.expander("Inferred / manual PH switches (this city)", expanded=False):
        st.dataframe(tm_city, width="stretch", hide_index=True)