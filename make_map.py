"""
Build the RBA interactive map and save to a standalone HTML file.

Uses leafmap's folium backend (server-side HTML rendering), so this script
runs end-to-end as a normal Python process - no Jupyter kernel involved.
The output is a self-contained .html that opens in any browser.
"""
from pathlib import Path

import geopandas as gpd
import leafmap.foliumap as leafmap

HERE = Path(__file__).parent
OUT  = HERE / "rba_map.html"

print(">>> Loading layers...")
import pandas as pd
flowlines  = gpd.read_file(HERE / "flowlines_with_303d.gpkg").to_crs(4326)
buffer_    = gpd.read_file(HERE / "riparian_buffer_30m.gpkg").to_crs(4326)
catchments = gpd.read_file(HERE / "catchments_priority.gpkg").to_crs(4326)

# If CBA results exist, merge them into the catchments so we can render a
# second choropleth coloured by restoration cost allocation.
cba_path = HERE / "cba_results.csv"
if cba_path.exists():
    cba = pd.read_csv(cba_path)
    catchments = catchments.merge(
        cba[["featureid", "share_acres", "cost_usd"]],
        on="featureid", how="left",
    )
    print(f"    merged CBA cost columns into catchments")

print(f"    {len(flowlines)} flowlines, {len(buffer_)} buffer, "
      f"{len(catchments)} catchments")

m = leafmap.Map(center=[33.075, -96.925], zoom=11)
m.add_basemap("SATELLITE")

# Catchments choropleth by priority class
try:
    m.add_data(
        catchments,
        column="priority_class",
        scheme="EqualInterval",
        k=5,
        cmap="RdYlGn_r",
        layer_name="Restoration priority (1-5)",
    )
except Exception as exc:
    print(f"[note] choropleth failed ({exc}); falling back to plain fill")
    m.add_gdf(
        catchments,
        layer_name="Catchments",
        style={"color": "black", "fillColor": "orange",
               "fillOpacity": 0.25, "weight": 0.4},
    )

# Second choropleth: restoration cost allocation ($/catchment).
# Built manually with folium.GeoJson so we can suppress the legend (the
# layer name in the control panel already explains it, and a second branca
# colormap stacks on top of the priority legend in the bottom-right corner).
if "cost_usd" in catchments.columns:
    try:
        import folium
        import branca.colormap as cm
        cost_series = catchments["cost_usd"].dropna()
        cost_cmap = cm.LinearColormap(
            colors=["#fff7ec", "#fee8c8", "#fdbb84", "#e34a33", "#7f0000"],
            vmin=float(cost_series.min()),
            vmax=float(cost_series.max()),
        )
        def _cost_style(feat):
            v = feat["properties"].get("cost_usd")
            return {
                "fillColor": cost_cmap(v) if v is not None else "#cccccc",
                "color": "black",
                "weight": 0.3,
                "fillOpacity": 0.6,
            }
        folium.GeoJson(
            catchments.to_json(),
            name="Restoration cost allocation ($/catchment)",
            style_function=_cost_style,
            tooltip=folium.GeoJsonTooltip(
                fields=["featureid", "priority_class",
                        "impervious_pct", "share_acres", "cost_usd"],
                aliases=["Catchment ID:", "Priority class:",
                         "Impervious %:", "Acres to restore:",
                         "Cost ($):"],
                localize=True, sticky=False,
            ),
            show=False,  # off by default so priority is the headline view
        ).add_to(m)

        # Manual legend pinned to the bottom-left so it doesn't collide with
        # the priority-class legend that branca auto-renders in the
        # bottom-right corner. Not draggable like the branca legend, but
        # placed out of the way.
        lo = int(cost_series.min())
        hi = int(cost_series.max())
        cost_legend_html = f"""
<div style="
    position: fixed;
    bottom: 18px;
    left: 18px;
    z-index: 1000;
    background: rgba(255,255,255,0.94);
    padding: 8px 10px;
    border: 1px solid #888;
    border-radius: 4px;
    font-family: sans-serif;
    font-size: 11px;
    box-shadow: 0 1px 4px rgba(0,0,0,0.2);
    line-height: 1.3;
">
  <div style="font-weight:600; margin-bottom:4px;">
    Restoration cost ($/catchment)
  </div>
  <div style="
      background: linear-gradient(to right,
          #fff7ec, #fee8c8, #fdbb84, #e34a33, #7f0000);
      width: 200px; height: 12px;
      border: 1px solid #aaa;
  "></div>
  <div style="display:flex; justify-content:space-between;
              margin-top:2px; font-size:10px;">
    <span>${lo:,}</span>
    <span>${hi:,}</span>
  </div>
  <div style="font-size:9px; color:#666; margin-top:3px; font-style:italic;">
    toggle "Restoration cost allocation" to display the layer
  </div>
</div>
"""
        m.get_root().html.add_child(folium.Element(cost_legend_html))
    except Exception as exc:
        print(f"[note] cost choropleth failed ({exc})")

# Buffer outline (transparent fill)
m.add_gdf(
    buffer_, layer_name="30 m Riparian Buffer",
    style={"color": "#1f77b4", "fillColor": "#1f77b4",
           "fillOpacity": 0.0, "weight": 1.5},
)

# Impaired vs healthy flowlines (if 303d info exists)
if "impaired" in flowlines.columns:
    imp     = flowlines[flowlines["impaired"]]
    healthy = flowlines[~flowlines["impaired"]]
    if len(imp):
        m.add_gdf(
            imp, layer_name=f"303(d) Impaired flowlines ({len(imp)})",
            style={"color": "#d62728", "weight": 3, "opacity": 0.95},
        )
    m.add_gdf(
        healthy, layer_name=f"NHD Flowlines ({len(healthy)})",
        style={"color": "#000080", "weight": 1.5, "opacity": 0.9},
    )
else:
    m.add_gdf(
        flowlines, layer_name="NHD Flowlines",
        style={"color": "#000080", "weight": 1.5, "opacity": 0.9},
    )

# Explicit layer control with `collapsed=False` so the panel is open on load.
import folium
folium.LayerControl(collapsed=False, position="topright").add_to(m)

m.to_html(str(OUT))
print(f">>> Saved {OUT}")
print(f"Open it: file:///{OUT.resolve().as_posix()}")
