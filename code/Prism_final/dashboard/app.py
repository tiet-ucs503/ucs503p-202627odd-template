"""PRISM dashboard.  Run:  streamlit run app.py"""
import json
import re
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

HERE = Path(__file__).parent
INK, PAPER, FLAG, MUTED, RULE = "#1B2A41", "#F4F6F8", "#B0203A", "#6B7686", "#D5DAE1"
CLUSTER_COLORS = {"Tribal-majority belt": "#C28A1E",
                  "Higher deprivation, mixed communities": "#3B6EA5",
                  "Lower deprivation": "#4C8C6B"}

st.set_page_config(page_title="PRISM", page_icon="📊", layout="wide")

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;500;700;800&display=swap');
html, body, [class*="css"], .stApp {{ font-family: 'Public Sans', system-ui, sans-serif; color: {INK}; }}
.stApp {{ background: {PAPER}; }}
.block-container {{ max-width: 1180px; padding-top: 2.2rem; }}
h1, h2, h3 {{ color: {INK}; letter-spacing: -0.01em; }}
.lede {{ font-size: 1.12rem; line-height: 1.55; max-width: 46rem; color: {INK}; }}
.stat {{ border-left: 4px solid {INK}; padding: .1rem 0 .1rem .9rem; }}
.stat.flag {{ border-color: {FLAG}; }}
.stat b {{ display: block; font-size: 2.3rem; font-weight: 800; line-height: 1.05; font-variant-numeric: tabular-nums; }}
.stat span {{ color: {MUTED}; font-size: .93rem; }}
.reason {{ border-top: 1px solid {RULE}; padding: .55rem 0; font-size: .97rem; }}
.note {{ background: #E8ECF1; border-radius: 6px; padding: .8rem 1rem; font-size: .93rem; }}
div[data-baseweb="tab-list"] {{ gap: 1.4rem; }}
button[data-baseweb="tab"] p {{ color: {INK} !important; font-weight: 600; opacity: 1 !important; }}
button[data-baseweb="tab"][aria-selected="true"] p {{ color: {FLAG} !important; }}
div[data-baseweb="tab-highlight"] {{ background-color: {FLAG} !important; }}
[data-testid="stMetricValue"], [data-testid="stMetricLabel"], label, .stRadio p {{ color: {INK} !important; }}
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load():
    df = pd.read_csv(HERE / "data" / "prism_results.csv")
    meta = json.loads((HERE / "data" / "prism_meta.json").read_text())
    df["state"] = df["state"].str.title().str.replace(" And ", " & ")
    # name the clusters from their own profile instead of trusting the arbitrary 0/1/2 ids
    prof = df.groupby("cluster")[["st_pct", "literacy_rate"]].mean()
    tribal = prof["st_pct"].idxmax()
    lower = prof.drop(tribal)["literacy_rate"].idxmax()
    names = {c: "Higher deprivation, mixed communities" for c in prof.index}
    names[tribal], names[lower] = "Tribal-majority belt", "Lower deprivation"
    df["cluster_name"] = df["cluster"].map(names)
    return df, meta


def norm(x):
    x = str(x).strip().lower().replace("&", "and")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", "", x)).strip()


@st.cache_data
def load_geo():
    return json.loads((HERE / "data" / "districts.geojson").read_text())


@st.cache_data
def load_forecast():
    f = pd.read_csv(HERE / "data" / "forecast.csv")
    fm = json.loads((HERE / "data" / "forecast_meta.json").read_text())
    return f, fm


df, meta = load()
df["key"] = df["state"].map(norm) + "__" + df["district"].map(norm)
geo = load_geo()
GEO_KEYS = {ft["id"] for ft in geo["features"]}
fc, fmeta = load_forecast()
fc["state"] = fc["state"].str.title().str.replace(" And ", " & ")
fc["key"] = fc["state"].map(norm) + "__" + fc["district"].map(norm)
n_poly, n_all, n_fc = int(df["key"].isin(GEO_KEYS).sum()), len(df), len(fc)


@st.cache_data
def bboxes():
    """Bounding box of every district polygon, used to centre and zoom the map."""
    def walk(c, out):
        if isinstance(c[0], (int, float)):
            out.append(c)
        else:
            for x in c:
                walk(x, out)
    res = {}
    for ft in geo["features"]:
        pts = []
        walk(ft["geometry"]["coordinates"], pts)
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        res[ft["id"]] = (min(xs), min(ys), max(xs), max(ys))
    return res


def view_for(keys, width_px=820, height_px=620):
    bb = [bboxes()[k] for k in keys if k in bboxes()]
    x0, y0 = min(b[0] for b in bb), min(b[1] for b in bb)
    x1, y1 = max(b[2] for b in bb), max(b[3] for b in bb)
    lat = (y0 + y1) / 2
    zx = np.log2(360 * width_px / (512 * max(x1 - x0, 0.5)))
    zy = np.log2(360 * height_px / (512 * max(y1 - y0, 0.5) / max(np.cos(np.radians(lat)), 0.3)))
    return {"lat": lat, "lon": (x0 + x1) / 2}, float(min(zx, zy) - 0.15)


BASEMAP = {"version": 8, "sources": {}, "layers": [
    {"id": "bg", "type": "background", "paint": {"background-color": "#E9EDF2"}}]}


def district_map(frame, color, *, discrete=None, scale=None, rng=None, label=None, hover=None,
                 size=(820, 640)):
    """Zoomable district choropleth with no external tiles. Districts without a polygon are left out."""
    frame = frame[frame["key"].isin(GEO_KEYS)]
    center, zoom = view_for(frame["key"].tolist(), *size)
    kw = dict(geojson=geo, locations="key", hover_name="district", hover_data=hover or {},
              center=center, zoom=zoom, map_style=BASEMAP, opacity=1.0)
    if discrete:
        fig = px.choropleth_map(frame, color=color, color_discrete_map=discrete,
                                category_orders={color: list(discrete)}, **kw)
    else:
        fig = px.choropleth_map(frame, color=color, color_continuous_scale=scale, range_color=rng,
                                labels={color: label or color}, **kw)
    fig.update_traces(marker_line_width=0.4, marker_line_color="#FFFFFF")
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=size[1], paper_bgcolor=PAPER,
                      legend=dict(title=None, orientation="h", y=0.01, x=0.01, bgcolor="rgba(244,246,248,0.85)",
                                  font=dict(color=INK)),
                      font=dict(color=INK, family="Public Sans, sans-serif"),
                      coloraxis_colorbar=dict(thickness=12, len=0.4, x=0.99, xanchor="right", y=0.18, title=dict(text=label or "")))
    return fig
n_fl, n_adp = int(df["flagged"].sum()), int(df["is_aspirational"].sum())
hits = int(((df["flagged"] == 1) & (df["is_aspirational"] == 1)).sum())

# ---------------------------------------------------------------- header
st.title("PRISM")
st.markdown(
    '<p class="lede">Which of India\'s 640 districts look most like the government\'s 112 '
    "Aspirational Districts? PRISM combines Census 2011, NFHS-5 and NITI Aayog's 2023 poverty "
    "index to rank every district, and shows the three indicators that push each one up the list.</p>",
    unsafe_allow_html=True,
)
c1, c2, c3 = st.columns(3)
c1.markdown(f'<div class="stat flag"><b>{n_fl}</b><span>districts flagged for review, '
            f'out of {len(df)}</span></div>', unsafe_allow_html=True)
c2.markdown(f'<div class="stat"><b>{hits} of {n_adp}</b><span>official Aspirational Districts '
            f'caught ({hits / n_adp:.0%})</span></div>', unsafe_allow_html=True)
c3.markdown(f'<div class="stat"><b>{hits / n_fl:.0%}</b><span>of flagged districts are on the '
            f'official list (the rest are candidates to look at)</span></div>', unsafe_allow_html=True)
st.write("")

tab_map, tab_find, tab_fc, tab_state, tab_cluster, tab_trust, tab_about = st.tabs(
    ["Map", "Find a district", "Forecast", "States", "District groups", "How far to trust it",
     "Data and limits"])

# ---------------------------------------------------------------- find a district
with tab_find:
    left, right = st.columns([1.15, 1], gap="large")
    with left:
        f1, f2 = st.columns(2)
        states = f1.multiselect("State", sorted(df["state"].unique()), placeholder="All states")
        view = f2.radio("Show", ["All districts", "Flagged only", "Official list only"], horizontal=True)
        q = st.text_input("Search by district name", placeholder="e.g. Sahibganj")
        t = df.copy()
        if states:
            t = t[t["state"].isin(states)]
        if view == "Flagged only":
            t = t[t["flagged"] == 1]
        elif view == "Official list only":
            t = t[t["is_aspirational"] == 1]
        if q:
            t = t[t["district"].str.contains(q, case=False, na=False)]
        t = t.sort_values("risk_score", ascending=False)
        st.caption(f"{len(t)} districts, highest risk first. Click a row to see why.")
        show = t[["district", "state", "risk_score", "flagged", "is_aspirational"]].rename(columns={
            "district": "District", "state": "State", "risk_score": "Risk score",
            "flagged": "Flagged", "is_aspirational": "Official"})
        show["Flagged"] = show["Flagged"].map({1: "Yes", 0: ""})
        show["Official"] = show["Official"].map({1: "Yes", 0: ""})
        sel = st.dataframe(
            show, hide_index=True, width="stretch", height=470,
            on_select="rerun", selection_mode="single-row",
            column_config={"Risk score": st.column_config.ProgressColumn(
                "Risk score", min_value=0.0, max_value=1.0, format="%.2f")})
    with right:
        rows = sel.selection.rows if sel and sel.selection else []
        if rows and len(t):
            r = t.iloc[rows[0]]
            st.subheader(f"{r['district']}, {r['state']}")
            m1, m2, m3 = st.columns(3)
            m1.metric("Risk score", f"{r['risk_score']:.2f}")
            n_state = int((df["state"] == r["state"]).sum())
            m2.metric(f"Rank in state (of {n_state})", f"{int(r['state_rank'])}")
            m3.metric(f"Rank in India (of {len(df)})", f"{int(r['national_rank'])}")
            status = []
            status.append("**Flagged for review**" if r["flagged"] else "Not flagged")
            status.append("on the official Aspirational list" if r["is_aspirational"]
                          else "not on the official list")
            st.markdown(", ".join(status) + f". Group: {r['cluster_name']}.")
            st.markdown("**What pushes this district's score up**")
            shown = 0
            for k in (1, 2, 3):
                txt = r[f"reason_{k}"]
                if isinstance(txt, str) and txt:
                    st.markdown(f'<div class="reason">{txt}</div>', unsafe_allow_html=True)
                    shown += 1
            if not shown:
                st.write("No indicator pushes this district's score up.")
            st.caption("These are statistical associations in the data, not proven causes. "
                       "Indicators with missing values are never used as reasons.")
            if r["mpi_available"] == 0:
                st.warning("This district has no poverty-index (MPI) figures in our extraction, so "
                           "its score relies on Census and NFHS indicators only.")
        else:
            st.markdown('<div class="note">Pick a district in the table to see its score, its rank '
                        "inside its own state, and the three indicators behind it.</div>",
                        unsafe_allow_html=True)

# ---------------------------------------------------------------- states
with tab_state:
    g = (df.groupby("state").agg(districts=("district", "count"), official=("is_aspirational", "sum"),
                                 flagged=("flagged", "sum"), top_score=("risk_score", "max"))
         .reset_index())
    g["caught"] = df[df["flagged"].eq(1) & df["is_aspirational"].eq(1)].groupby("state").size() \
        .reindex(g["state"]).fillna(0).astype(int).values
    metric = st.radio("Rank states by", ["Flagged districts", "Official Aspirational Districts"],
                      horizontal=True)
    col = "flagged" if metric.startswith("Flagged") else "official"
    top = g.sort_values(col, ascending=False).head(18)
    long = top.melt("state", ["official", "flagged"], var_name="kind", value_name="count")
    long["kind"] = long["kind"].map({"official": "On official list", "flagged": "Flagged by PRISM"})
    chart = (alt.Chart(long).mark_bar().encode(
        y=alt.Y("state:N", sort=list(top["state"]), title=None, axis=alt.Axis(labelLimit=260)),
        x=alt.X("count:Q", title="Number of districts"),
        yOffset="kind:N",
        color=alt.Color("kind:N", title=None, scale=alt.Scale(
            domain=["On official list", "Flagged by PRISM"], range=[INK, FLAG])),
        tooltip=["state", "kind", "count"]).properties(height=520))
    st.altair_chart(chart, width="stretch")
    st.markdown('<div class="note">The official list contains at least one district from nearly every '
                "state, including well-developed ones such as Kerala and Punjab. A model that "
                "judges districts only on development indicators will therefore under-flag those "
                "states. That limit comes from how the list was built, not only from the model.</div>",
                unsafe_allow_html=True)
    with st.expander("Full state table"):
        st.dataframe(g.rename(columns={"state": "State", "districts": "Districts",
                                       "official": "Official list", "flagged": "Flagged",
                                       "caught": "Flagged and official", "top_score": "Highest score"})
                     .sort_values("Flagged", ascending=False), hide_index=True, width="stretch")

# ---------------------------------------------------------------- clusters
with tab_cluster:
    st.markdown("Districts were grouped by similarity alone, **without** looking at the official "
                "list. The list was only used afterwards, to check whether the groups mean anything.")
    cp = (df.groupby("cluster_name").agg(
        districts=("district", "count"), official=("is_aspirational", "sum"),
        literacy=("literacy_rate", "mean"), poverty=("mpi_headcount_pct", "mean"),
        electricity=("electricity_pct", "mean"), st_share=("st_pct", "mean"),
        sc_share=("sc_pct", "mean")).reset_index())
    cp["share_official"] = cp["official"] / cp["districts"]
    base = n_adp / len(df)
    bars = (alt.Chart(cp).mark_bar().encode(
        x=alt.X("share_official:Q", title="Share of districts on the official list",
                axis=alt.Axis(format="%")),
        y=alt.Y("cluster_name:N", title=None, sort="-x", axis=alt.Axis(labelLimit=320)),
        color=alt.Color("cluster_name:N", legend=None, scale=alt.Scale(
            domain=list(CLUSTER_COLORS), range=list(CLUSTER_COLORS.values()))),
        tooltip=["cluster_name", "districts", "official"]).properties(height=170))
    rule = alt.Chart(pd.DataFrame({"x": [base]})).mark_rule(color=INK, strokeDash=[4, 3]).encode(x="x:Q")
    st.altair_chart(bars + rule, width="stretch")
    st.caption(f"Dashed line: {base:.0%}, the share you would see if the groups meant nothing.")
    st.dataframe(cp.assign(share_official=(cp["share_official"] * 100).round(0)).rename(columns={
        "cluster_name": "Group", "districts": "Districts", "official": "On official list",
        "literacy": "Literacy (%)", "poverty": "Poverty headcount (%)", "electricity": "Electricity (%)",
        "st_share": "Scheduled Tribe (%)", "sc_share": "Scheduled Caste (%)",
        "share_official": "Official (%)"}).round(1), hide_index=True, width="stretch")

# ---------------------------------------------------------------- trust
with tab_trust:
    st.markdown(
        "**How the scores were tested.** Each state's districts were scored by a model that never saw "
        "any district from that state, so the numbers below are not flattered by memorising "
        "neighbours.")
    a, b, c = st.columns(3)
    a.metric("Average precision", f"{meta['ap']:.2f}")
    a.caption(f"Random guessing scores {meta['random_ap']:.2f}")
    b.metric("Area under ROC curve", f"{meta['auc']:.2f}")
    b.caption("0.50 is a coin flip, 1.00 is perfect")
    c.metric("At the flag cutoff", f"{meta['recall']:.0%} recall")
    c.caption(f"{meta['precision']:.0%} precision: {n_fl - hits} of {n_fl} flags are not on the list")
    d = df.copy()
    d["band"] = pd.cut(d["national_rank"], bins=[0, 64, 128, 192, 256, 320, 384, 448, 512, 576, 640],
                       labels=[f"{i * 64 + 1}-{(i + 1) * 64}" for i in range(10)])
    dec = d.groupby("band", observed=True)["is_aspirational"].sum().reset_index()
    ch = (alt.Chart(dec).mark_bar(color=INK).encode(
        x=alt.X("band:N", sort=None, title="Our ranking, 1 = highest risk (groups of 64 districts)"),
        y=alt.Y("is_aspirational:Q", title="Official districts in this band"),
        tooltip=["band", "is_aspirational"]).properties(height=300))
    st.altair_chart(ch, width="stretch")
    st.markdown(
        f"**Reading the chart.** If the ranking were random, each band would hold about "
        f"{n_adp / 10:.0f} official districts. The tallest bars sit on the left, so the ranking "
        "does carry real signal, but official districts still appear in every band.")
    st.markdown('<div class="note"><b>What this means.</b> PRISM is a screening aid. At the '
                f"cutoff it finds {meta['recall']:.0%} of official districts and "
                f"{n_fl - hits} of its {n_fl} flags are not on the list. A simple "
                "low-literacy ranking performs about as well as the models tried, so treat the "
                "output as a shortlist for human review, not a verdict. The 75% target set in the "
                "proposal was not reached on precision and recall together.</div>",
                unsafe_allow_html=True)

# ---------------------------------------------------------------- about
with tab_about:
    st.markdown(f"""
**Sources.** Census of India 2011 (district tables), NFHS-5 district factsheets (2019-21), and
NITI Aayog's National Multidimensional Poverty Index 2023 (extracted from the published PDF).
The proposal's SDG India Index is state-level only, so the district-level MPI replaced it.

**Labels.** The 112 Aspirational Districts named by NITI Aayog. {n_adp} of them could be matched to
a Census 2011 district; the other {112 - n_adp} were created after 2011:
{", ".join(meta["adp_unmatched"])}.

**Known limits**
- MPI figures exist for {meta['mpi_coverage']} of {len(df)} districts. Missing values were filled with the
  median and the model is told which districts lacked MPI. Imputing before cross-validation is a small leak.
- Part of the official list was chosen to include at least one district per state and used
  inputs outside these datasets, so no model on these features can fully reproduce it.
- Census data is from 2011. Districts have changed since; scores describe the 2011 boundaries.
- Reasons show statistical associations, not causes.
- The map uses older district boundaries from GADM (free for academic use, not for commercial use). {n_poly} of {n_all} districts have a polygon; districts created
  by later splits, and Delhi's nine districts, are not drawn but remain in every table.
- The forecast covers only the {n_fc} districts that have poverty-index figures for both NFHS rounds.
  It extends a 2016-2020 trend; see the Forecast tab for what that can and cannot tell you.

**Method in brief.** Counts converted to rates, features pruned at correlation 0.9
({meta['n_features']} kept), Random Forest scored with state-held-out 5-fold cross-validation,
flag cutoff set to reach about 60% recall, per-district reasons from SHAP values computed on the
held-out fold.

**Reproduce.** `python build_results.py` rebuilds `data/prism_results.csv`; `streamlit run app.py` starts this dashboard.
""")
    st.download_button("Download results table (CSV)", (HERE / "data" / "prism_results.csv").read_bytes(),
                       file_name="prism_results.csv", mime="text/csv")


# ---------------------------------------------------------------- map
STATUS_COLORS = {"Caught: official and flagged": INK, "Missed: official, not flagged": "#C28A1E",
                 "Flagged only: candidate to review": FLAG, "Neither": "#D9DEE5"}
with tab_map:
    mc1, mc2 = st.columns([1.3, 1])
    mode = mc1.radio("Colour districts by", ["Where PRISM is right and wrong", "Risk score"], horizontal=True)
    zoom_state = mc2.selectbox("Zoom to", ["All India"] + sorted(df["state"].unique()))
    m = df.copy()
    m["status"] = np.select(
        [(m.flagged == 1) & (m.is_aspirational == 1), (m.flagged == 0) & (m.is_aspirational == 1),
         (m.flagged == 1) & (m.is_aspirational == 0)],
        list(STATUS_COLORS)[:3], default="Neither")
    m["Risk"] = m["risk_score"].round(2)
    if zoom_state != "All India":
        m = m[m["state"] == zoom_state]
    hover = {"state": True, "Risk": True, "status": True, "key": False}
    if mode.startswith("Where"):
        fig = district_map(m, "status", discrete=STATUS_COLORS, hover=hover)
    else:
        fig = district_map(m, "risk_score", scale=["#F1F3F6", "#E9B8BF", FLAG, "#6E1022"], rng=(0, 0.9),
                           label="Risk score", hover={"state": True, "Risk": True, "key": False})
    st.plotly_chart(fig, width="stretch", config={"scrollZoom": True, "displaylogo": False})
    drawn = int(m["key"].isin(GEO_KEYS).sum())
    st.caption(f"Scroll or pinch to zoom, drag to move, double-click to reset. Showing {drawn} of {len(m)} "
               "districts; the rest have no boundary in the map file (districts created after the "
               "boundaries were drawn) but are in every table.")

# ---------------------------------------------------------------- forecast
YEARS = [2016, 2020, 2025, 2030, 2034]
with tab_fc:
    st.markdown(
        "**What is forecast.** The share of people in each district who are multidimensionally poor "
        "(the MPI *headcount ratio*). Two survey rounds exist for each district, NFHS-4 (about 2016) and "
        "NFHS-5 (about 2020). The model learns how that share moved between them, is tested on states it "
        "never saw, and then applies the same step again to look ahead.")
    year = st.select_slider("Year", options=YEARS, value=2030,
                            format_func=lambda y: f"{y} (survey)" if y in (2016, 2020) else f"{y} (projected)")
    col = f"h_{year}"
    f1, f2 = st.columns([1.5, 1], gap="large")
    with f1:
        fz = st.selectbox("Zoom to ", ["All India"] + sorted(fc["state"].unique()), key="fz")
        fm_ = fc if fz == "All India" else fc[fc["state"] == fz]
        fm_ = fm_.assign(Headcount=fm_[col].round(1))
        figf = district_map(fm_, "Headcount", scale=["#F1F3F6", "#E9B8BF", FLAG, "#6E1022"], rng=(0, 60),
                            label="% in poverty", hover={"state": True, "Headcount": True, "key": False},
                            size=(560, 520))
        st.plotly_chart(figf, width="stretch", config={"scrollZoom": True, "displaylogo": False})
        st.caption("The colour scale is the same for every year so you can watch the map fade. "
                   f"Only the {n_fc} districts with poverty-index data for both rounds are forecast.")
    with f2:
        nat = pd.DataFrame({"year": YEARS, "mean": [fc[f"h_{y}"].mean() for y in YEARS],
                            "kind": ["Survey", "Survey", "Projected", "Projected", "Projected"]})
        line = alt.Chart(nat).mark_line(color=INK, strokeDash=[5, 4]).encode(
            x=alt.X("year:O", title=None), y=alt.Y("mean:Q", title="Average district headcount (%)"))
        pts = alt.Chart(nat).mark_point(filled=True, size=90).encode(
            x="year:O", y="mean:Q", tooltip=["year", alt.Tooltip("mean:Q", format=".1f")],
            color=alt.Color("kind:N", title=None, scale=alt.Scale(domain=["Survey", "Projected"],
                                                                  range=[INK, FLAG])))
        st.altair_chart((line + pts).properties(height=250), width="stretch")
        st.markdown("**Highest projected poverty**")
        top = fc.sort_values(col, ascending=False).head(10).merge(
            df[["key", "is_aspirational"]], on="key", how="left")
        tab = pd.DataFrame({"District": top["district"], "State": top["state"],
                            f"{year}": top[col].round(1),
                            "Range": top.apply(lambda r: f"{r[f'lo_{year}']:.0f} to {r[f'hi_{year}']:.0f}"
                                               if year > 2020 else "", axis=1),
                            "Official": top["is_aspirational"].map({1: "Yes"}).fillna("")})
        if year <= 2020:
            tab = tab.drop(columns="Range")
        st.dataframe(tab, hide_index=True, width="stretch")

    st.markdown("---")
    st.markdown("**One district over time**")
    labels_ = sorted(fc["district"] + ", " + fc["state"])
    worst = fc.sort_values("h_2020", ascending=False).iloc[0]
    dsel = st.selectbox("District", labels_, index=labels_.index(worst["district"] + ", " + worst["state"]))
    r = fc[(fc["district"] + ", " + fc["state"]) == dsel].iloc[0]
    one = pd.DataFrame({"year": YEARS,
                        "value": [r["h_2016"], r["h_2020"], r["h_2025"], r["h_2030"], r["h_2034"]],
                        "lo": [r["h_2016"], r["h_2020"], r["lo_2025"], r["lo_2030"], r["lo_2034"]],
                        "hi": [r["h_2016"], r["h_2020"], r["hi_2025"], r["hi_2030"], r["hi_2034"]]})
    ymax = float(max(one["hi"].max(), one["value"].max())) * 1.1 + 1
    ysc = alt.Scale(domain=[0, ymax])
    band = alt.Chart(one).mark_area(color=FLAG, opacity=0.18).encode(
        x=alt.X("year:Q", title=None, axis=alt.Axis(format="d", values=YEARS)),
        y=alt.Y("lo:Q", scale=ysc, title="People in poverty (%)"), y2="hi:Q")
    ln = alt.Chart(one).mark_line(color=FLAG, point=alt.OverlayMarkDef(color=FLAG)).encode(
        x="year:Q", y=alt.Y("value:Q", title="People in poverty (%)", scale=ysc),
        tooltip=["year", alt.Tooltip("value:Q", format=".1f")])
    st.altair_chart((band + ln).properties(height=260), width="stretch")
    st.caption("Shaded band: an 80% range from how far the model missed on unseen states. "
               "It widens with each step because errors compound.")

    st.markdown("---")
    st.markdown("**How well can it predict? (tested on states the model never saw)**")
    mt = pd.DataFrame(fmeta["models"]).rename(columns={"model": "Model", "rmse": "Typical error",
                                                       "mae": "Avg error", "r2": "R squared"})
    cc1, cc2 = st.columns([1, 1], gap="large")
    cc1.dataframe(mt.round(2), hide_index=True, width="stretch")
    cc1.markdown(
        f"The chosen model is **{fmeta['chosen_model'].lower()}**: it explains most of the variation "
        "in 2020 poverty from 2016 poverty alone, and ties with Ridge regression, so the simpler "
        "one is used. Random forest and gradient boosting do worse, and adding literacy, electricity "
        "and caste or tribe shares does not help. With only two survey rounds there is too little "
        "history for a model to learn more.")
    sc = alt.Chart(fc).mark_circle(color=INK, opacity=0.5, size=40).encode(
        x=alt.X("h_2020_cv_pred:Q", title="Predicted 2020 poverty (%)"),
        y=alt.Y("h_2020:Q", title="Actual 2020 poverty (%)"),
        tooltip=["district", "state"])
    diag = alt.Chart(pd.DataFrame({"a": [0, 60], "b": [0, 60]})).mark_line(color=FLAG, strokeDash=[4, 3]).encode(x="a", y="b")
    cc2.altair_chart((sc + diag).properties(height=300), width="stretch")
    st.markdown(
        '<div class="note"><b>Read the forecast with care.</b> It assumes the 2016 to 2020 pace of decline '
        "continues. That period included large national programmes and may not repeat, and the model has "
        "no way to see future shocks. Because every district shrinks by the same proportion, the "
        "forecast does not reorder districts: it shows how fast poverty could fall, not which district "
        "will overtake another. NITI Aayog's own 2022-23 estimate (11.28%) is also an extrapolation by "
        "compound growth rather than a survey result, so it is not an independent check. Treat the numbers as a "
        "scenario, not a promise.</div>", unsafe_allow_html=True)
