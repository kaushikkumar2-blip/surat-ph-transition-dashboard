import numpy as np
import pandas as pd

RAW = "RAW FILE 11th NOV.csv"          # for xlsx use pd.read_excel in the raw read line
LOC = "Seller lat long.csv"
HUBS = "Hub latlong Surat.xlsx"
SERV = "Serviceability 03-11-2026.xlsx"
FMMAP = "facility_mapper_dump.csv"
LIMIT = 15

# ---- Raw column positions (0-indexed) ----
C_TRACK, C_SELLER, C_CITY, C_PIN = 1, 44, 82, 84     # B, AS, CE, CG

# ---- Edit here: city filter (None = no filter) ----
CITIES = ["SURAT", "NAVSARI"]

# ---- Edit here: seller lat/long limits (inclusive) ----
LAT_MIN, LAT_MAX = 20.53, 21.55
LNG_MIN, LNG_MAX = 72.60, 73.55

# ---- Correct file: True = one row per FM (rows repeat), False = closest FM only ----
KEEP_ALL_FM = False

def clean_pin(s):
    return s.str.strip().str.replace(r"\.0$", "", regex=True).replace("", np.nan)

def hav(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(a))

# ---- Seller lat/lng: A = seller_id, B = lat, C = lng ----
loc = pd.read_csv(LOC, usecols=[0, 1, 2], dtype=str)
loc.columns = ["seller_id", "seller_lat", "seller_lng"]
loc["seller_id"] = loc["seller_id"].str.strip()
loc[["seller_lat", "seller_lng"]] = loc[["seller_lat", "seller_lng"]].apply(pd.to_numeric, errors="coerce")
loc = loc.dropna(subset=["seller_lat", "seller_lng"]).drop_duplicates(subset="seller_id")
loc["in_range"] = (loc["seller_lat"].between(LAT_MIN, LAT_MAX)
                   & loc["seller_lng"].between(LNG_MIN, LNG_MAX))
loc_idx = loc.set_index("seller_id")

# ---- Raw (all columns kept for the correct/wrong files) ----
raw_full = pd.read_csv(RAW, dtype=str)
city = raw_full.iloc[:, C_CITY]                   # CE source_city
sid = raw_full.iloc[:, C_SELLER].str.strip()      # AS seller_id

if CITIES:
    city_ok = city.str.strip().str.upper().isin(CITIES).to_numpy()
else:
    city_ok = np.ones(len(raw_full), dtype=bool)
id_ok = (sid.str.len() == 36).to_numpy()
found = sid.isin(loc_idx.index).to_numpy()
in_rng = sid.map(loc_idx["in_range"]).fillna(False).astype(bool).to_numpy()

# City is not an exclusion reason: other-city rows go to neither file
reason = np.select(
    [~id_ok, ~found, ~in_rng],
    ["seller_id blank / not 36 chars",
     "seller not in lat/long file or lat/long blank",
     "seller lat/long outside limit"],
    default="")

ok = city_ok & (reason == "")          # correct: filtered cities + inside lat/long limits
bad = city_ok & (reason != "")         # wrong: filtered cities + failed ID/lat/long checks

raw_full[bad].assign(exclusion_reason=reason[bad]).to_csv(
    "wrong_data.csv", index=False, encoding="utf-8-sig")
print(f"City-filtered rows: {city_ok.sum()} | Correct (with header): {ok.sum() + 1} | Wrong: {bad.sum()}")

# ---- Working raw: only rows that passed all filters ----
raw = pd.DataFrame({
    "vendor_tracking_id": raw_full.iloc[:, C_TRACK],          # B
    "seller_id": sid,                                          # AS
    "source_pincode": clean_pin(raw_full.iloc[:, C_PIN]),      # CG
})[ok]

rc = raw_full[ok].copy()          # correct rows, all raw columns (written at the end)
rc["_sid"] = sid[ok]
del raw_full

loc = loc[loc["in_range"]].drop(columns="in_range")

drr = raw.groupby("seller_id")["vendor_tracking_id"].count().rename("DRR")

# One pincode per seller = most frequent one in raw (ties -> smaller pincode)
pins = (raw.dropna(subset=["source_pincode"])
        .groupby(["seller_id", "source_pincode"]).size().reset_index(name="n")
        .sort_values(["seller_id", "n", "source_pincode"], ascending=[True, False, True])
        .drop_duplicates("seller_id")[["seller_id", "source_pincode"]])

hubs = pd.read_excel(HUBS)
hubs[["Source_Lat", "Source_Lng"]] = hubs[["Source_Lat", "Source_Lng"]].apply(pd.to_numeric, errors="coerce")
hubs = hubs.dropna(subset=["Source_Lat", "Source_Lng"])

# Serviceability: A = pincode, C = FM name. FM sheet first; FM-Embargo only for pincodes not in FM
svc = pd.read_excel(SERV, sheet_name=["FM", "FM-Embargo"], usecols=[0, 2], dtype=str)
def prep(d):
    d.columns = ["source_pincode", "FM"]
    d["source_pincode"], d["FM"] = clean_pin(d["source_pincode"]), d["FM"].str.strip()
    return d.dropna().drop_duplicates()
fm_s, emb_s = prep(svc["FM"]), prep(svc["FM-Embargo"])
emb_s = emb_s[~emb_s["source_pincode"].isin(fm_s["source_pincode"])]
fm_map = pd.concat([fm_s, emb_s], ignore_index=True)

# Facility mapper dump: B = FM name, Q = FM lng, R = FM lat (usecols returns file order: B, Q, R)
fmx = pd.read_csv(FMMAP, usecols=[1, 16, 17], dtype=str)
fmx.columns = ["FM", "FM_long", "FM_lat"]
fmx["FM"] = fmx["FM"].str.strip()
fmx[["FM_lat", "FM_long"]] = fmx[["FM_lat", "FM_long"]].apply(pd.to_numeric, errors="coerce")
fmx = fmx.dropna(subset=["FM", "FM_lat", "FM_long"]).drop_duplicates(subset="FM")

sel = drr.reset_index().merge(loc, on="seller_id", how="inner")

df = sel[["seller_id", "seller_lat", "seller_lng", "DRR"]].merge(
    hubs[["Source_Name", "Source_Lat", "Source_Lng"]], how="cross")
df["distance_km"] = hav(df.seller_lat, df.seller_lng, df.Source_Lat, df.Source_Lng).round(2)

df = df.sort_values(["seller_id", "distance_km"], kind="stable")
df["Source Rank"] = df.groupby("seller_id").cumcount() + 1
df["assigned_hub"] = np.where(df["Source Rank"] == 1, df["Source_Name"], "")

df = df.rename(columns={"Source_Name": "hub_name", "Source_Lat": "hub_lat", "Source_Lng": "hub_lng"})
df = df[["seller_id", "seller_lat", "seller_lng", "DRR", "hub_name", "hub_lat", "hub_lng",
         "distance_km", "assigned_hub", "Source Rank"]]

df.to_excel("seller_hub_mapping.xlsx", index=False)   # full output

# ---- Rank 1 file: source pincode + FM + FM coordinates/distance (>15 only) ----
r1 = df[df["Source Rank"] == 1].merge(pins, on="seller_id", how="left")

near = r1[r1["distance_km"] <= LIMIT].copy()
near["FM"] = near["assigned_hub"]                              # <=15: FM = assigned hub

far = r1[r1["distance_km"] > LIMIT].merge(fm_map, on="source_pincode", how="left")  # >15: one row per FM
far = far.merge(fmx, on="FM", how="left")
far["Distance_FM_to_Seller_km"] = hav(far.seller_lat, far.seller_lng, far.FM_lat, far.FM_long).round(2)

out = (pd.concat([near, far], ignore_index=True)
       .sort_values("seller_id", kind="stable").reset_index(drop=True))

# ---- Correct file: add mapping columns right after seller_id (AS) ----
m = out.copy()
far_m = m["distance_km"] > LIMIT                    # old seller -> assigned hub distance
m.loc[~far_m, "FM"] = ""                            # FM name only when hub distance > 15
has_fm = far_m & m["FM_lat"].notna()                # FM with coordinates found
m["hub_distance_km"] = m["distance_km"]             # keep original hub distance

m["_k"] = np.where(has_fm, m["Distance_FM_to_Seller_km"], np.inf)   # rank FMs by real FM distance
m["hub_lat"] = np.where(has_fm, m["FM_lat"], m["hub_lat"])
m["hub_lng"] = np.where(has_fm, m["FM_long"], m["hub_lng"])
m["distance_km"] = np.where(has_fm, m["Distance_FM_to_Seller_km"], m["distance_km"])

if not KEEP_ALL_FM:
    m = m.sort_values(["seller_id", "_k"], kind="stable").drop_duplicates("seller_id")  # closest FM only

m = m[["seller_id", "seller_lat", "seller_lng", "assigned_hub", "hub_lat", "hub_lng",
       "distance_km", "hub_distance_km", "FM"]].rename(columns={"seller_id": "_sid"})

rc = rc.merge(m, on="_sid", how="left").drop(columns="_sid")
new_cols = [c for c in m.columns if c != "_sid"]
base = [c for c in rc.columns if c not in new_cols]
rc = rc[base[:C_SELLER + 1] + new_cols + base[C_SELLER + 1:]]     # new columns start right after AS
rc.to_csv("correct_data.csv", index=False, encoding="utf-8-sig")
print(f"correct_data.csv rows (with header): {len(rc) + 1}")

# Write pincode as a real number so Excel XLOOKUP against numeric pincodes works
out["source_pincode"] = pd.to_numeric(out["source_pincode"], errors="coerce").astype("Int64")
out.to_excel("seller_hub_assigned_only.xlsx", index=False)

print(f">{LIMIT} sellers: {r1['distance_km'].gt(LIMIT).sum()} | "
      f"rows with no FM: {far['FM'].isna().sum()} | "
      f"FM names not in facility mapper: {(far['FM'].notna() & far['FM_lat'].isna()).sum()}")