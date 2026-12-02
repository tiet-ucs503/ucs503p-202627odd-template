# PRISM: Poverty Risk Identification through Statistical Mapping

Dashboard and pipeline for the UCS503 project. It fuses Census 2011, NFHS-5 and the NITI Aayog
National MPI 2023 at district level, scores every district against the Aspirational Districts list
with state-held-out cross-validation, and explains each score with SHAP.

## Run it (single command)
```bash
pip install -r requirements.txt
streamlit run app.py
```
The dashboard reads `data/prism_results.csv`, which is already included.

## Rebuild the data (only if you change something)
```bash
pip install -r requirements-build.txt -r requirements.txt
python build_results.py     # merge, cluster, score, explain  -> data/prism_results.csv
python build_forecast.py    # poverty forecast to 2034         -> data/forecast.csv
python build_map.py india_district.geojson   # boundaries      -> data/districts.geojson
```
`build_results.py` asserts 640 districts, 103 matched labels and 168 pruned features, so a broken merge fails loudly.
Run `build_results.py` before `build_forecast.py`. For `build_map.py`, download the boundary file first:
https://raw.githubusercontent.com/geohacker/india/master/district/india_district.geojson (GADM, free for academic use only).

## Deploy free on Streamlit Community Cloud
1. Create a GitHub repo and push this folder (`app.py`, `requirements.txt`, `data/prism_results.csv`,
   `data/prism_meta.json`, `data/forecast.csv`, `data/forecast_meta.json`, `data/districts.geojson`,
   and the `.streamlit` folder; the raw files are optional).
2. Go to share.streamlit.io, sign in with GitHub, choose **New app**.
3. Pick the repo, branch `main`, main file `app.py`, then **Deploy**.
4. The app gets a public URL like `https://<name>.streamlit.app`. Every push to `main` redeploys.

`requirements.txt` deliberately lists only what the dashboard needs, so the cloud build stays fast.

## Files
| File | Purpose |
|---|---|
| `app.py` | Streamlit dashboard |
| `build_results.py` | Full pipeline: merge, clean, cluster, score, explain, export |
| `build_forecast.py` | Two-round (NFHS-4 to NFHS-5) poverty model, tested on unseen states, projected to 2034 |
| `build_map.py` | Matches boundary polygons to districts and simplifies them |
| `.streamlit/config.toml` | Forces the light theme so text is readable on any system |
| `data/prism_results.csv` | One row per district: score, flag, cluster, ranks, top-3 reasons |
| `data/forecast.csv` | Poverty headcount 2016, 2020 and projected 2025, 2030, 2034 with 80% ranges |
| `data/districts.geojson` | Simplified district boundaries (591 of 640 districts) |
| `data/prism_meta.json` | Headline metrics used by the dashboard |
| `data/raw/` | Census, NFHS-5, extracted MPI and the 112-district list |
