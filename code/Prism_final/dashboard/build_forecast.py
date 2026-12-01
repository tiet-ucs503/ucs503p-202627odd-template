"""Poverty forecast.  Reads data/prism_results.csv, writes data/forecast.csv and data/forecast_meta.json.

Idea: districts have two MPI measurements (NFHS-4, ~2016, and NFHS-5, ~2020.5; step = 4.5 years).
Learn how a district's headcount ratio moves from one round to the next, check that on held-out STATES,
then apply the same step again to project ahead.
Run:  python build_forecast.py
"""
import json, warnings
import numpy as np, pandas as pd
from pathlib import Path
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
warnings.filterwarnings("ignore")

DATA = Path(__file__).parent / "data"
STEP, BASE_YEAR = 4.5, 2020.5
CTX = ["literacy_rate", "electricity_pct", "st_pct", "sc_pct"]

res = pd.read_csv(DATA / "prism_results.csv")
d = res.dropna(subset=["mpi_headcount_pct", "mpi_headcount_nfhs4_pct"]).reset_index(drop=True)
y = d["mpi_headcount_pct"].values
H4 = d["mpi_headcount_nfhs4_pct"].values
X = d[["mpi_headcount_nfhs4_pct"] + CTX].values
groups = d["state"].values
print("districts with both rounds:", len(d))

# ---------- state-held-out validation ----------
def cv_predict(make):
    out = np.zeros(len(d))
    for tr, te in GroupKFold(n_splits=5).split(X, y, groups):
        out[te] = make(tr, te)
    return np.clip(out, 0, 100)

def persistence(tr, te):  return H4[te]
def proportional(tr, te):
    r = y[tr].sum() / H4[tr].sum()
    return H4[te] * r
def sk(model):
    return lambda tr, te: model().fit(X[tr], y[tr]).predict(X[te])

candidates = {
    "No change (persistence)": persistence,
    "Same proportional fall everywhere": proportional,
    "Ridge regression": sk(lambda: make_pipeline(StandardScaler(), Ridge(alpha=3.0))),
    "Random forest": sk(lambda: RandomForestRegressor(300, min_samples_leaf=5, random_state=42, n_jobs=-1)),
    "Gradient boosting": sk(lambda: GradientBoostingRegressor(n_estimators=150, max_depth=2, learning_rate=0.05,
                                                              subsample=0.8, random_state=42)),
}
rows, preds = [], {}
for name, fn in candidates.items():
    p = cv_predict(fn); preds[name] = p
    rows.append({"model": name, "rmse": float(np.sqrt(mean_squared_error(y, p))),
                 "mae": float(mean_absolute_error(y, p)), "r2": float(r2_score(y, p))})
    print(f"{name:36s} RMSE={rows[-1]['rmse']:.2f}  MAE={rows[-1]['mae']:.2f}  R2={rows[-1]['r2']:.3f}")

# the forecast needs a model that can be applied repeatedly and still behave when headcount gets small,
# so only the smooth models are eligible; pick the better of those on held-out RMSE
eligible = ["Same proportional fall everywhere", "Ridge regression"]
best = min((r for r in rows if r["model"] in eligible), key=lambda r: r["rmse"])
simple = next(r for r in rows if r["model"] == "Same proportional fall everywhere")
# prefer the simpler model unless the flexible one is clearly (>1%) better
best = simple["model"] if simple["rmse"] <= 1.01 * best["rmse"] else best["model"]
print("chosen for projection:", best)
resid_sd = float(np.std(y - preds[best]))

# ---------- fit on everything and project ----------
def step_fn(name):
    if name == "Ridge regression":
        m = make_pipeline(StandardScaler(), Ridge(alpha=3.0)).fit(X, y)
        return lambda H, C: np.clip(m.predict(np.column_stack([H, C])), 0, 100)
    r = y.sum() / H4.sum()
    return lambda H, C: np.clip(H * r, 0, 100)
step = step_fn(best)

ctx = d[CTX].values
H = y.copy()
out = d[["state", "district", "mpi_headcount_nfhs4_pct", "mpi_headcount_pct"]].copy()
out = out.rename(columns={"mpi_headcount_nfhs4_pct": "h_2016", "mpi_headcount_pct": "h_2020"})
out["h_2020_cv_pred"] = np.round(preds[best], 2)
YEARS = {1: 2025, 2: 2030, 3: 2034}
for k in (1, 2, 3):
    H = step(H, ctx)
    sd = resid_sd * np.sqrt(k)                   # errors assumed independent from step to step
    out[f"h_{YEARS[k]}"] = np.round(H, 2)
    out[f"lo_{YEARS[k]}"] = np.round(np.clip(H - 1.28 * sd, 0, 100), 2)
    out[f"hi_{YEARS[k]}"] = np.round(np.clip(H + 1.28 * sd, 0, 100), 2)
out["h_2034_gain"] = (out["h_2020"] - out["h_2034"]).round(2)
out.to_csv(DATA / "forecast.csv", index=False)

meta = {"n_districts": int(len(d)), "step_years": STEP, "base_year": BASE_YEAR, "chosen_model": best,
        "residual_sd": round(resid_sd, 2), "models": rows,
        "national_mean": {"2016": round(float(H4.mean()), 1), "2020": round(float(y.mean()), 1),
                          **{str(YEARS[k]): round(float(out[f'h_{YEARS[k]}'].mean()), 1) for k in (1, 2, 3)}}}
(DATA / "forecast_meta.json").write_text(json.dumps(meta, indent=2))
print(json.dumps({k: meta[k] for k in ("chosen_model", "residual_sd", "national_mean")}, indent=2))
