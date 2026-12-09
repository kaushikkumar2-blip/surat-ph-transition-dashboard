"""Streamlit: pickup performance by city — hub and seller views."""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import streamlit as st

from build_ph_transition_dashboard import ROOT, agg_grouped, clean_raw, read_raw_csv

DEFAULT_RAW = (ROOT / "pickup_cohort_export.csv").resolve()
COHORT_IDS = ROOT / "seller_cohort_ids.txt"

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

st.set_page_config(page_title="Pickup performance", layout="wide", initial_sidebar_state="collapsed")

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


def load_seller_cohort(path: Path = COHORT_IDS) -> set[str] | None:
    if not path.is_file():
        return None
    ids = {ln.strip() for ln in path.read_text().splitlines() if ln.strip()}
    return ids or None


def norm_ph(series: pd.Series) -> pd.Series:
    return series.astype(object).fillna("(missing)")


def parse_seller_ids(text: str) -> list[str]:
    """Split pasted Excel cells: newlines, tabs, commas, semicolons, spaces."""
    if not text or not text.strip():
        return []
    parts = re.split(r"[\s,;\t]+", text.strip())
    out: list[str] = []
    seen: set[str] = set()
    for p in parts:
        sid = p.strip().strip('"').strip("'")
        if sid and sid not in seen:
            seen.add(sid)
            out.append(sid)
    return out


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
        g["ph_name"] = norm_ph(g["ph_name"])
    if "created_date" in keys:
        g["created_date"] = pd.to_datetime(g["created_date"]).dt.date.astype(str)
    out = g.rename(columns={k: disp for k, disp in PERF_COLS})
    if "seller_id" in keys:
        out = out.rename(columns={"seller_id": "Seller"})
    if "created_date" in keys:
        out = out.rename(columns={"created_date": "Date"})
    if "ph_name" in keys:
        out = out.rename(columns={"ph_name": "Pickup hub"})
    for k, disp in PERF_COLS:
        if disp in out.columns and (k.endswith("_shipments") or k == "shipment_count"):
            out[disp] = out[disp].astype(int)
    if "Date" in out.columns and "Seller" in out.columns:
        return out.sort_values(["Date", "Seller"], ascending=[True, True]).reset_index(drop=True)
    if "Date" in out.columns and "Pickup hub" in out.columns:
        return out.sort_values(["Date", "Pickup hub"], ascending=[True, True]).reset_index(drop=True)
    if "Seller" in out.columns:
        return out.sort_values(["Seller", "Shipments"], ascending=[True, False]).reset_index(drop=True)
    if "Pickup hub" in out.columns:
        return out.sort_values("Shipments", ascending=False).reset_index(drop=True)
    return out.sort_values("Shipments", ascending=False).reset_index(drop=True)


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
    g["ph_name"] = norm_ph(g["ph_name"])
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


# —— Sidebar ——
with st.sidebar:
    st.header("Data")
    raw_path = st.text_input("Pickup CSV", str(DEFAULT_RAW))
    up = st.file_uploader("Or upload CSV", type=["csv"])
    if up is not None:
        raw = clean_raw(read_raw_csv(up))
    elif Path(raw_path).is_file():
        raw = load_raw(raw_path, Path(raw_path).stat().st_mtime)
    else:
        st.error("Pickup file not found.")
        st.stop()
    cohort = load_seller_cohort()
    src = up.name if up is not None else Path(raw_path).name
    if cohort:
        raw = raw[raw["seller_id"].isin(cohort)]
        st.caption(f"{len(raw):,} rows from `{src}` · **{len(cohort)}** sellers")
    else:
        st.caption(f"{len(raw):,} rows from `{src}`")
    if st.button("Reload"):
        load_raw.clear()

st.title("Pickup performance")
st.caption("Shipments **created** in the selected city and date range.")

cities = sorted(raw["pickup_city"].dropna().unique().tolist())
if not cities:
    st.warning("No cities in export.")
    st.stop()

dmin = raw["created_date"].min().date()
dmax = raw["created_date"].max().date()

c1, c2, c3 = st.columns([1, 1.2, 1])
with c1:
    city = st.selectbox("City", cities, index=cities.index("Surat") if "Surat" in cities else 0)
with c2:
    dr = st.date_input(
        "Create date range",
        value=(dmin, dmax),
        min_value=dmin,
        max_value=dmax,
    )
with c3:
    view = st.radio("View", ["By pickup hub", "By seller"], horizontal=True)

if not isinstance(dr, tuple) or len(dr) != 2:
    st.info("Select a start and end date.")
    st.stop()
d0, d1 = pd.Timestamp(dr[0]), pd.Timestamp(dr[1])
city_slice = slice_city(raw, city, d0, d1)
if city_slice.empty:
    st.warning("No rows for this city / range.")
    st.stop()

if view == "By pickup hub":
    st.subheader(f"{city} · hub summary")
    st.caption(f"{d0.date()} → {d1.date()} · volume-weighted %")

    hub_overall = _hub_table(city_slice, ["ph_name"])
    st.dataframe(hub_overall, width="stretch", hide_index=True)

    hubs = hub_overall["Pickup hub"].tolist()
    pick = st.selectbox("Pickup hub", hubs)
    hub_slice = city_slice[norm_ph(city_slice["ph_name"]) == pick]

    st.subheader(f"{pick} · day on day")
    st.caption("Hub KPIs by shipment create date.")
    hub_daily = _hub_table(hub_slice, ["created_date"])
    st.dataframe(hub_daily, width="stretch", hide_index=True)

    st.subheader(f"{pick} · sellers")
    tab_all, tab_day = st.tabs(["Overall (range)", "Day on day"])

    with tab_all:
        st.caption("Sellers with volume on this hub across the full range.")
        st.dataframe(_hub_table(hub_slice, ["seller_id"]), width="stretch", hide_index=True)

    with tab_day:
        st.caption("Seller × create date at this hub.")
        st.dataframe(_hub_table(hub_slice, ["created_date", "seller_id"]), width="stretch", hide_index=True)

else:
    vols = city_slice.groupby("seller_id", observed=True)["shipment_count"].sum().sort_values(ascending=False)
    in_city = set(vols.index.astype(str))
    sel_mode = st.radio(
        "Seller selection",
        ["Paste from Excel", "Pick from list"],
        horizontal=True,
        help="Paste a column of seller IDs from Excel (Ctrl+V into the box below).",
    )

    if sel_mode == "Paste from Excel":
        paste = st.text_area(
            "Paste seller IDs",
            height=140,
            placeholder="Paste one column from Excel — one ID per line, or tab/comma-separated on one row.",
            key="seller_paste",
        )
        tokens = parse_seller_ids(paste)
        picked_ids = [t for t in tokens if t in in_city]
        skipped = [t for t in tokens if t not in in_city]
        if tokens:
            st.caption(f"**{len(picked_ids)}** matched in this city/range" + (
                f" · **{len(skipped)}** not found (ignored)" if skipped else ""
            ))
        if not tokens:
            st.info("Paste seller IDs above.")
            st.stop()
        if not picked_ids:
            st.warning("None of the pasted IDs have shipments in this city/date range.")
            st.stop()
    else:
        search = st.text_input("Narrow list", "").strip().lower()
        seller_ids = [s for s in vols.index.astype(str) if not search or search in s.lower()]
        if not seller_ids:
            st.warning("No seller matches filter.")
            st.stop()

        labels = {sid: f"{sid} ({int(vols[sid]):,} shipments)" for sid in seller_ids}
        label_list = [labels[s] for s in seller_ids]
        default_n = min(3, len(label_list))
        _, c_all = st.columns([4, 1])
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
    grain = st.selectbox("Extra breakdown", ["—", "Day", "Week", "Month"])

    sub = city_slice[city_slice["seller_id"].isin(picked_ids)]
    multi = len(picked_ids) > 1
    group_keys = ["seller_id", "ph_name"] if multi else ["ph_name"]
    hub_tbl = _hub_table(sub, group_keys)
    title = f"{len(picked_ids)} sellers · pickup hubs" if multi else f"{picked_ids[0]} · pickup hubs"
    st.subheader(title)
    st.caption(f"{int(sub['shipment_count'].sum()):,} shipments in range")
    st.dataframe(hub_tbl, width="stretch", hide_index=True)

    if grain != "—":
        st.subheader(f"By {grain.lower()}" + (" · seller" if multi else ""))
        st.dataframe(seller_by_time(sub, grain), width="stretch", hide_index=True)