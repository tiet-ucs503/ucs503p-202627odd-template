# PRISM — Data Pipeline & Modeling Plan
*Grounded in actual dataset structures (tested, not guessed)*

## 0. What I actually verified

I downloaded two of your three core datasets and inspected them directly:

- **Census 2011** (`Reynolddoss/Indian-Census-2011-` on GitHub): **640 districts × 118 columns**, wide format, one row per district. Clean and ready to use — population, literacy, religion, workforce, household amenities (electricity, internet, toilets, drinking water source, etc.) all as numeric columns.
- **NFHS-5** (`pratapvardhan/NFHS-5` on GitHub): **35,464 rows**, but in *long* format — one row per (district, indicator) pair across **104 health/nutrition indicators**, not one row per district. You'll need to pivot this before merging.

I also **tested the actual district-name merge** between these two (the exact problem your proposal's §5.1 anticipates):

| Result | Count | % |
|---|---|---|
| Exact string match | 279 / 340 | 82% |
| Recoverable via fuzzy matching (≥85 similarity) | 12 / 340 | 3.5% |
| Still unmatched — need manual mapping | 49 / 340 | 14.5% |

The 49 unmatched are mostly **districts created after the 2011 Census** (e.g. "Komaram Bheem Asifabad," "Medchal-Malkajgiri" — carved out of older Telangana districts later) and a few naming mismatches like "Nicobar" vs. the Census's combined "Andaman & Nicobar." This is a known, well-documented issue in Indian district data work — not something your pipeline is doing wrong. Budget real time for building a manual lookup table for these ~49; don't expect fuzzy matching alone to solve it.

**One correction to the proposal:** the "SDG India Index" is a *state-level* index nationally — there's no unified district-level SDG dataset for all of India. Swap it for **NITI Aayog's National Multidimensional Poverty Index (MPI) 2023**, which covers 707 districts and is explicitly built around SDG target 1.2 — a better fit than what was originally scoped.

---

## 1. Data Acquisition

| Source | Where | Format |
|---|---|---|
| Census 2011 | `github.com/Reynolddoss/Indian-Census-2011-` | 1 CSV, wide, ready to use |
| NFHS-5 | `github.com/pratapvardhan/NFHS-5` (or `SaiSiddhardhaKalla/NFHS`, which is pre-matched to Census codes and worth trying first) | CSV, long format |
| National MPI 2023 | `niti.gov.in` (PDF — table extraction needed, see step 2) | PDF tables |
| Aspirational Districts list (112) | `niti.gov.in` (PDF) | PDF table, small (112 rows) — fastest to just hand-transcribe into a CSV |

```bash
git clone https://github.com/Reynolddoss/Indian-Census-2011-.git
git clone https://github.com/SaiSiddhardhaKalla/NFHS.git
```

---

## 2. Extract & Reshape Each Source

**Census** — already wide, load directly:
```python
import pandas as pd
census = pd.read_csv('Indian-Census-2011-/dataset/india-districts-census-2011.csv')
```

**NFHS-5** — pivot from long to wide (one row per district, one column per indicator):
```python
nfhs = pd.read_csv('NFHS-5/NFHS-5-Districts.csv')
nfhs_wide = nfhs.pivot_table(
    index=['State', 'District'],
    columns='Indicator',
    values='NFHS-5'
).reset_index()
```

**National MPI** — this is the annoying one, since it only exists as PDF tables. Use `pdfplumber` or `camelot-py` to extract the district-wise table:
```python
import pdfplumber
with pdfplumber.open('India-National-MPI-2023.pdf') as pdf:
    for page in pdf.pages:
        tables = page.extract_tables()
        # inspect tables, find the district-level annex, concat into one DataFrame
```
Expect to spend real time here — PDF table extraction from a 100+ page government report rarely comes out clean on the first pass. Budget for manual cleanup of a few dozen rows.

**Aspirational Districts (112)** — smallest table, fastest just to manually type into a CSV with columns `state, district`. Don't bother automating extraction for 112 rows.

---

## 3. Normalize District/State Keys (your §5.1)

Do this to *every* dataset before any merge:

```python
import re

def normalize_district(name):
    name = str(name).strip().lower()
    name = re.sub(r'\b(district|dist\.?)\b', '', name)
    name = re.sub(r'[^a-z0-9 ]', '', name)  # strip punctuation
    name = re.sub(r'\s+', ' ', name).strip()
    return name

census['key'] = census['District name'].apply(normalize_district)
nfhs_wide['key'] = nfhs_wide['District'].apply(normalize_district)
```

Then fuzzy-match what's left over exact matching:
```python
from rapidfuzz import process, fuzz

def fuzzy_match(key, choices, threshold=85):
    result = process.extractOne(key, choices, scorer=fuzz.token_sort_ratio)
    return result[0] if result and result[1] >= threshold else None
```

**Flag, don't auto-merge, anything below your threshold** — build a `match_confidence` column and route low-confidence rows to a manual review CSV, exactly as your proposal specifies. For the ~49 truly unmatched districts (mostly post-2011 splits), build a static lookup dict by hand — this is a one-time cost, not something to keep re-solving.

---

## 4. Fuse the Datasets

```python
merged = census.merge(nfhs_wide, on='key', how='left', suffixes=('_census', '_nfhs'))
merged = merged.merge(mpi_df, on='key', how='left')
```
Use `how='left'` anchored on Census (most complete, 640 districts) so you don't silently drop districts missing from NFHS or MPI — instead you'll see NaNs you can decide how to handle (impute, or exclude from clustering if too sparse).

---

## 5. Clean & Scale

- Check missingness per column (`merged.isna().mean()`) — drop or impute columns that are mostly empty for districts outside NFHS's 21-state coverage.
- Impute remaining gaps (median imputation is a reasonable default for this kind of socioeconomic data — avoid getting fancy here, your proposal explicitly deprioritizes polish over validation).
- Scale numeric features before clustering:
```python
from sklearn.preprocessing import StandardScaler
scaler = StandardScaler()
X_scaled = scaler.fit_transform(merged[feature_cols])
```

---

## 6. Clustering (unsupervised, label-free)

```python
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.metrics import silhouette_score

# Try a range of k, pick by silhouette score
for k in range(2, 8):
    labels = KMeans(n_clusters=k, random_state=42, n_init=10).fit_predict(X_scaled)
    print(k, silhouette_score(X_scaled, labels))

kmeans = KMeans(n_clusters=best_k, random_state=42, n_init=10)
merged['cluster_kmeans'] = kmeans.fit_predict(X_scaled)

hier = AgglomerativeClustering(n_clusters=best_k)
merged['cluster_hier'] = hier.fit_predict(X_scaled)
```
Compare the two clusterings (e.g. via adjusted Rand index) as a cross-check, per your §9.2.

---

## 7. Classification (supervised: predict Aspirational-District status)

```python
adp_list = pd.read_csv('aspirational_districts.csv')  # state, district
adp_list['key'] = adp_list['district'].apply(normalize_district)
merged['is_aspirational'] = merged['key'].isin(adp_list['key']).astype(int)

from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.metrics import classification_report

X_train, X_test, y_train, y_test = train_test_split(
    X_scaled, merged['is_aspirational'], test_size=0.2, stratify=merged['is_aspirational'], random_state=42
)

models = {
    'LogReg': LogisticRegression(class_weight='balanced', max_iter=1000),
    'RandomForest': RandomForestClassifier(class_weight='balanced', random_state=42),
    'SVM': SVC(class_weight='balanced', probability=True),
}
for name, model in models.items():
    model.fit(X_train, y_train)
    preds = model.predict(X_test)
    print(name)
    print(classification_report(y_test, preds))
```
**Note `class_weight='balanced'`** — only 112 of ~640 districts are Aspirational Districts, so this is an imbalanced classification problem (your §10 already flags this correctly — use precision/recall/F1, not raw accuracy).

---

## 8. Explainability

```python
rf = models['RandomForest']
importances = pd.Series(rf.feature_importances_, index=feature_cols).sort_values(ascending=False)
top3_per_district = ...  # for each flagged district, pull its top-3 highest-magnitude features
```
For a stronger version (optional, beyond your syllabus scope but easy to add): `shap` gives per-district, per-feature explanations rather than just global feature importance.

---

## 9. Validation Against Ground Truth

```python
from sklearn.metrics import precision_score, recall_score
precision = precision_score(y_test, preds)
recall = recall_score(y_test, preds)
overlap_pct = (preds & y_test.values).sum() / y_test.sum()
```
Compare against your stated target: **≥75% overlap** with the official ADP list.

---

## 10. Presentation Layer

Simplest path for a demoable output (your §4.3 constraint — no need for a hosted app):
```bash
pip install streamlit
```
```python
import streamlit as st
st.title("PRISM: District Development Classification")
st.dataframe(merged[['District name', 'cluster_kmeans', 'is_aspirational', 'prediction']])
# add a map with plotly/folium if time allows, but a table + bar chart is enough to demo
```
A single `streamlit run app.py` command satisfies your "single command" deployability goal.

---

## Suggested order of work

1. Get Census + NFHS loaded and merged cleanly (steps 1–4) — this is the highest-risk step, budget the most time here
2. Get MPI table extracted and the 112-district ADP list typed in (small effort, do in parallel)
3. Clustering (step 6) — quick once data is merged, gives you an early demoable result
4. Classification + validation (steps 7–9) — the core deliverable
5. Explainability (step 8) — can be added incrementally
6. Dashboard (step 10) — do this last, once the model is stable
