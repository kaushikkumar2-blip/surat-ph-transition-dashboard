# PH transition pickup — query, context & dashboard

End-to-end notes for **NL EXT first-mile pickup performance** (D0–D3 buckets), **seven pickup cities**, **seller PH transitions** (old PH → new PH), and the local **Streamlit** dashboard.

---

## 1. What we built

| Piece | Purpose |
|--------|---------|
| **FDP Spark query** | Pull pickup KPIs at grain: `pickup_city × ph_name × seller_id × created_date` |
| **`transition_map.csv`** | Maintain `city`, `seller_id`, `old_ph`, `new_ph`, `transition_date`, `wave` |
| **`build_ph_transition_dashboard.py`** | Join export + map → Excel pre/post |
| **`ph_transition_app.py`** | Streamlit: city / hub / seller views, WoW/MoM trends, **single-seller pre vs post** |
| **Raw export (dashboard default)** | `pickup_cohort_export.csv` — cohort sellers, `mp_pickup_hub`; window ends **2026-12-09** (fact freshness may lag create date by ~1 day) |
| **Full seven-city export** | `pickup_performance_export.csv` (older wider pull) |

**Where to run SQL:** FDP QaaS **Spark** (`teamId: core-logistics-t`, `queue: adhoc`) — **not** BigQuery (`bigfoot_external_neo` is Hive on FDP only).

**Validation:** `validate_sql_query` succeeded on the Spark version with single-argument `to_date()` (use `unix_timestamp` + `from_unixtime`, not `to_date(string, 'yyyyMMdd')`).

---

## 2. Pickup bucket logic (matches `dashboard3.xlsx`)

| Bucket | Meaning |
|--------|---------|
| **D0** | PH in **same calendar day** as shipment create |
| **D1–D3** | PH in 1 / 2 / 3 days after create |
| **>D3** | PH in more than 3 days after create |
| **Not picked up** | No `shipment_received_at_origin_date_key` yet |

**Lag:**

```text
pickup_lag_days = PH_in_date − create_date   (calendar days)
```

**Columns in FDP:**

- Create: `shipment_created_at_date_key`
- PH in: `shipment_received_at_origin_date_key`
- Seller: `seller_id`
- Source city: `source_pincode_key` → `logistics_geo_hive_dim`
- PH name: **`mp_pickup_hub_key`** → `scp_ekl__ekart_mdm_facility_mapper_dim.name` (fallback: hub key string). Do **not** COALESCE first-received / motherhub keys — that mis-labels pickup hub.

**Filters (standard EXT NL):** exclude RVP, cancel statuses (`shipment_current_status`, `mp_current_status`), `FMP%`, and the usual `seller_type` list.

**Reference (validated NL pickup logic):** cumulative D0/D1/D2 from create → PH-in (`shipment_received_at_origin_date_key`); hub grain = assigned pickup hub only. Dashboard export keeps **per-day** D0–D3 buckets plus daily `created_date` grain for trends (D0+D1 % in app = disjoint day 0 + day 1, same as cumulative picked-by-D1 when lag ≥ 0).

---

## 3. Seven pickup cities (+ NCR → Delhi)

Geo subquery:

```sql
INNER JOIN (
    SELECT
        logistics_geo_hive_dim_key,
        pincode,
        city,
        CASE
            WHEN city IN (
                'GURGAON', 'PATAUDI', 'GHAZIABAD', 'NOIDA', 'GAUTAM BUDDHA NAGAR'
            ) THEN 'NCR'
            ELSE city_combined
        END AS city_combined
    FROM bigfoot_external_neo.scp_ekl__logistics_geo_hive_dim
) p1 ON ext.source_pincode_key = p1.logistics_geo_hive_dim_key
```

**Rollup to dashboard cities** (only these rows kept):

| `pickup_city` | Included geo |
|---------------|----------------|
| **Delhi** | Delhi / New Delhi, **NCR**, NCR member cities |
| **Mumbai** | Mumbai |
| **Kolkata** | Kolkata |
| **Ahmedabad** | Ahmedabad |
| **Surat** | Surat |
| **BLR** | Bangalore / Bengaluru labels |

`WHERE pickup_city IS NOT NULL` drops all other source pincodes.

---

## 4. FDP Spark query (seller × create date; export for dashboard)

Cohort export — **canonical SQL:** `pickup_cohort_sellers.sql` (`BETWEEN 20260901 AND 20261209`, 58 sellers in `seller_cohort_ids.txt`).

```sql
SELECT
    pickup_city,
    ph_name,
    seller_id,
    created_date,
    COUNT(DISTINCT vendor_tracking_id) AS shipment_count,
    COUNT(DISTINCT CASE WHEN pickup_lag_days = 0 THEN vendor_tracking_id END) AS d0_shipments,
    COUNT(DISTINCT CASE WHEN pickup_lag_days = 1 THEN vendor_tracking_id END) AS d1_shipments,
    COUNT(DISTINCT CASE WHEN pickup_lag_days = 2 THEN vendor_tracking_id END) AS d2_shipments,
    COUNT(DISTINCT CASE WHEN pickup_lag_days = 3 THEN vendor_tracking_id END) AS d3_shipments,
    COUNT(DISTINCT CASE WHEN pickup_lag_days > 3 THEN vendor_tracking_id END) AS gt_d3_shipments,
    COUNT(DISTINCT CASE WHEN pickup_lag_days IS NULL THEN vendor_tracking_id END) AS not_picked_up,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN pickup_lag_days = 0 THEN vendor_tracking_id END)
        / NULLIF(COUNT(DISTINCT vendor_tracking_id), 0), 2) AS d0_percent,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN pickup_lag_days = 1 THEN vendor_tracking_id END)
        / NULLIF(COUNT(DISTINCT vendor_tracking_id), 0), 2) AS d1_percent,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN pickup_lag_days = 2 THEN vendor_tracking_id END)
        / NULLIF(COUNT(DISTINCT vendor_tracking_id), 0), 2) AS d2_percent,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN pickup_lag_days = 3 THEN vendor_tracking_id END)
        / NULLIF(COUNT(DISTINCT vendor_tracking_id), 0), 2) AS d3_percent,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN pickup_lag_days > 3 THEN vendor_tracking_id END)
        / NULLIF(COUNT(DISTINCT vendor_tracking_id), 0), 2) AS gt_d3_percent,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN pickup_lag_days IS NULL THEN vendor_tracking_id END)
        / NULLIF(COUNT(DISTINCT vendor_tracking_id), 0), 2) AS not_picked_up_percent
FROM (
    SELECT
        ext.seller_id,
        ext.vendor_tracking_id,
        COALESCE(ph_mp.name, CAST(ext.mp_pickup_hub_key AS STRING)) AS ph_name,
        TO_DATE(FROM_UNIXTIME(UNIX_TIMESTAMP(CAST(ext.shipment_created_at_date_key AS STRING), 'yyyyMMdd'))) AS created_date,
        CASE
            WHEN p1.city IN ('GURGAON', 'PATAUDI', 'GHAZIABAD', 'NOIDA', 'GAUTAM BUDDHA NAGAR')
              OR UPPER(p1.city_combined) = 'NCR'
              OR UPPER(p1.city) IN ('DELHI', 'NEW DELHI')
                THEN 'Delhi'
            WHEN UPPER(p1.city_combined) = 'MUMBAI' OR UPPER(p1.city) = 'MUMBAI'
                THEN 'Mumbai'
            WHEN UPPER(p1.city_combined) = 'KOLKATA' OR UPPER(p1.city) = 'KOLKATA'
                THEN 'Kolkata'
            WHEN UPPER(p1.city_combined) = 'AHMEDABAD' OR UPPER(p1.city) = 'AHMEDABAD'
                THEN 'Ahmedabad'
            WHEN UPPER(p1.city_combined) = 'SURAT' OR UPPER(p1.city) = 'SURAT'
                THEN 'Surat'
            WHEN UPPER(p1.city_combined) IN ('BANGALORE', 'BENGALURU', 'BLR')
              OR UPPER(p1.city) IN ('BANGALORE', 'BENGALURU')
                THEN 'BLR'
        END AS pickup_city,
        CASE
            WHEN ext.shipment_received_at_origin_date_key IS NULL THEN NULL
            ELSE DATEDIFF(
                TO_DATE(FROM_UNIXTIME(UNIX_TIMESTAMP(CAST(ext.shipment_received_at_origin_date_key AS STRING), 'yyyyMMdd'))),
                TO_DATE(FROM_UNIXTIME(UNIX_TIMESTAMP(CAST(ext.shipment_created_at_date_key AS STRING), 'yyyyMMdd')))
            )
        END AS pickup_lag_days
    FROM bigfoot_external_neo.scp_fsgde_ns__externalisation_l1_scala_fact ext
    INNER JOIN (
        SELECT
            logistics_geo_hive_dim_key,
            pincode,
            city,
            CASE
                WHEN city IN (
                    'GURGAON', 'PATAUDI', 'GHAZIABAD', 'NOIDA', 'GAUTAM BUDDHA NAGAR'
                ) THEN 'NCR'
                ELSE city_combined
            END AS city_combined
        FROM bigfoot_external_neo.scp_ekl__logistics_geo_hive_dim
    ) p1 ON ext.source_pincode_key = p1.logistics_geo_hive_dim_key
    LEFT JOIN bigfoot_external_neo.scp_ekl__ekart_mdm_facility_mapper_dim ph_mp
        ON ext.mp_pickup_hub_key = ph_mp.ekart_mdm_facility_mapper_dim_key
    WHERE ext.seller_type NOT IN (
            'Non-FA','FA','WSR','MYN','MYS','FKW','FKH','MYE',
            'MP_FBF_SELLER','MP_NON_FBF_SELLER','SF2','SF3','SF4'
        )
      AND LOWER(ext.ekl_shipment_type) NOT IN ('rvp')
      AND LOWER(COALESCE(ext.shipment_current_status, '')) NOT LIKE '%cancel%'
      AND LOWER(COALESCE(ext.mp_current_status, '')) NOT LIKE '%cancel%'
      AND ext.vendor_tracking_id NOT LIKE 'FMP%'
      AND ext.shipment_created_at_date_key BETWEEN 20260919 AND 20261019
) ship
WHERE pickup_city IS NOT NULL
GROUP BY pickup_city, ph_name, seller_id, created_date
ORDER BY pickup_city, ph_name, seller_id, created_date
```

**PH names:** `mp_pickup_hub_key` → mapper `name` (older COALESCE-first-received exports skewed Motherhub).

---

## 5. Transition map & pre/post windows

**File:** `transition_map.csv`

```csv
city,seller_id,old_ph,new_ph,transition_date,wave
Surat,CMD_33c14e5925bf52291535d743577dfdec,Hub 2,Hub 1,2026-10-10,W1
```

**Join:** `seller_id` + `pickup_city` (case-insensitive) = `city`.

**Periods** (default window **14** days, configurable in app):

| Period | `created_date` vs `transition_date` |
|--------|-------------------------------------|
| **Pre** | D−14 … D−1 |
| **Transition** | D0 (excluded from pre/post KPI totals) |
| **Post** | D+1 … D+14 |

Pre/post KPIs are **volume-weighted** from daily counts (not an average of daily percentages).

**Data requirement:** FDP export must cover at least **14 days before and 14 days after** each `transition_date`. A file ending 2026-10-19 cannot show post metrics for transition 2026-11-20.

---

## 6. Dashboard (Streamlit)

**Run:**

```bash
cd /Users/kaushik.kumar2/Desktop/Surat
pip install -r requirements-dashboard.txt
streamlit run ph_transition_app.py
```

**Landing:**

- **View by:** City | Hub (PH) | **Seller**
- **Trend:** Daily (vs transition date) | Week on week | Month on month
- **Metric:** D0%, D1%, D0+D1%, volume

**Single seller before vs after:**

1. Select **Seller** (not City/Hub).
2. Pick one **seller** in the dropdown (required).
3. Two columns: **Pre transition** vs **Post transition** KPIs + trend chart.

The earlier UI allowed “All” sellers in the sidebar, which blended KPIs and made one seller’s transition unreadable.

**Transition maintenance:** Sidebar → **Maintain transition map** → Save → `transition_map.csv`.

**Excel export (optional):**

```bash
python3 build_ph_transition_dashboard.py --raw pickup_performance_export.csv --window 14
```

Output: `ph_transition_pickup_dashboard.xlsx`.

---

## 7. Related local assets (Surat folder)

| File | Role |
|------|------|
| `code Surat.py` | Surat/Navsari hub–FM assignment (separate from FDP pickup query) |
| `gen_ph_transition_sql.py` | FDP SQL for **delivery** L0 metrics (conversion, ZRTO, etc.) on transition cohort |
| `seller_ph_assignment_transition_tracking_context.md` | Broader transition/product context (Downloads) |

Pickup dashboard uses **create → PH-in** buckets; `gen_ph_transition_sql.py` uses **origin receive** and last-mile KPIs — different question, can be combined in reporting later.

---

## 8. Troubleshooting

| Issue | Action |
|--------|--------|
| BigQuery “table not found” | Use FDP Spark only |
| `to_date() requires 1 argument` | Use `FROM_UNIXTIME(UNIX_TIMESTAMP(...,'yyyyMMdd'))` pattern above |
| “Corrupted query / no from table” | Paste one full SQL block; avoid orphan fragments |
| Empty post KPIs | Widen FDP date filter around `transition_date` |
| Hub view empty / misleading | Fix `ph_name` in query join |
| `ph_name` = null in CSV | Same as above |

---

## 9. Conversation arc (short)

1. Pickup performance like `dashboard3.xlsx` → FDP query with D0–D3 buckets.
2. BigQuery attempt failed → confirmed FDP Spark + MCP validation.
3. Seven cities + NCR→Delhi filter added to query.
4. Export CSV + `transition_map.csv` + pre/post Excel builder.
5. Streamlit dashboard launched; redesigned for **city / hub / seller** and **WoW / MoM**, with explicit **single-seller** pre/post.

---

*Last updated: 2026-11-17*