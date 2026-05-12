# Riparian Buffer Analyzer (RBA) — North Dallas-Fort Worth

End-to-end geospatial cost-benefit analysis of riparian buffer restoration along
the NHD stream network in north DFW (Elm Fork Trinity, HUC 12030105).

## Headline result

| | |
|---|---|
| Streams analyzed | 161 NHD flowlines |
| Riparian zone area (30 m buffer) | 5,784 acres (4,266 land + 1,518 water) |
| Current native-vegetation cover (on land) | **46.3 %** |
| Target | 70 % |
| Restoration gap | **1,010 acres** |
| Mid-scenario CAPEX | $5.1 M |
| 30-year net NPV (3 % discount) | **+$16.7 M** |
| Benefit-cost ratio | **4.3 ×** |

Top-priority pilot: 10 catchments need ~$445 K to restore ~89 acres.

## What's in this repo

- `riparian_buffer_analyzer.ipynb` — the analysis, 14 numbered sections from data fetch to CBA
- `make_map.py` — standalone script that regenerates `rba_map.html` without Jupyter
- `rba_map.html` — interactive map (open in any browser, no setup)
- `launch_rba.bat` — Windows shortcut that activates the conda env and opens JupyterLab
- `*.gpkg`, `*.tif`, `*.csv` — analysis artifacts (each notebook cell loads from disk
  so it can be re-run independently)

## How to run

### Quick path (just see the map)
Double-click `rba_map.html`. That's the rendered output — satellite basemap,
priority choropleth, cost-allocation choropleth, 303(d)-impaired streams in red,
click-popups on every feature.

### Full pipeline (reproduce from scratch)
```bash
conda create -n rba python=3.12 -c conda-forge -y
conda activate rba
conda install -c conda-forge -y \
    pynhd pygeohydro py3dep leafmap geopandas rioxarray rasterio \
    ipywidgets ipyleaflet jupyterlab matplotlib pysheds folium requests
jupyter lab riparian_buffer_analyzer.ipynb
```
Run cells top-to-bottom. First-pass data fetches take ~2–3 minutes total
(NHD flowlines, NLCD raster, 3DEP DEM, ATTAINS impairment listings).

On Windows, the included `launch_rba.bat` handles env activation and notebook launch
in one double-click.

## Tech stack

- **Data**: USGS NHDPlus (streams + catchments), MRLC NLCD 2021 (land cover),
  USGS 3DEP (elevation), EPA ATTAINS (303(d) impairments)
- **Geospatial**: GeoPandas, rioxarray, rasterio, Shapely, pyproj
- **Hydrology**: pysheds (D8 flow accumulation)
- **HyRiver suite**: pynhd, pygeohydro, py3dep
- **Mapping**: leafmap (folium backend for HTML, ipyleaflet backend for Jupyter)
- **Economics**: 30-year NPV at 3 % OMB discount; benefit values from peer-reviewed meta-analyses

## Methodology notes

- All spatial analysis in **EPSG:5070** (NAD83 Conus Albers, equal-area) so acreage
  math is honest. NLCD reprojection uses nearest-neighbor resampling (categorical data).
- "Riparian-suitable" cover = NLCD codes 41, 42, 43, 52, 90, 95
  (deciduous/evergreen/mixed forest, shrub/scrub, woody/emergent wetlands).
- "Impervious" cover = NLCD codes 22, 23, 24 (Developed Low/Med/High); excludes
  21 (Open Space, mostly lawn — still infiltrates).
- Priority composite per catchment = 0.5 × impervious + 0.2 × mean slope + 0.3 × cover deficit,
  each normalized 0–1, then quintile-binned to 1–5.
- Restoration gap denominator excludes the stream channel itself (Open Water class)
  to avoid implying the river should be reforested.

## Caveats

- Per-acre benefit values are uniform averages from literature; real values
  vary by slope, downstream population, soil infiltration capacity.
- Priority-weighted budget allocation is heuristic. A production version
  would optimize at the margin (next dollar wherever marginal B/C is highest).
- The 70 % cover target follows water-quality-buffer convention; habitat-focused
  targets are higher (~90 %).
- NLCD 2021 lags current conditions by 2–3 years. A Sentinel-2 NDVI ground-truth
  pass would tighten the cover estimates.
