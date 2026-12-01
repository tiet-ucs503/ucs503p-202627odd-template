# PRISM: Poverty Risk Identification through Statistical Mapping
UCS503 ML project. Fuses Census 2011, NFHS-5 and NITI Aayog National MPI 2023 at district level, scores
districts against the 112 Aspirational Districts with state-held-out validation, explains each score,
maps the results, and forecasts district poverty to 2034.

## Folder guide
| Folder | What is in it |
|---|---|
| `dashboard/` | The Streamlit app, the pipeline scripts, all data. **Start here.** See `dashboard/README.md`. |
| `notebooks/` | Colab cells: `PRISM_modeling_cells` (clustering, honest CV, models, operating point), `PRISM_forecast_cells` (forecast), `PRISM_District_Match_Diagnostic` (join check) |
| `docs/` | `PRISM_Data_Pipeline_Plan.md` and `PRISM_Next_Steps.md`: the reasoning behind each step |

## Run the dashboard
```
cd dashboard
python -m venv .venv
.venv\Scripts\activate          (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
streamlit run app.py
```

## Headline results (state-held-out cross-validation)
- 640 districts, 103 of the 112 official districts matched (9 were created after Census 2011), 168 features after pruning.
- Risk model: average precision 0.40 against 0.16 for random guessing. At the flag cutoff, 161 districts are flagged,
  catching 63 of 103 official districts (61% recall) at 39% precision. The proposal's 75% target was not met.
- Forecast: tested on unseen states, typical error 4.1 points against 12.4 for "no change". Poverty is projected to fall to
  0.58x its level every 4.5 years.

## Limits to state in the report
MPI exists for 460 of 640 districts; the official list was partly chosen outside these datasets (at least one district per
state); Census data is from 2011; the forecast assumes the 2016-2020 pace continues and cannot reorder districts;
map boundaries (GADM) cover 591 of 640 districts and are free for academic use only; reasons are associations, not causes.
