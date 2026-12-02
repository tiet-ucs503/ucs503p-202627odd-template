# PRISM — From Merged Data to Model: Next Steps

*How this maps to a general ML/DS project: you've finished Data Understanding and the fusion part of
Data Preparation. Everything below is "the rest of Data Preparation" (Steps 1–3) and then Modeling →
Evaluation → Deployment (Steps 4–9).*

---

## Step 1: Exploratory Data Analysis (EDA)

**Why this step exists in every DS project:** You cannot model what you don't understand. Skipping EDA
is how people ship models trained on bugs — like the `DT_CEN_CD` trap we already caught. EDA is where
you catch the *next* ten bugs like that one, before they cost you a week of debugging a model that's
secretly learning from garbage.

**What to actually do:**
```python
merged.info()
merged.describe()

# Missingness per column — decide what's usable vs. too sparse
missing_pct = merged.isna().mean().sort_values(ascending=False)
print(missing_pct.head(30))

# Class balance of your target — this number determines your whole modeling strategy later
print(merged['is_aspirational'].value_counts(normalize=True))
# Expect ~17.5% positive (112/640) — this is an imbalanced classification problem, full stop.

# Correlation among numeric features — flags redundancy before it wastes model capacity
corr = merged.select_dtypes('number').corr()
```

**One PRISM-specific check to run here:** plot how many matched districts you have *per state*. If the
merge silently dropped most of one state (Jammu & Kashmir/Ladakh is the likely suspect, given the 2019
UT split we saw earlier), your model will underperform there specifically without you knowing why until
you look.

---

## Step 2: Data Cleaning

**Why:** merging doesn't make data "clean" — it just puts it in one table. Three problems are hiding in
your merged dataset right now that EDA in Step 1 will surface:

1. **Missing values** — different sources cover different districts (Census: 640, NFHS: ~632 matched, MPI:
   ~482 matched). Rows with partial coverage need a decision, not silent NaNs flowing into a model.
2. **Unit mismatch** — this is the one most people miss. **Census gives raw counts** (e.g. "Population:
   1,847,203," "Literates: 923,481"). **NFHS gives percentages** (e.g. "Literacy rate: 68.2%"). If you
   scale and cluster on raw counts and percentages together, the raw counts (much larger numbers) will
   dominate distance calculations even after `StandardScaler` — scaling normalizes variance, not meaning.
   **Convert every Census count to a rate before merging it into your feature set:**
   ```python
   merged['literacy_rate'] = merged['Literate'] / merged['Population']
   merged['sex_ratio'] = merged['Female'] / merged['Male']
   merged['urban_pct'] = merged['Population_Urban'] / merged['Population']
   # repeat for other count-based Census columns you plan to use
   ```
3. **Outliers** — check whether extreme values are real (a genuinely remote, sparsely populated district)
   or a data-entry error (a percentage of 400%, a negative population). Use IQR or z-score as a first
   pass, but **look at the actual row before dropping it** — in this domain, some extremes are exactly
   the policy-relevant signal you want, not noise.

**Missing-value strategy for a student project (keep it simple, matches your proposal's "validation over
polish" priority):**
```python
# Drop columns that are >40% missing — imputing them would be mostly fabrication
keep_cols = missing_pct[missing_pct < 0.4].index
merged_clean = merged[keep_cols]

# Median impute the rest — robust to outliers, defensible as a documented baseline choice
from sklearn.impute import SimpleImputer
imputer = SimpleImputer(strategy='median')
merged_clean[numeric_cols] = imputer.fit_transform(merged_clean[numeric_cols])
```

---

## Step 3: Feature Engineering & Selection

**Why:** you have roughly 230+ columns after the merge. Feeding all of them into a model is a mistake for
three reasons: (a) many are IDs/names that carry no signal (district codes, district names — keep these
for *joining results back*, not for modeling), (b) many are near-duplicates of each other (multiple NFHS
indicators that are really measuring the same underlying thing), and (c) with only ~600 rows total, too
many features relative to samples causes overfitting — models can "memorize" idiosyncrasies of 600 rows
instead of learning real patterns. This is the classic **curse of dimensionality**.

**What to do:**
```python
# Separate ID columns (keep for reporting) from feature columns (for modeling)
id_cols = ['District name', 'State name', 'District code']
feature_cols = [c for c in merged_clean.columns if c not in id_cols + ['is_aspirational']]

# Drop near-duplicate features (correlation pruning)
import numpy as np
corr_matrix = merged_clean[feature_cols].corr().abs()
upper = corr_matrix.where(np.triu(np.ones(corr_matrix.shape), k=1).astype(bool))
to_drop = [col for col in upper.columns if any(upper[col] > 0.95)]
feature_cols = [c for c in feature_cols if c not in to_drop]
```
A second, better round of feature selection happens *after* your first baseline model (Step 5) — use
Random Forest's feature importances to cut down to your top 20–30 most useful features. This also directly
serves your proposal's explainability goal: a shorter, cleaner feature list makes "top-3 reasons this
district was flagged" much more interpretable than picking 3 out of 200 correlated columns.

---

## Step 4: Unsupervised Modeling — Clustering

**Why clustering comes before classification in your pipeline:** it's *label-free* — it doesn't need the
Aspirational Districts list at all, so it gives you an early, independent read on whether your fused data
has real structure, before you commit to the harder supervised problem. This matches your proposal's
"time-to-value" principle directly.

```python
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.metrics import silhouette_score

X = merged_clean[feature_cols]
X_scaled = StandardScaler().fit_transform(X)

# Elbow + silhouette to choose k — don't just guess a number
for k in range(2, 8):
    labels = KMeans(n_clusters=k, random_state=42, n_init=10).fit_predict(X_scaled)
    print(k, silhouette_score(X_scaled, labels))

kmeans = KMeans(n_clusters=best_k, random_state=42, n_init=10)
merged_clean['cluster_kmeans'] = kmeans.fit_predict(X_scaled)

hier = AgglomerativeClustering(n_clusters=best_k)
merged_clean['cluster_hier'] = hier.fit_predict(X_scaled)

# Cross-check the two methods — there's no ground truth for clusters, so agreement between
# two different algorithms is your best sanity check that the structure is real, not an artifact
from sklearn.metrics import adjusted_rand_score
print(adjusted_rand_score(merged_clean['cluster_kmeans'], merged_clean['cluster_hier']))
```
**Then interpret the clusters** — compute each cluster's average value on key indicators and give them
real names ("high-deprivation / low-health-access," "moderate-income / infrastructure-gap," etc.). This
is what your proposal calls "generating interpretable zone labels," and it's genuinely useful even before
any classifier is trained.

---

## Step 5: Supervised Modeling — Classification

**Why start with Logistic Regression before Random Forest/SVM:** general ML practice is to always
establish a simple, interpretable **baseline** first. If Random Forest only beats Logistic Regression by
1%, that tells you the relationship in your data is mostly linear/simple — useful to know, and it stops
you from over-trusting a complex model that isn't actually adding value.

```python
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC

y = merged_clean['is_aspirational']

# Stratified k-fold, not a single train/test split — with only ~600 rows, one split is a noisy
# estimate; k-fold averages over multiple splits for a more reliable read on real performance
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

models = {
    'LogReg': LogisticRegression(class_weight='balanced', max_iter=1000),
    'RandomForest': RandomForestClassifier(class_weight='balanced', random_state=42),
    'SVM': SVC(class_weight='balanced'),
}
for name, model in models.items():
    scores = cross_val_score(model, X_scaled, y, cv=cv, scoring='f1')
    print(name, scores.mean(), scores.std())
```
**Then tune hyperparameters** on whichever model looks strongest, using `GridSearchCV` — but be
conservative on how many hyperparameters you search given your sample size; an exhaustive search over a
600-row dataset can itself overfit to the validation folds.

---

## Step 6: Evaluation

**Why not accuracy:** with ~17.5% positive class, a model that predicts "not aspirational" for every
single district gets ~82% accuracy while being completely useless. Use precision, recall, and F1 instead
— exactly as your proposal's §10 already anticipates.

**The more important question: which error type matters more here?**
- **False negative** (a genuinely deprived district *not* flagged): the district that most needs help
  gets missed. Given your project's stated higher-order goal — closing the gap between where aid goes and
  where it's needed — this is arguably the more costly error.
- **False positive** (a district flagged that isn't actually Aspirational): wastes some attention, but
  is less harmful to the people your project is trying to help.

This suggests **optimizing for recall on the positive class**, possibly even accepting lower precision,
and is worth stating explicitly in your report as a deliberate modeling choice, not just an evaluation
afterthought.

```python
from sklearn.metrics import classification_report, confusion_matrix
preds = best_model.predict(X_test)
print(classification_report(y_test, preds))
print(confusion_matrix(y_test, preds))
```

---

## Step 7: Explainability

```python
importances = pd.Series(rf.feature_importances_, index=feature_cols).sort_values(ascending=False)
```
**Caveat worth knowing:** Random Forest's built-in `feature_importances_` is biased toward high-cardinality
and correlated features — exactly the kind of thing Step 3's correlation pruning was meant to reduce, but
won't eliminate entirely. If you have time, `sklearn.inspection.permutation_importance` gives a more
trustworthy ranking, since it measures the actual drop in model performance when a feature is shuffled,
rather than an internal tree-splitting statistic.

---

## Step 8: Validation & Robustness (your proposal's §6.3)

Run your pipeline on **2–3 states first** (mix of high- and low-development ones), not the whole country,
before scaling up. This isn't just a proposal formality — it's a real engineering practice: it's far
cheaper to discover a bug when you're debugging 40 districts than when you're debugging 600. Compare
model-flagged districts against the ADP list, log mismatches, and only then run nationally.

A second, optional robustness check: does your flagged-district list change a lot if you drop a few
features and retrain? If yes, your model may be unstable / relying on noise rather than signal — worth
knowing before you present results as policy-actionable.

---

## Step 9: Deployment / Presentation

Covered in the earlier pipeline plan (Streamlit dashboard, single-command run). One addition here: write
a short **limitations section** into whatever you present — MPI data covers only 482/640 districts (PDF
extraction gaps), the "SDG India Index" was substituted with National MPI, NFHS match rate is ~99% but not
100%. A real deployed policy tool is expected to be honest about its blind spots — this is itself part of
your proposal's "explainable, not just accurate" goal, applied to the whole pipeline, not just individual
predictions.

---

## The loop, restated

If Step 6 (Evaluation) shows something weird — a feature dominating that shouldn't, a cluster that makes
no real-world sense, performance that's suspiciously perfect — the fix is almost never "try a fancier
model." It's going back to Step 1–3 and figuring out what the data is actually telling you that you
missed. Budget time for at least one full loop back through data preparation; treating this as a straight
line from merge → model → done is the most common way student ML projects quietly go wrong.
