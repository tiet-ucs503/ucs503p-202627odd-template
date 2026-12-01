"""Builds data/districts.geojson: simplified district boundaries keyed to prism_results.csv.

Source: GADM v2 district boundaries (github.com/geohacker/india), which predate many 2011-2021 district
splits, so some districts have no polygon and are drawn grey on the map.
Usage: python build_map.py path/to/india_district.geojson
"""
import json, re, sys, difflib
import pandas as pd
from pathlib import Path
from shapely.geometry import shape, mapping
from shapely.ops import unary_union

HERE = Path(__file__).parent
src = sys.argv[1]
g = json.load(open(src))

def norm(s):
    s = str(s).strip().lower().replace("&", "and")
    s = re.sub(r"[^a-z0-9 ]", "", s)
    return re.sub(r"\s+", " ", s).strip()

STATE_ALIAS = {"andaman and nicobar": "andaman and nicobar islands", "delhi": "nct of delhi",
               "orissa": "odisha", "uttaranchal": "uttarakhand"}
# spelling differences between GADM and Census 2011 (checked by hand)
DIST_ALIAS = {
    "cuddapah": "ysr", "nellore": "sri potti sriramulu nellore", "upper dibang valley": "dibang valley",
    "north cachar hills": "dima hasao", "bhabua": "kaimur bhabua", "dantewada": "dakshin bastar dantewada",
    "kanker": "uttar bastar kanker", "kawardha": "kabeerdham", "dahod": "dohad",
    "east nimar": "khandwa east nimar", "west nimar": "khargone west nimar", "narsinghpur": "narsimhapur",
    "east imphal": "imphal east", "west imphal": "imphal west", "greater bombay": "mumbai",
    "bangalore urban": "bangalore", "boudh": "baudh", "deogarh": "debagarh", "sonepur": "subarnapur",
    "nawan shehar": "shahid bhagat singh nagar", "nilgiris": "the nilgiris",
    "tirunelveli kattabo": "tirunelveli", "lakhimpur kheri": "kheri",
    "sant ravi das nagar": "sant ravidas nagar bhadohi", "kanpur": "kanpur nagar", "hathras": "mahamaya nagar",
    "pauri garhwal": "garhwal", "east midnapore": "purba medinipur", "nicobar islands": "nicobars",
    "anantnag kashmir south": "anantnag", "baramula kashmir north": "baramula",
    "kupwara muzaffarabad": "kupwara", "ladakh leh": "leh ladakh", "kavaratti": "lakshadweep",
    "east": "east district", "north sikkim": "north district", "south sikkim": "south district",
    "west sikkim": "west district", "north 24 parganas": "north twenty four parganas",
    "south 24 parganas": "south twenty four parganas", "west midnapore": "paschim medinipur",
}

res = pd.read_csv(HERE / "data" / "prism_results.csv")
res["sk"] = res["state"].map(norm)
res["dk"] = res["district"].map(norm)
res["key"] = res["sk"] + "__" + res["dk"]

by_state = {s: grp for s, grp in res.groupby("sk")}
feats, used, report = {}, set(), []
for f in g["features"]:
    s = STATE_ALIAS.get(norm(f["properties"]["NAME_1"]), norm(f["properties"]["NAME_1"]))
    d = DIST_ALIAS.get(norm(f["properties"]["NAME_2"]), norm(f["properties"]["NAME_2"]))
    grp = by_state.get(s)
    if grp is None:
        continue
    cands = [k for k in grp["dk"] if (s + "__" + k) not in used]
    hit = d if d in cands else None
    if hit is None:
        m = difflib.get_close_matches(d, cands, n=1, cutoff=0.82)
        hit = m[0] if m else None
    if hit is None:
        report.append((s, d))
        continue
    key = s + "__" + hit
    used.add(key)
    geom = shape(f["geometry"]).simplify(0.02, preserve_topology=True)
    if key in feats:                                      # two polygons for one district: merge
        geom = unary_union([feats[key], geom])
    feats[key] = geom

out = {"type": "FeatureCollection", "features": [
    {"type": "Feature", "id": k, "properties": {"key": k}, "geometry": mapping(geom)}
    for k, geom in feats.items()]}

def rnd(o):
    if isinstance(o, (list, tuple)):
        return [rnd(x) for x in o]
    return round(o, 3) if isinstance(o, float) else o
for ft in out["features"]:
    ft["geometry"]["coordinates"] = rnd(ft["geometry"]["coordinates"])

(HERE / "data" / "districts.geojson").write_text(json.dumps(out, separators=(",", ":")))
print(f"polygons matched: {len(feats)} of {len(res)} districts")
print(f"polygons with no census match: {len(report)}")
print("unmatched polygons (sample):", report[:25])
miss = res[~res["key"].isin(feats)]
print("districts without polygon, by state:\n", miss.groupby("state").size().sort_values(ascending=False).head(12).to_string())
