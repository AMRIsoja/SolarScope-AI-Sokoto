import io
import json
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

st.set_page_config(page_title="SolarScope AI | Sokoto", page_icon="☀️", layout="wide")

st.title("☀️ SolarScope AI")
st.caption("Geospatial decision support for prioritising rural solar mini-grid sites in Sokoto State, Nigeria.")
st.warning("Prototype decision-support tool. Scores are screening indicators, not bankable feasibility assessments or validated predictions.")

REQUIRED = ["settlement", "latitude", "longitude", "buildings", "distance_to_grid_km"]
OPTIONAL_DEFAULTS = {
    "schools": 0, "health_facilities": 0, "markets": 0,
    "distance_to_existing_minigrid_km": 50.0, "ghi_kwh_m2_day": 5.5,
    "slope_degrees": 2.0
}

def demo_data():
    # Synthetic coordinates and attributes for interface demonstration only.
    # These are NOT real Sokoto settlement records.
    rows = [
        ("DEMO Settlement 01", 13.02, 5.20, 420, 8.2, 2, 1, 1, 18, 5.8, 1.2),
        ("DEMO Settlement 02", 13.18, 5.42, 180, 12.5, 1, 0, 1, 25, 5.7, 2.0),
        ("DEMO Settlement 03", 12.88, 5.05, 650, 6.4, 3, 1, 2, 12, 5.8, 1.0),
        ("DEMO Settlement 04", 13.35, 5.65, 95, 19.0, 0, 0, 0, 30, 5.6, 3.2),
        ("DEMO Settlement 05", 12.72, 5.55, 310, 10.1, 1, 1, 1, 22, 5.7, 1.5),
        ("DEMO Settlement 06", 13.42, 5.12, 780, 4.2, 4, 2, 3, 7, 5.8, 0.8),
        ("DEMO Settlement 07", 12.95, 5.82, 140, 16.8, 1, 0, 0, 28, 5.6, 2.4),
        ("DEMO Settlement 08", 13.25, 4.92, 520, 7.5, 2, 1, 2, 15, 5.8, 1.1),
        ("DEMO Settlement 09", 12.80, 5.28, 230, 13.2, 1, 0, 1, 24, 5.7, 2.0),
        ("DEMO Settlement 10", 13.50, 5.48, 350, 9.0, 2, 1, 1, 20, 5.7, 1.7),
        ("DEMO Settlement 11", 12.65, 4.98, 70, 22.0, 0, 0, 0, 35, 5.6, 3.8),
        ("DEMO Settlement 12", 13.10, 5.72, 900, 5.5, 5, 2, 3, 9, 5.8, 0.9),
    ]
    return pd.DataFrame(rows, columns=[
        "settlement","latitude","longitude","buildings","distance_to_grid_km",
        "schools","health_facilities","markets","distance_to_existing_minigrid_km",
        "ghi_kwh_m2_day","slope_degrees"
    ])

def minmax(s):
    s = pd.to_numeric(s, errors="coerce").fillna(0)
    lo, hi = s.min(), s.max()
    if hi == lo:
        return pd.Series(np.ones(len(s)) * 0.5, index=s.index)
    return (s - lo) / (hi - lo)

def score_sites(df, weights):
    x = df.copy()
    # Need score: more buildings and services, farther from grid and existing mini-grid.
    x["demand_score"] = minmax(np.log1p(x["buildings"]))
    x["grid_gap_score"] = minmax(x["distance_to_grid_km"])
    services = x["schools"] + x["health_facilities"] + x["markets"]
    x["services_score"] = minmax(services)
    x["mini_grid_gap_score"] = minmax(x["distance_to_existing_minigrid_km"])
    # Solar and terrain are resource/engineering screening factors.
    x["solar_score"] = minmax(x["ghi_kwh_m2_day"])
    x["terrain_score"] = 1 - minmax(x["slope_degrees"])
    x["suitability_score"] = (
        weights["demand"] * x["demand_score"] +
        weights["grid_gap"] * x["grid_gap_score"] +
        weights["services"] * x["services_score"] +
        weights["mini_grid_gap"] * x["mini_grid_gap_score"] +
        weights["solar"] * x["solar_score"] +
        weights["terrain"] * x["terrain_score"]
    ) * 100
    x["priority"] = pd.cut(
        x["suitability_score"], bins=[-0.01, 39.99, 69.99, 100.01],
        labels=["Lower priority", "Moderate priority", "Higher priority"]
    ).astype(str)
    return x

with st.sidebar:
    st.header("Data & model")
    uploaded = st.file_uploader("Upload settlement data (CSV or GeoJSON)", type=["csv", "geojson", "json"])
    st.markdown("**Or start with an illustrative demo**")
    use_demo = st.toggle("Load synthetic demo data", value=uploaded is None)
    st.divider()
    st.subheader("Screening weights")
    st.caption("Weights are configurable and normalized to a total of 100%.")
    w = {
        "demand": st.slider("Settlement demand proxy", 0, 50, 30),
        "grid_gap": st.slider("Distance from grid", 0, 40, 20),
        "services": st.slider("Community services", 0, 30, 15),
        "mini_grid_gap": st.slider("Distance from existing mini-grid", 0, 30, 10),
        "solar": st.slider("Solar resource", 0, 30, 15),
        "terrain": st.slider("Terrain suitability", 0, 20, 10),
    }
    total = sum(w.values())
    st.caption(f"Current weight total: {total}%")

def load_geojson(file):
    obj = json.load(file)
    feats = obj.get("features", [])
    rows = []
    for f in feats:
        p = f.get("properties", {}).copy()
        geom = f.get("geometry") or {}
        coords = geom.get("coordinates")
        if geom.get("type") == "Point" and coords:
            p["longitude"], p["latitude"] = coords[0], coords[1]
        elif coords:
            # For non-point geometry, approximate centroid from coordinate pairs.
            pts = []
            def walk(v):
                if isinstance(v, list) and len(v) >= 2 and isinstance(v[0], (int,float)) and isinstance(v[1], (int,float)):
                    pts.append((v[0], v[1]))
                elif isinstance(v, list):
                    for z in v: walk(z)
            walk(coords)
            if pts:
                p["longitude"] = float(np.mean([a for a,b in pts]))
                p["latitude"] = float(np.mean([b for a,b in pts]))
        rows.append(p)
    return pd.DataFrame(rows)

df = None
if uploaded is not None:
    try:
        if uploaded.name.lower().endswith((".geojson", ".json")):
            df = load_geojson(uploaded)
        else:
            df = pd.read_csv(uploaded)
    except Exception as e:
        st.error(f"Could not read uploaded file: {e}")

if df is None and use_demo:
    df = demo_data()
    st.info("Showing synthetic demonstration records. They are fictional and must not be reported as real settlements.")
elif df is None:
    st.info("Upload a CSV or GeoJSON settlement layer, or enable the synthetic demo.")
    st.stop()

st.subheader("1. Prepare your settlement data")
st.markdown("Map your source columns to the fields required by the model. Coordinates must be decimal degrees (WGS84 / EPSG:4326).")
df.columns = [str(c).strip() for c in df.columns]
mapping = {}
cols = list(df.columns)
defaults = {
    "settlement": ["settlement", "community", "name", "site_name"],
    "latitude": ["latitude", "lat", "y"],
    "longitude": ["longitude", "lon", "lng", "x"],
    "buildings": ["buildings", "building_count", "num_buildings"],
    "distance_to_grid_km": ["distance_to_grid_km", "grid_distance_km", "dist_grid_km"],
    "schools": ["schools", "school_count"],
    "health_facilities": ["health_facilities", "health_centres", "health_centers"],
    "markets": ["markets", "market_count"],
    "distance_to_existing_minigrid_km": ["distance_to_existing_minigrid_km", "distance_to_minigrid_km"],
    "ghi_kwh_m2_day": ["ghi_kwh_m2_day", "ghi", "solar_ghi"],
    "slope_degrees": ["slope_degrees", "slope", "slope_deg"],
}
for field in REQUIRED:
    guess = next((c for c in cols if c.lower() in defaults.get(field, [])), cols[0])
    mapping[field] = st.selectbox(f"{field}", cols, index=cols.index(guess), key=f"map_{field}")
for field, default in OPTIONAL_DEFAULTS.items():
    guess = next((c for c in cols if c.lower() in defaults.get(field, [])), None)
    opts = ["(use default)"] + cols
    mapping[field] = st.selectbox(f"{field} (optional)", opts, index=(opts.index(guess) if guess else 0), key=f"map_{field}")

clean = pd.DataFrame()
for field, source in mapping.items():
    if source == "(use default)":
        clean[field] = OPTIONAL_DEFAULTS[field]
    else:
        clean[field] = df[source]
clean["settlement"] = clean["settlement"].astype(str)
for c in clean.columns:
    if c != "settlement":
        clean[c] = pd.to_numeric(clean[c], errors="coerce")
clean = clean.dropna(subset=["latitude","longitude","buildings","distance_to_grid_km"])
clean = clean[(clean.latitude.between(3, 15)) & (clean.longitude.between(2, 16))]
if clean.empty:
    st.error("No valid records remain. Check coordinate columns and numeric fields.")
    st.stop()
if total == 0:
    st.error("Set at least one screening weight above zero.")
    st.stop()
weights = {k: v / total for k,v in w.items()}
scored = score_sites(clean, weights)

kpi1,kpi2,kpi3 = st.columns(3)
kpi1.metric("Sites analysed", f"{len(scored):,}")
kpi2.metric("Higher-priority sites", f"{(scored.priority == 'Higher priority').sum():,}")
kpi3.metric("Mean screening score", f"{scored.suitability_score.mean():.1f}/100")

st.subheader("2. Interactive site-priority map")
fig = px.scatter_map(
    scored, lat="latitude", lon="longitude", color="suitability_score",
    size="buildings", hover_name="settlement",
    hover_data={"priority":True,"distance_to_grid_km":":.1f","buildings":True,
                "suitability_score":":.1f","latitude":False,"longitude":False},
    color_continuous_scale="RdYlGn", range_color=(0,100), zoom=7,
    center={"lat":13.0,"lon":5.0}, height=560,
    labels={"suitability_score":"Screening score"}
)
fig.update_layout(map_style="open-street-map", margin={"r":0,"t":0,"l":0,"b":0})
st.plotly_chart(fig, use_container_width=True)

st.subheader("3. Ranked candidate sites")
ranked = scored.sort_values("suitability_score", ascending=False)
show_cols = ["settlement","suitability_score","priority","buildings","distance_to_grid_km",
             "schools","health_facilities","markets","distance_to_existing_minigrid_km",
             "ghi_kwh_m2_day","slope_degrees"]
st.dataframe(ranked[show_cols].round(2), use_container_width=True, hide_index=True)

st.subheader("4. Exploratory AI: candidate-site groupings")
st.caption("K-means groups sites with similar demand, grid-gap, service, solar and terrain indicators. Clusters are exploratory patterns, not labels of investment viability.")
features = ["demand_score","grid_gap_score","services_score","mini_grid_gap_score","solar_score","terrain_score"]
if len(scored) >= 2:
    n_clusters = st.slider("Number of exploratory groups", 2, min(6, len(scored)), min(3, len(scored)))
    X = StandardScaler().fit_transform(scored[features])
    model = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    scored["cluster"] = model.fit_predict(X).astype(str)
    st.write(scored.groupby("cluster")[["buildings","distance_to_grid_km","suitability_score"]].mean().round(2))
else:
    st.info("At least two valid sites are required for clustering.")

st.subheader("5. Download results")
csv = ranked.to_csv(index=False).encode("utf-8")
st.download_button("Download ranked sites (CSV)", csv, "solarscope_sokoto_ranked_sites.csv", "text/csv")
geo = {
    "type":"FeatureCollection",
    "features":[
        {"type":"Feature","properties":{k:(None if pd.isna(v) else (float(v) if isinstance(v,(np.floating,)) else int(v) if isinstance(v,(np.integer,)) else v))
         for k,v in row.items() if k not in ["latitude","longitude"]},
         "geometry":{"type":"Point","coordinates":[float(row["longitude"]),float(row["latitude"])]}}
        for row in ranked.to_dict(orient="records")
    ]
}
st.download_button("Download ranked sites (GeoJSON)", json.dumps(geo), "solarscope_sokoto_ranked_sites.geojson", "application/geo+json")

with st.expander("Methodology, limitations and responsible use"):
    st.markdown("""
**What the score means:** a transparent weighted multi-criteria screening index. It combines settlement size (buildings as a demand proxy), distance from the mapped distribution grid, community services, distance from existing mini-grids, global horizontal irradiation (GHI), and slope.

**What it does not mean:** the score is not a probability of project success, a forecast of electricity demand, a technical system design, or proof of land availability.

**Important limitations:**
- Use actual REA settlement records and verified infrastructure layers for any real-world analysis.
- Do not use synthetic demo records as evidence.
- A settlement's distance from a mapped MV line is not proof of grid absence, connection cost, or service quality.
- GHI values must come from a documented solar-resource source and be spatially matched to each site.
- Building counts are only a proxy for demand. Validate with household, business, public-facility and productive-use surveys.
- Slope is a preliminary terrain indicator; exclude protected areas, water bodies, flood-prone land, unsuitable land cover and disputed land through additional screening.
- Ground-truth shortlisted sites and conduct load assessment, community consultation, land due diligence, engineering design and financial modelling before investment.
""")
st.caption("SolarScope AI | Research prototype | Data sources must be cited in every published analysis.")
