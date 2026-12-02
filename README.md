# PRISM

**Poverty Risk Identification through Statistical Mapping**

A fused, validated, and explainable machine learning pipeline for identifying poverty and development zones across Indian districts.

* **Course:** UCS503 (Software Engineering), Thapar Institute of Engineering and Technology

* **Submitted to:** Dr. Jeelani Asif

* **GitHub Repository:** [https://github.com/Kushal1972/ucs503p-202627-PRISM](https://github.com/Kushal1972/ucs503p-202627-PRISM)

* **Project URL:** https://prism-26-27-3lysq3bcurtjujsh98t2ei.streamlit.app/ 

## Team

| Name | Roll No. | 
| ----- | ----- | 
| Amish Kapoor | 1024160005 | 
| Aryan Chaturvedi | 1024160009 | 
| Kushal | 1024160003 | 

## Overview

National and state averages obscure sharp inter-district disparities across literacy, household amenities, health, nutrition, and multidimensional poverty. **PRISM** integrates four unlinked public datasets at the district level—**Census of India 2011**, **National Family Health Survey-5 (NFHS-5)**, **NITI Aayog's National Multidimensional Poverty Index (MPI) 2023**, and the Government of India's **112-district Aspirational Districts Programme (ADP)** list—into an auditable, reproducible machine learning pipeline and interactive Streamlit dashboard.

Rather than relying on black-box scores or optimistic random splits, PRISM evaluates classification strictly under **five-fold state-held-out cross-validation (`GroupKFold` by state)**, explains individual district predictions using **out-of-fold TreeSHAP** (excluding imputed features from explanations), segments districts without labels using **K-Means clustering**, and provides a **caveated two-round MPI headcount forecast** through 2034.

> **Note:** A PRISM risk score measures statistical similarity to the observed Aspirational Districts Programme profile. It is a screening aid—not an official designation, a direct poverty measurement, or a substitute for local policy review.

## Pipeline Architecture

```
Raw Data Sources (Census 2011, NFHS-5, NITI Aayog MPI 2023, ADP 112 List)
        │
        ▼
Integrate        Normalised state__district composite key + 11 explicit overrides;
                 pivot NFHS-5 (73,632 long rows → 707 × 105); left join onto 640-district Census spine
        │
        ▼
Clean            Strip '%' strings, add mpi_available flag, median imputation with retained boolean mask
        │
        ▼
Engineer         Convert population/household counts to rates & sex ratios (224 numeric features)
        │
        ▼
Prune            Drop redundant features with |r| > 0.90 (224 → 168 features; 103 / 640 positive labels)
        │
        ├──────────────────┬──────────────────┬──────────────────┬──────────────────┐
        ▼                  ▼                  ▼                  ▼                  ▼
   K-Means            Random Forest         TreeSHAP           Forecast           Dashboard
(k = 3, label-free) (GroupKFold by state) (Out-of-fold top-3) (Proportional fall)  (Streamlit + Plotly)

```

## Key Results & Findings

* **Data Integration & Feature Matrix:**

  * Merged 4 unlinked sources onto the 640-district Census 2011 spine across 35 states and union territories (`build_results.py` enforces assertions on row, label, and feature counts).

  * Matched **103 of 112** official ADP districts (16.1% positive prevalence; 9 districts were created or renamed post-2011).

  * Pruned 56 collinear features ($\vert{}r\vert{} > 0.90$) to produce a final **640 × 168** matrix (82 Census, 82 NFHS-5, 4 MPI).

* **State-Held-Out Classification (`GroupKFold(5)` by State):**

  * **Balanced Random Forest (300 trees):** Achieves **0.397 Average Precision (AP)** (vs. 0.161 random baseline) and **0.757 ROC-AUC**, outperforming L2 Logistic Regression (0.267 AP) and Gradient Boosting (0.367 AP) on identical folds.

  * **Validation Honesty:** A standard stratified random split inflates AP to **0.539** due to within-state leakage; state-held-out validation measures true cross-state generalisation.

  * **Operating Threshold (0.35):** Flags 161 districts and recovers **63 of 103** matched official districts (**61.2% recall**, **39.1% precision**).

* **Signal Attribution & Explainability:**

  * **Ablation & SHAP:** Census indicators carry **58.0%** of total mean $\vert{}\text{SHAP}\vert{}$, NFHS-5 carries **40.5%**, and MPI contributes **1.5%**. Removing MPI features leaves performance unchanged (**0.410 AP**), confirming the model learns from underlying amenities, education, and health indicators rather than restating a poverty index.

  * Top drivers include clean cooking fuel (LPG/PNG households), women overweight/obese prevalence, graduate and secondary education rates, and household bathing/telecom access.

* **Unsupervised Clustering (`K-Means, k = 3`):**

  * Segments districts without labels into **Tribal-majority belt** (163 districts), **Higher deprivation, mixed communities** (193 districts), and **Lower deprivation** (284 districts).

  * **89% (92 of 103)** of matched official ADP districts fall into the two higher-deprivation clusters (silhouette score = 0.20, reflecting a continuous development spectrum).

* **Poverty Headcount Forecast (460 Districts):**

  * Evaluates five models between NFHS-4 (\~2016) and NFHS-5 (\~2020.5) under state-held-out folds.

  * Selects the parsimonious **proportional-fall model** ($r = 0.58$ per 4.5-year step; **4.14 percentage points RMSE**, $R^2 = 0.860$), projecting mean district MPI headcount from **23.9% (2016)** and **13.8% (2020)** to **8.0% (2025)**, **4.7% (2030)**, and **2.7% (2034)** with widening 80% uncertainty bands.

## Tech Stack

* **Data Processing & Numerics:** Python, `pandas`, `NumPy`

* **Machine Learning & Explainability:** `scikit-learn` (K-Means, Random Forest, Gradient Boosting, Logistic Regression, Ridge, PCA, `GroupKFold`), `shap` (TreeExplainer)

* **Geospatial & Visualization:** `Shapely` (GeoJSON boundary simplification), `Plotly`, `Altair`, `Matplotlib`, `Seaborn`

* **Application & Deployment:** `Streamlit` (precomputed CSV/JSON/GeoJSON artifacts for instant startup)

## Repository Structure

```
PRISM_final/
├── dashboard/
│   ├── .streamlit/
│   │   └── config.toml                         # Streamlit theme and server configuration
│   ├── data/
│   │   ├── raw/                                # Source CSV datasets
│   │   │   ├── India.csv                       # NFHS-5 district-level indicators (73,632 rows)
│   │   │   ├── india-districts-census-2011.csv # Census 2011 district spine (640 rows)
│   │   │   ├── mpi_district_2023_extracted.csv # NITI Aayog National MPI 2023 (638 rows)
│   │   │   └── aspirational_districts_112.csv  # Official 112 Aspirational Districts list
│   │   ├── districts.geojson                   # Simplified district boundaries (591 / 640 matched)
│   │   ├── forecast.csv                        # District-level MPI headcount projections (2025–2034)
│   │   ├── forecast_meta.json                  # Forecast model comparison metrics and parameters
│   │   ├── prism_meta.json                     # Pipeline metadata, fold metrics, and SHAP summaries
│   │   └── prism_results.csv                   # Final 640-district scores, clusters, flags, and top-3 SHAP reasons
│   ├── app.py                                  # 7-section interactive Streamlit dashboard
│   ├── build_forecast.py                       # Two-round MPI forecasting pipeline (1% selection rule)
│   ├── build_map.py                            # District GeoJSON boundary matching & simplification
│   ├── build_results.py                        # End-to-end ETL, feature engineering, clustering, RF & SHAP
│   ├── requirements.txt                        # Runtime dependencies for the Streamlit dashboard
│   ├── requirements-build.txt                  # Full modeling & geospatial build dependencies
│   └── README.md                               # Dashboard-specific documentation
├── docs/
│   ├── PRISM_Data_Pipeline_Plan.md             # Data schema, key normalisation, and imputation design
│   └── PRISM_Next_Steps.md                     # Future roadmap and validation extensions
├── notebooks/
│   ├── PRISM_District_Match_Diagnostic.ipynb   # State-by-state entity resolution & match audit
│   ├── PRISM_modeling_cells.ipynb              # Clustering, classification, ablation, and SHAP experiments
│   └── PRISM_forecast_cells.ipynb              # Two-round MPI forecasting experiments
└── README.md

```

## Getting Started

### 1. Run the Interactive Dashboard

Precomputed outputs (`prism_results.csv`, `forecast.csv`, `districts.geojson`, and metadata JSONs) are bundled in `dashboard/data/`, allowing the app to launch immediately without retraining models.

**Windows (PowerShell):**

```
cd dashboard
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py

```

**macOS / Linux:**

```
cd dashboard
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py

```

The dashboard provides seven interactive views: **Map**, **Find a district**, **Forecast**, **States**, **District groups**, **How far to trust it**, and **Data and limits**.

### 2. Rebuild Pipeline Artifacts from Scratch

To regenerate all modeling, forecasting, and geospatial outputs from the raw CSVs (`random_state = 42`):

```
cd dashboard
pip install -r requirements-build.txt
python build_results.py    # Integrates raw data, asserts 640 rows / 103 positives / 168 features, runs K-Means, RF & SHAP
python build_forecast.py   # Evaluates 5 forecast models on 460 districts and generates 2025–2034 projections
python build_map.py        # Matches and simplifies district GeoJSON boundaries (591 / 640 matched)

```

## Limitations & Scope

* **Proxy Target & Historical Baseline:** The ADP list reflects administrative selection rather than an independent poverty ground truth, and 9 post-2011 districts cannot be matched to the Census 2011 spine.

* **Within-State Relative Lag:** Because models are evaluated across unseen states using absolute national indicators, districts in relatively developed states (e.g., Maharashtra, Tamil Nadu, Punjab) that lag behind their own state averages are not flagged.

* **Associative Explanations:** Out-of-fold TreeSHAP values quantify feature contributions to model predictions and do not establish causal relationships.

## License

Academic project developed for **UCS503 (Software Engineering)** at **Thapar Institute of Engineering and Technology** (Academic Session 2026–2027). Not licensed for external redistribution unless stated otherwise by the authors.
