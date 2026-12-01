#!/usr/bin/env python3
"""Regenerate ph_transition_run.sql from seller_hub_assigned_only.xlsx."""
import pandas as pd
from pathlib import Path

HUB_XLSX = Path(__file__).with_name("seller_hub_assigned_only.xlsx")
RAW_CSV = Path(__file__).with_name("correct_data.csv")
OUT_SQL = Path(__file__).with_name("ph_transition_run.sql")
TRANSITION_DATE = "2026-11-20"
TOP_N = None  # set int e.g. 80 for pilot, None for all mapped sellers

hub = pd.read_excel(HUB_XLSX)
raw = pd.read_csv(RAW_CSV, usecols=["seller_id", "source_city"], dtype=str)
hub = hub.merge(raw.dropna().drop_duplicates("seller_id"), on="seller_id", how="left")
hub["city"] = hub["source_city"].fillna("SURAT").str.strip().str.upper()
if TOP_N:
    hub = hub.sort_values("DRR", ascending=False).head(TOP_N)

ids = ",\n        ".join(f"'{sid}'" for sid in hub["seller_id"])
nav = ", ".join(f"'{sid}'" for sid in hub.loc[hub.city == "NAVSARI", "seller_id"]) or "'__none__'"

sql = f"""WITH params AS (
    SELECT DATE '{TRANSITION_DATE}' AS transition_date, 'W1' AS wave
),
ship AS (
    SELECT CASE WHEN ext.seller_id IN ({nav}) THEN 'NAVSARI' ELSE 'SURAT' END AS city,
           ext.seller_id, p.wave, p.transition_date, ext.vendor_tracking_id,
           DATEDIFF(TO_DATE(CAST(ext.shipment_received_at_origin_date_key AS STRING), 'yyyyMMdd'), p.transition_date) AS rel_day,
           ext.fsd_first_dh_received_date_key AS dh_in,
           ext.fsd_first_ofd_date_key AS first_ofd,
           ext.shipped_lpd, ext.ext_breach_bucket, ext.rto_create_date_key,
           ext.ekl_shipment_type, ext.shipment_current_status, ext.mp_current_status
    FROM bigfoot_external_neo.scp_fsgde_ns__externalisation_l1_scala_fact ext
    CROSS JOIN params p
    WHERE ext.seller_id IN (
        {ids}
    )
      AND ext.seller_type NOT IN ('Non-FA','FA','WSR','MYN','MYS','FKW','FKH','MYE','MP_FBF_SELLER','MP_NON_FBF_SELLER','SF2','SF3','SF4')
      AND LOWER(ext.ekl_shipment_type) NOT IN ('rvp')
      AND ext.vendor_tracking_id NOT LIKE 'FMP%'
      AND ext.shipment_received_at_origin_date_key BETWEEN CAST(DATE_FORMAT(DATE_SUB(p.transition_date, 30), 'yyyyMMdd') AS BIGINT)
          AND CAST(DATE_FORMAT(DATE_ADD(p.transition_date, 30), 'yyyyMMdd') AS BIGINT)
),
ship_ids AS (SELECT DISTINCT vendor_tracking_id FROM ship),
fa AS (
    SELECT t.vendor_tracking_id, MAX(CASE WHEN t.shipment_actioned_flag = 1 THEN 1 ELSE 0 END) AS fa_delivered
    FROM bigfoot_external_neo.scp_fsgde_ns__lastmile_tasklist_base_fact t
    INNER JOIN ship_ids s ON t.vendor_tracking_id = s.vendor_tracking_id
    WHERE LOWER(t.tasklist_type) = 'runsheet' AND LOWER(t.attempt_type) = 'customer' AND t.attempt_no = 1
      AND t.seller_type NOT IN ('Non-FA','FA','WSR','MYN','MYS','FKW','FKH','MYE','MP_FBF_SELLER','MP_NON_FBF_SELLER','SF2','SF3','SF4','SF6','SF7')
      AND LOWER(t.facility_type) NOT IN ('large')
    GROUP BY t.vendor_tracking_id
)
SELECT city, period,
       COUNT(DISTINCT vendor_tracking_id) AS phin,
       ROUND(100.0 * COUNT(DISTINCT CASE WHEN LOWER(ekl_shipment_type)='forward' AND LOWER(shipment_current_status) IN ('delivered','delivery_update') THEN vendor_tracking_id END) / NULLIF(COUNT(DISTINCT vendor_tracking_id),0), 2) AS conv_pct,
       ROUND(100.0 * COUNT(DISTINCT CASE WHEN dh_in = first_ofd THEN vendor_tracking_id END) / NULLIF(COUNT(DISTINCT CASE WHEN dh_in IS NOT NULL THEN vendor_tracking_id END),0), 2) AS d0_ofd_pct,
       ROUND(100.0 * COUNT(DISTINCT CASE WHEN fa_delivered = 1 THEN vendor_tracking_id END) / NULLIF(COUNT(DISTINCT CASE WHEN fa_vtid IS NOT NULL THEN vendor_tracking_id END),0), 2) AS fac_pct,
       ROUND(100.0 * COUNT(DISTINCT CASE WHEN LOWER(ekl_shipment_type) IN ('approved_rto','unapproved_rto') AND LOWER(mp_current_status) NOT IN ('cancelled','pickup_reattempt') AND first_ofd IS NULL THEN vendor_tracking_id END) / NULLIF(COUNT(DISTINCT CASE WHEN LOWER(ekl_shipment_type) IN ('approved_rto','unapproved_rto') AND LOWER(mp_current_status) NOT IN ('cancelled','pickup_reattempt') THEN vendor_tracking_id END),0), 2) AS zrto_pct,
       ROUND(100.0 * COUNT(DISTINCT CASE WHEN shipped_lpd IS NOT NULL AND ext_breach_bucket NOT IN ('01 Future LPD','02 Delivered by promise','03 Genuine OFD by promise','05 RTO by promise') THEN vendor_tracking_id END) / NULLIF(COUNT(DISTINCT CASE WHEN shipped_lpd IS NOT NULL THEN vendor_tracking_id END),0), 2) AS breach_pct
FROM (
    SELECT s.*, fa.fa_delivered, fa.vendor_tracking_id AS fa_vtid,
           CASE WHEN s.rel_day < 0 THEN 'Pre' WHEN s.rel_day = 0 THEN 'Transition' ELSE 'Post' END AS period
    FROM ship s
    LEFT JOIN fa ON fa.vendor_tracking_id = s.vendor_tracking_id
) z
GROUP BY city, period
ORDER BY city, period
"""
OUT_SQL.write_text(sql)
print(f"wrote {OUT_SQL} sellers={len(hub)}")