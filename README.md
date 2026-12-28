# SolarScope AI — Sokoto State

**AI-assisted geospatial screening for rural solar mini-grid site prioritisation.**

SolarScope AI is a research prototype that combines settlement demand proxies, electricity-grid proximity, community services, existing mini-grid proximity, solar resource and terrain indicators to rank candidate communities for further investigation.

> **Important:** The bundled demo records are synthetic and fictional. They exist only to demonstrate the interface. They are not real Sokoto settlements and must never be cited as empirical findings.

## Problem

Rural electrification planners need to prioritise communities for further energy-access assessment. Site screening requires more than sunshine: settlement demand, existing grid infrastructure, nearby mini-grids, services, terrain and land constraints all matter.

## MVP features

- CSV and GeoJSON upload
- User-controlled source-column mapping
- Transparent weighted multi-criteria suitability score
- Interactive site map
- Ranked candidate-site table
- Exploratory K-means grouping
- CSV and GeoJSON export
- Methodology and limitations panel

## Run locally

Python 3.10+ recommended.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit.

## Data acquisition — use the official sources

1. **Nigeria Electrification Atlas (REA):** https://nea.rea.gov.ng/data  
   Download Sokoto-state layers for:
   - General/off-grid settlements
   - MV distribution lines
   - Existing mini-grids
   - Surveyed settlements, if available for the study area

2. **Global Solar Atlas:** https://globalsolaratlas.info/  
   Obtain GHI or PVOUT for candidate locations. Record the metric, units, period, resolution and download date. The current prototype accepts a per-site `ghi_kwh_m2_day` value.

3. **GRID3 Nigeria:** https://grid3.org/geospatial-data-nigeria  
   Useful for settlement extents, population, boundaries and supporting infrastructure.

4. **Elevation:** WorldPop SRTM covariate information: https://hub.worldpop.org/geodata/summary?id=23424  
   Use an appropriate DEM to derive slope in QGIS or Python.

5. **OpenStreetMap:** https://www.openstreetmap.org/  
   Supplementary roads and amenities. Check OSM attribution and the applicable ODbL terms.

## Input schema

The app supports CSV or GeoJSON. The required concepts are:

| Field | Meaning | Unit |
|---|---|---|
| settlement | Community/site name | text |
| latitude | WGS84 latitude | decimal degrees |
| longitude | WGS84 longitude | decimal degrees |
| buildings | Number of buildings | count |
| distance_to_grid_km | Distance to mapped MV grid | km |

Optional fields:

| Field | Meaning | Default if omitted |
|---|---|---:|
| schools | Schools in/near settlement | 0 |
| health_facilities | Health facilities | 0 |
| markets | Markets | 0 |
| distance_to_existing_minigrid_km | Distance to existing mini-grid | 50 km |
| ghi_kwh_m2_day | Global horizontal irradiation | 5.5 |
| slope_degrees | Terrain slope | 2 degrees |

The app lets the user map their actual source column names to these concepts. Verify units and definitions before analysis. The defaults are only interface fallbacks, not observed data.

## Method

The prototype calculates six normalized indicators:

- Settlement demand proxy: log-transformed building count
- Grid gap: distance to mapped MV network
- Community services: combined school, health-facility and market counts
- Existing mini-grid gap: distance to mapped mini-grid
- Solar resource: GHI
- Terrain: lower slope scores more favourably

The user sets weights. The weighted score is rescaled to 0–100. K-means is used only to explore similarities between candidate sites; it is not trained on verified project-success labels and must not be described as a predictive success model.

## Suggested starting weights

These are initial design assumptions, not expert-validated weights:

- Demand proxy: 30%
- Distance from grid: 20%
- Community services: 15%
- Existing mini-grid gap: 10%
- Solar resource: 15%
- Terrain: 10%

Run sensitivity analysis by changing weights and checking whether the top-ranked sites remain stable.

## Critical limitations

- A screening score is not a bankable feasibility assessment.
- Distance from an MV line does not establish that grid supply is unavailable or unreliable.
- Building count is not electricity demand. Collect household, business, school, clinic and productive-use load data.
- GHI is not PV system output. PVOUT, losses, temperature, system design and storage affect yield.
- Slope alone does not establish land suitability. Add land cover, protected areas, flood risk, water bodies, ownership and community consent.
- Validate every shortlisted site with field surveys and engineering/economic analysis.
- Do not present synthetic demo results as real findings.

## Suggested next technical steps

1. Download official Sokoto REA datasets and inspect their schemas.
2. Prepare one clean settlement-point CSV/GeoJSON with verified coordinates and attributes.
3. Derive distances in a projected CRS (not directly in longitude/latitude).
4. Extract GHI/PVOUT and DEM-derived slope at each candidate site.
5. Add exclusion masks for protected land, water, flood exposure and unsuitable land cover.
6. Validate scores with local energy practitioners and field observations.
7. Add a reproducible notebook and data dictionary.

## Data attribution

Cite the Rural Electrification Agency / Nigeria Electrification Atlas and each source dataset's licence and attribution file. Cite Global Solar Atlas / Solargis for solar-resource data, GRID3/WorldPop for population/settlement layers, and OpenStreetMap contributors where used. Include dataset version, access date, spatial resolution, coordinate reference system and processing steps.

## Project status

MVP prototype. The bundled demo is synthetic. No real Sokoto site has yet been independently validated by this repository.
