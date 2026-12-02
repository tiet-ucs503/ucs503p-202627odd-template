"""PRISM results builder.

Reproduces the notebook pipeline end-to-end and writes data/prism_results.csv.
Run:  python build_results.py
"""
import re, sys, json, warnings
import numpy as np, pandas as pd
from pathlib import Path
warnings.filterwarnings("ignore")

from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold
from sklearn.metrics import average_precision_score, roc_auc_score, precision_recall_curve
import shap

HERE = Path(__file__).parent
RAW = HERE / "data" / "raw"
OUT = HERE / "data"
RECALL_TARGET = 0.60


def norm(s):
    s = str(s).strip().lower()
    s = re.sub(r"[^a-z0-9 ]", "", s)
    return re.sub(r"\s+", " ", s).strip()


# ------------------------------------------------------------------ 1. load + merge
census = pd.read_csv(RAW / "india-districts-census-2011.csv")
census["district_key"] = census["District name"].apply(norm)
census["state_key"] = census["State name"].apply(norm)
census["dkey"] = census["state_key"] + "__" + census["district_key"]

india = pd.read_csv(RAW / "India.csv", low_memory=False)
india["district_key"] = india["District"].apply(norm)
india["state_key"] = india["State"].apply(norm)
india_wide = india.pivot_table(index=["state_key", "district_key"], columns="Indicator",
                               values="NFHS 5", aggfunc="first").reset_index()
india_wide["dkey"] = india_wide["state_key"] + "__" + india_wide["district_key"]
key_cols = ["State", "District", "state_key", "district_key", "dkey"]
india_wide = india_wide.dropna(subset=[c for c in india_wide.columns if c not in key_cols], how="all")
india_wide["_nn"] = india_wide.notna().sum(axis=1)
india_wide = (india_wide.sort_values("_nn", ascending=False)
              .drop_duplicates("dkey", keep="first").drop(columns="_nn"))

merged = census.merge(india_wide, on="dkey", how="left", suffixes=("_census", "_nfhs"))

mpi = pd.read_csv(RAW / "mpi_district_2023_extracted.csv")
mpi["state_key"] = mpi["state"].apply(norm)
mpi["district_key"] = mpi["district"].apply(norm)
mpi["dkey"] = mpi["state_key"] + "__" + mpi["district_key"]
merged = merged.merge(mpi, on="dkey", how="left", suffixes=("", "_mpi"))

# ------------------------------------------------------------------ 2. labels
adp = pd.read_csv(RAW / "aspirational_districts_112.csv")
adp["dkey"] = adp["state"].apply(norm) + "__" + adp["district"].apply(norm)
overrides = {
    "bihar__purnea": "bihar__purnia", "jharkhand__hazaribag": "jharkhand__hazaribagh",
    "punjab__ferozepur": "punjab__firozpur", "rajasthan__dholpur": "rajasthan__dhaulpur",
    "uttar pradesh__shravasti": "uttar pradesh__shrawasti", "uttarakhand__haridwar": "uttarakhand__hardwar",
    "madhya pradesh__khandwa": "madhya pradesh__khandwa east nimar",
    "chhattisgarh__kanker": "chhattisgarh__uttar bastar kanker",
    "chhattisgarh__dantewada": "chhattisgarh__dakshin bastar dantewada",
    "gujarat__dahod": "gujarat__dohad", "andhra pradesh__ysr kadapa": "andhra pradesh__ysr",
}
adp["dkey"] = adp["dkey"].replace(overrides)
merged["is_aspirational"] = merged["dkey"].isin(adp["dkey"]).astype(int)
unmatched_adp = adp.loc[~adp["dkey"].isin(merged["dkey"]), ["state", "district"]]

# ------------------------------------------------------------------ 3. clean
for col in ["headcount_ratio_nfhs4", "intensity_nfhs4", "headcount_ratio_nfhs5", "intensity_nfhs5"]:
    merged[col] = pd.to_numeric(merged[col].astype(str).str.rstrip("%"), errors="coerce")
merged["mpi_available"] = merged["mpi_nfhs5"].notna().astype(int)
merged = merged.drop(columns=["state"], errors="ignore")

numeric_cols = merged.select_dtypes(include="number").columns.tolist()
numeric_cols.remove("is_aspirational")
allnan = [c for c in numeric_cols if merged[c].isna().all()]
merged = merged.drop(columns=allnan)
numeric_cols = [c for c in numeric_cols if c not in allnan]
missing_mask = merged[numeric_cols].isna()                      # remembered for explanations
merged[numeric_cols] = merged[numeric_cols].fillna(merged[numeric_cols].median())

merged = merged.rename(columns={"Housholds_with_Electric_Lighting": "Households_with_Electric_Lighting"})
missing_mask = missing_mask.rename(columns={"Housholds_with_Electric_Lighting": "Households_with_Electric_Lighting"})

pop_count_cols = [
    "Male", "Female", "Literate", "Male_Literate", "Female_Literate", "SC", "Male_SC", "Female_SC",
    "ST", "Male_ST", "Female_ST", "Workers", "Male_Workers", "Female_Workers", "Main_Workers",
    "Marginal_Workers", "Non_Workers", "Cultivator_Workers", "Agricultural_Workers",
    "Household_Workers", "Other_Workers", "Hindus", "Muslims", "Christians", "Sikhs", "Buddhists",
    "Jains", "Others_Religions", "Religion_Not_Stated", "Below_Primary_Education", "Primary_Education",
    "Middle_Education", "Secondary_Education", "Higher_Education", "Graduate_Education",
    "Other_Education", "Literate_Education", "Illiterate_Education", "Age_Group_0_29",
    "Age_Group_30_49", "Age_Group_50",
]
household_count_cols = [c for c in merged.columns if "Household" in c and c not in ("Households", "Household_Workers")]
power_parity_cols = [c for c in merged.columns if c.startswith("Power_Parity_")]
rate_frames = []
for col in pop_count_cols:
    if col in merged.columns:
        rate_frames.append(pd.Series(merged[col] / merged["Population"] * 100, name=col + "_rate"))
for col in household_count_cols + power_parity_cols:
    if col in merged.columns:
        rate_frames.append(pd.Series(merged[col] / merged["Households"] * 100, name=col + "_rate"))
merged["sex_ratio"] = merged["Female"] / merged["Male"] * 1000
merged = pd.concat([merged] + rate_frames, axis=1)
merged = merged.drop(columns=[c for c in pop_count_cols + household_count_cols + power_parity_cols if c in merged.columns])
merged = merged.drop(columns=["Total_Education", "Total_Power_Parity"], errors="ignore")
merged = merged.copy()

assert merged.shape[0] == 640, merged.shape
assert merged["is_aspirational"].sum() == 103, merged["is_aspirational"].sum()

# ------------------------------------------------------------------ 4. features
id_like = ["District code", "District name", "State name", "District", "State", "dkey", "district_key",
           "district_key_census", "district_key_nfhs", "state_key", "state_key_census", "state_key_nfhs",
           "district", "state", "district_key_mpi", "state_key_mpi",
           "is_aspirational", "cluster_kmeans", "cluster_hier", "risk_score", "flagged"]
feature_cols = [c for c in merged.select_dtypes("number").columns if c not in id_like]
X = merged[feature_cols]
corr = X.corr().abs()
upper = corr.where(np.triu(np.ones(corr.shape), k=1).astype(bool))
X_pruned = X.drop(columns=[c for c in upper.columns if (upper[c] > 0.9).any()])
print("pruned feature matrix:", X_pruned.shape)
assert X_pruned.shape == (640, 168), X_pruned.shape

# ------------------------------------------------------------------ 5. clusters (label-free)
clustering_features = [
    "headcount_ratio_nfhs4", "intensity_nfhs4", "intensity_nfhs5", "mpi_available",
    "Literate_rate", "Workers_rate", "Households_with_Electric_Lighting_rate",
    "Having_bathing_facility_Total_Households_rate",
    "Location_of_drinking_water_source_Within_the_premises_Households_rate",
    "sex_ratio", "ST_rate", "SC_rate",
]
Xc = StandardScaler().fit_transform(merged[clustering_features])
merged["cluster_kmeans"] = KMeans(n_clusters=3, random_state=42, n_init=10).fit_predict(Xc)

# ------------------------------------------------------------------ 6. honest risk score + SHAP
y = merged["is_aspirational"]
groups = merged["State name"]
oof = np.zeros(len(X_pruned))
shap_oof = np.zeros(X_pruned.shape)

for tr, te in GroupKFold(n_splits=5).split(X_pruned, y, groups):
    rf = RandomForestClassifier(n_estimators=300, class_weight="balanced", random_state=42, n_jobs=-1)
    rf.fit(X_pruned.iloc[tr], y.iloc[tr])
    oof[te] = rf.predict_proba(X_pruned.iloc[te])[:, 1]
    sv = shap.TreeExplainer(rf).shap_values(X_pruned.iloc[te])
    sv = np.asarray(sv)
    if sv.ndim == 3:                       # (n, features, classes) in recent shap
        sv = sv[:, :, 1]
    shap_oof[te] = sv

ap = average_precision_score(y, oof)
auc = roc_auc_score(y, oof)
print(f"state-held-out RF: AP={ap:.3f}  AUC={auc:.3f}  (random AP={y.mean():.3f})")

prec, rec, thr = precision_recall_curve(y, oof)
ok = np.where(rec[:-1] >= RECALL_TARGET)[0]
threshold = float(thr[ok[-1]])                   # highest threshold that still reaches the recall target
flagged = (oof >= threshold).astype(int)
tp = int(((flagged == 1) & (y == 1)).sum())
print(f"threshold={threshold:.3f}  flagged={flagged.sum()}  recall={tp / y.sum():.3f}  precision={tp / flagged.sum():.3f}")

merged["risk_score"] = oof
merged["flagged"] = flagged
merged["state_rank"] = merged.groupby("State name")["risk_score"].rank(ascending=False, method="first").astype(int)
merged["national_rank"] = merged["risk_score"].rank(ascending=False, method="first").astype(int)

# ------------------------------------------------------------------ 7. readable reasons
def pretty(name):
    n = name
    n = re.sub(r"\b(\d{1,2})(?=\s*\(|\s*$|,)", "", n)           # footnote digits
    n = re.sub(r"_rate$", "", n).replace("_", " ")
    n = re.sub(r"\s+", " ", n).strip()
    return n

LABELS = {
    "Literate_rate": "Literacy rate (Census)",
    "Workers_rate": "Share of population working (Census)",
    "sex_ratio": "Sex ratio (females per 1,000 males, Census)",
    "ST_rate": "Scheduled Tribe share (Census)",
    "SC_rate": "Scheduled Caste share (Census)",
    "headcount_ratio_nfhs4": "Multidimensional poverty headcount, NFHS-4 (%)",
    "headcount_ratio_nfhs5": "Multidimensional poverty headcount, NFHS-5 (%)",
    "intensity_nfhs4": "Poverty intensity, NFHS-4 (%)",
    "intensity_nfhs5": "Poverty intensity, NFHS-5 (%)",
    "mpi_nfhs4": "MPI score, NFHS-4", "mpi_nfhs5": "MPI score, NFHS-5",
}
def label(c):
    if c in LABELS:
        return LABELS[c]
    if c.endswith("_rate"):                       # Census count converted to a rate in step 3
        return pretty(c) + " (Census, %)"
    if re.match(r"^(Condom|Pill|IUD|Injectables|Female sterilization|Male sterilization)", c):
        return "Family planning: " + pretty(c)
    return pretty(c)

medians = X_pruned.median()
# direction: does the district sit above/below the national median on this feature
cols = list(X_pruned.columns)
miss = missing_mask.reindex(columns=cols).fillna(False).values
skip = {"mpi_available"}
reasons = []
for i in range(len(X_pruned)):
    contrib = shap_oof[i].copy()
    for j, c in enumerate(cols):
        if c in skip or miss[i, j]:                 # never explain with imputed or artefact values
            contrib[j] = -np.inf
    top = np.argsort(contrib)[::-1][:3]
    parts = []
    for j in top:
        if not np.isfinite(contrib[j]) or contrib[j] <= 0:
            continue
        v, m = X_pruned.iloc[i, j], medians.iloc[j]
        arrow = "above" if v > m else "below"
        parts.append(f"{label(cols[j])}: {v:.1f} ({arrow} national median {m:.1f})")
    reasons.append(parts)

for k in range(3):
    merged[f"reason_{k + 1}"] = [r[k] if len(r) > k else "" for r in reasons]

# ------------------------------------------------------------------ 8. export
cluster_profile = merged.groupby("cluster_kmeans")[["headcount_ratio_nfhs4", "Literate_rate",
                                                    "Households_with_Electric_Lighting_rate",
                                                    "ST_rate", "SC_rate"]].mean().round(1)
print(cluster_profile)
print(pd.crosstab(merged["cluster_kmeans"], merged["is_aspirational"]))

out = merged[["State name", "District name", "is_aspirational", "cluster_kmeans", "risk_score", "flagged",
              "state_rank", "national_rank", "mpi_available",
              "Literate_rate", "headcount_ratio_nfhs5", "headcount_ratio_nfhs4", "Households_with_Electric_Lighting_rate",
              "ST_rate", "SC_rate", "reason_1", "reason_2", "reason_3"]].copy()
out.columns = ["state", "district", "is_aspirational", "cluster", "risk_score", "flagged",
               "state_rank", "national_rank", "mpi_available",
               "literacy_rate", "mpi_headcount_pct", "mpi_headcount_nfhs4_pct", "electricity_pct", "st_pct", "sc_pct",
               "reason_1", "reason_2", "reason_3"]
# the MPI-derived column is only meaningful where MPI exists
out.loc[out["mpi_available"] == 0, ["mpi_headcount_pct", "mpi_headcount_nfhs4_pct"]] = np.nan
out["risk_score"] = out["risk_score"].round(4)
for c in ["literacy_rate", "mpi_headcount_pct", "mpi_headcount_nfhs4_pct", "electricity_pct", "st_pct", "sc_pct"]:
    out[c] = out[c].round(1)
out.sort_values("risk_score", ascending=False).to_csv(OUT / "prism_results.csv", index=False)

meta = {
    "n_districts": int(len(out)), "n_adp": int(y.sum()), "n_features": int(X_pruned.shape[1]),
    "ap": round(ap, 3), "auc": round(auc, 3), "random_ap": round(float(y.mean()), 3),
    "threshold": round(threshold, 4), "n_flagged": int(flagged.sum()),
    "recall": round(tp / y.sum(), 3), "precision": round(tp / flagged.sum(), 3),
    "adp_unmatched": unmatched_adp.assign(label=lambda d: d.state + " / " + d.district)["label"].tolist(),
    "mpi_coverage": int(merged["mpi_available"].sum()),
}
(OUT / "prism_meta.json").write_text(json.dumps(meta, indent=2))
print(json.dumps(meta, indent=2))
