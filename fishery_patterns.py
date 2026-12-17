"""Fishery Patterns Mapping (FPM) interactive page for CatchViz.

Displays cleaned 70% consensus fishing grounds color-coded by 100% mass-conserving
active fishing effort (active fishers / km² / day) dynamically recalculated for the
selected gear(s), village(s)/community, season, effort tier, and closure suitability.
"""

from __future__ import annotations

import json
import math
import sqlite3
from pathlib import Path

import altair as alt
import geopandas as gpd
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pydeck as pdk
import streamlit as st

st.set_page_config(page_title="Fishery Patterns Mapping", layout="wide")

FPM_GPKG_PATH = Path("shapefiles/fpm_grounds_app.gpkg")

EFFORT_TIERS = [
    "Low (< 5)",
    "Moderate (5–25)",
    "High (25–100)",
    "Very High (> 100)",
]

SEASON_MAP = {
    "Annual (37% Kaskazi / 63% Kusi)": "annual",
    "Kusi (SE Monsoon)": "kusi",
    "Kaskazi (NE Monsoon)": "kaskazi",
}


@st.cache_data
def load_fpm_data(gpkg_path: str):
    gdf = gpd.read_file(gpkg_path, layer="fishing_grounds")
    if gdf.crs != "EPSG:4326":
        gdf = gdf.to_crs(epsg=4326)
    with sqlite3.connect(gpkg_path) as conn:
        effort_gs = pd.read_sql_query("SELECT * FROM effort_by_gear_season", conn)
        villages_df = pd.read_sql_query("SELECT * FROM ground_villages", conn)
    return gdf, effort_gs, villages_df


def effort_tier_label(val: float) -> str:
    if pd.isna(val) or val < 5.0:
        return "Low (< 5)"
    if val < 25.0:
        return "Moderate (5–25)"
    if val < 100.0:
        return "High (25–100)"
    return "Very High (> 100)"


def effort_to_rgba(values: np.ndarray, vmin: float = 0.1, vmax: float = 300.0, alpha: int = 205) -> list[list[int]]:
    """Map active fishers/km²/day to log-scaled inferno_r RGBA colors."""
    cmap = plt.get_cmap("inferno_r")
    norm = mcolors.LogNorm(vmin=vmin, vmax=vmax, clip=True)
    colors = []
    for v in values:
        if pd.isna(v) or v <= 0:
            colors.append([180, 195, 205, 110])
        else:
            r, g, b, _ = cmap(norm(max(float(v), vmin)))
            colors.append([int(r * 255), int(g * 255), int(b * 255), alpha])
    return colors


def compute_view_state(gdf: gpd.GeoDataFrame) -> pdk.ViewState:
    if gdf.empty:
        return pdk.ViewState(latitude=-6.5, longitude=39.4, zoom=6.2, pitch=0)
    minx, miny, maxx, maxy = gdf.total_bounds
    lat = float((miny + maxy) / 2.0)
    lon = float((minx + maxx) / 2.0)
    span = max(maxx - minx, maxy - miny, 0.05)
    # Approximate Web Mercator zoom from geographic bounding span
    zoom = max(5.6, min(12.2, 8.6 - math.log2(span)))
    return pdk.ViewState(latitude=lat, longitude=lon, zoom=zoom, pitch=0)


# --- Header ---
st.markdown("# 🗺️ Fishery Patterns Mapping (FPM)")
st.caption(
    "Cleaned 70% consensus fishing grounds across Tanzania, color-coded by mass-conserving "
    "active fishing effort (active fishers / km² / day; Frame Survey × Catch-Weighted Gear Shares × FPM Spatial Weights, p_active = 0.60)."
)

if not FPM_GPKG_PATH.exists():
    st.error(f"FPM data file not found at `{FPM_GPKG_PATH}`.")
    st.stop()

fg_gdf, effort_gs, villages_df = load_fpm_data(str(FPM_GPKG_PATH))

# --- Sidebar Filters ---
st.sidebar.header("Filters ⚙️")

all_mmas = sorted(fg_gdf["primary_mma"].dropna().unique().tolist())
selected_mmas = st.sidebar.multiselect(
    "MMA / District:",
    options=all_mmas,
    default=[],
    placeholder="All MMAs / Districts",
    key="fpm_mma_filter",
)

# Nested Village / Community filter strictly scoped to the selected MMA(s)
if selected_mmas:
    sel_mma_set = set(selected_mmas)
    in_selected_mma = villages_df["mma_list"].fillna("").apply(
        lambda s: any(m.strip() in sel_mma_set for m in s.split(";"))
    )
    avail_villages = sorted(
        villages_df.loc[in_selected_mma, "village_clean"].dropna().unique().tolist()
    )
    # Prune stale village selections if the user changed the MMA filter
    if "fpm_village_filter" in st.session_state:
        st.session_state["fpm_village_filter"] = [
            v for v in st.session_state["fpm_village_filter"] if v in avail_villages
        ]
    selected_villages = st.sidebar.multiselect(
        "↳ Village / Community (incl. CFMA members):",
        options=avail_villages,
        default=[],
        placeholder=f"All villages in selected MMA(s) ({len(avail_villages)})",
        key="fpm_village_filter",
        help="Strictly filtered to villages/communities belonging to the selected MMA(s), including CFMA member villages.",
    )
else:
    selected_villages = []
    if "fpm_village_filter" in st.session_state:
        st.session_state["fpm_village_filter"] = []
    st.sidebar.caption("↳ Select an MMA / District above to refine by Village / Community.")

all_gears = sorted(effort_gs["gear"].dropna().unique().tolist())
selected_gears = st.sidebar.multiselect(
    "Gear Type(s):",
    options=all_gears,
    default=all_gears,
    key="fpm_gear_filter",
)

season_label = st.sidebar.radio(
    "Season:",
    options=list(SEASON_MAP.keys()),
    index=0,
    key="fpm_season_filter",
)
season_key = SEASON_MAP[season_label]

selected_tiers = st.sidebar.multiselect(
    "Effort Level (active fishers / km² / day):",
    options=EFFORT_TIERS,
    default=EFFORT_TIERS,
    key="fpm_effort_tier_filter",
)

closure_filter = st.sidebar.selectbox(
    "Closure Suitability:",
    options=[
        "All Fishing Grounds",
        "Temporary Closure Candidate",
        "Permanent Closure Candidate",
        "Either Temporary or Permanent Closure",
        "No Closure Reported",
    ],
    index=0,
    key="fpm_closure_filter",
)

# --- Dynamic Effort Recalculation for Selected Gear(s) & Season ---
if not selected_gears:
    st.warning("Select at least one gear type in the sidebar to compute fishing effort.")
    st.stop()

f_col = f"fishers_km2_day_{season_key}"
t_col = f"trips_km2_day_{season_key}"
af_col = f"active_fishers_day_{season_key}"

eff_sub = effort_gs[effort_gs["gear"].isin(selected_gears)].copy()
eff_agg = (
    eff_sub.groupby("fg_id", as_index=False)
    .agg(
        active_fishers_km2_day=(f_col, "sum"),
        trips_km2_day=(t_col, "sum"),
        active_fishers_day=(af_col, "sum"),
        selected_gears_used=("gear", lambda s: ", ".join(sorted(set(s)))),
    )
)

# Merge dynamic effort onto grounds
view_gdf = fg_gdf.merge(eff_agg, on="fg_id", how="inner")

# Apply MMA filter
if selected_mmas:
    view_gdf = view_gdf[view_gdf["primary_mma"].isin(selected_mmas)]

# Apply Village / Community filter
if selected_villages:
    v_fg_ids = set(villages_df.loc[villages_df["village_clean"].isin(selected_villages), "fg_id"])
    view_gdf = view_gdf[view_gdf["fg_id"].isin(v_fg_ids)]

# Apply Closure Suitability filter
if closure_filter == "Temporary Closure Candidate":
    view_gdf = view_gdf[view_gdf["temp_closure_any"] == 1]
elif closure_filter == "Permanent Closure Candidate":
    view_gdf = view_gdf[view_gdf["perm_closure_any"] == 1]
elif closure_filter == "Either Temporary or Permanent Closure":
    view_gdf = view_gdf[(view_gdf["temp_closure_any"] == 1) | (view_gdf["perm_closure_any"] == 1)]
elif closure_filter == "No Closure Reported":
    view_gdf = view_gdf[(view_gdf["temp_closure_any"] == 0) & (view_gdf["perm_closure_any"] == 0)]

# Assign & filter by Effort Level tier
view_gdf = view_gdf[view_gdf["active_fishers_km2_day"] > 0].copy()
view_gdf["effort_tier"] = view_gdf["active_fishers_km2_day"].map(effort_tier_label)
if selected_tiers:
    view_gdf = view_gdf[view_gdf["effort_tier"].isin(selected_tiers)].copy()

if view_gdf.empty:
    st.info("No fishing grounds match the current filter combination. Try widening your filters.")
    st.stop()

# Sort ascending so highest-effort hotspots render on top
view_gdf = view_gdf.sort_values("active_fishers_km2_day", ascending=True).reset_index(drop=True)

# --- KPI Summary Metrics ---
k1, k2, k3, k4 = st.columns(4)
k1.metric("Fishing Grounds", f"{len(view_gdf):,}")
k2.metric("Total Mapped Area", f"{view_gdf['eff_area_km2'].sum():,.1f} km²")
k3.metric("Median Active Effort", f"{view_gdf['active_fishers_km2_day'].median():.1f} fishers/km²/day")
n_temp = int((view_gdf["temp_closure_any"] == 1).sum())
n_perm = int((view_gdf["perm_closure_any"] == 1).sum())
k4.metric("Closure Candidates", f"{n_temp:,} Temp / {n_perm:,} Perm")

# --- Prepare GeoJSON with Color Coding & Clean Tooltip Fields ---
rgba_colors = effort_to_rgba(view_gdf["active_fishers_km2_day"].values)
view_gdf["fill_color"] = rgba_colors
view_gdf["effort_fmt"] = view_gdf["active_fishers_km2_day"].map(lambda v: f"{v:,.2f}")
view_gdf["trips_fmt"] = view_gdf["trips_km2_day"].map(lambda v: f"{v:,.2f}")
view_gdf["area_fmt"] = view_gdf["eff_area_km2"].map(lambda v: f"{v:,.3f}")
view_gdf["closure_status"] = view_gdf.apply(
    lambda r: (
        "Temporary & Permanent" if (r["temp_closure_any"] == 1 and r["perm_closure_any"] == 1)
        else "Temporary Closure" if r["temp_closure_any"] == 1
        else "Permanent Closure" if r["perm_closure_any"] == 1
        else "None"
    ),
    axis=1,
)
view_gdf["villages_short"] = view_gdf["villages_list"].fillna("").map(
    lambda s: (s[:95] + "…") if len(s) > 95 else (s or "—")
)

map_cols = [
    "fg_id", "unique_label", "primary_mma", "effort_fmt", "trips_fmt",
    "area_fmt", "selected_gears_used", "villages_short", "closure_status",
    "fill_color", "geometry",
]
geojson_data = json.loads(view_gdf[map_cols].to_json())

layer = pdk.Layer(
    "GeoJsonLayer",
    data=geojson_data,
    pickable=True,
    stroked=True,
    filled=True,
    extruded=False,
    get_fill_color="properties.fill_color",
    get_line_color=[40, 40, 40, 140],
    line_width_min_pixels=0.8,
)

tooltip = {
    "html": (
        "<b>{unique_label}</b> ({fg_id})<br/>"
        "<b>MMA:</b> {primary_mma}<br/>"
        "<b>Active Effort:</b> {effort_fmt} fishers/km²/day<br/>"
        "<b>Predicted Trips:</b> {trips_fmt} trips/km²/day<br/>"
        "<b>Area:</b> {area_fmt} km²<br/>"
        "<b>Gears:</b> {selected_gears_used}<br/>"
        "<b>Closure:</b> {closure_status}<br/>"
        "<b>Villages:</b> {villages_short}"
    ),
    "style": {"backgroundColor": "#1b263b", "color": "white", "fontSize": "12px"},
}

st.pydeck_chart(
    pdk.Deck(
        layers=[layer],
        initial_view_state=compute_view_state(view_gdf),
        tooltip=tooltip,
        map_style="light",
    ),
    height=560,
)

# Color-scale legend
st.markdown(
    """
    <div style="display:flex; align-items:center; gap:10px; margin-top:-8px; margin-bottom:14px; font-size:12px;">
      <b>Active Fishers / km² / day (log scale):</b>
      <span>0.1</span>
      <div style="flex:1; max-width:340px; height:12px; border-radius:4px; border:1px solid #999;
                  background: linear-gradient(to right, #fcffa4, #fca50a, #dd513a, #932667, #420a68, #000004);"></div>
      <span>300+</span>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- Analytical Summary Charts ---
c_left, c_right = st.columns(2)

with c_left:
    st.subheader("Top 15 Fishing Grounds by Active Effort Density")
    top15 = view_gdf.nlargest(15, "active_fishers_km2_day")[
        ["unique_label", "primary_mma", "active_fishers_km2_day", "eff_area_km2", "closure_status"]
    ]
    chart_top = (
        alt.Chart(top15)
        .mark_bar(cornerRadiusEnd=3)
        .encode(
            x=alt.X("active_fishers_km2_day:Q", title="Active Fishers / km² / day"),
            y=alt.Y("unique_label:N", sort="-x", title=None),
            color=alt.Color("primary_mma:N", title="MMA"),
            tooltip=[
                alt.Tooltip("unique_label:N", title="Ground"),
                alt.Tooltip("primary_mma:N", title="MMA"),
                alt.Tooltip("active_fishers_km2_day:Q", title="Fishers/km²/day", format=",.1f"),
                alt.Tooltip("eff_area_km2:Q", title="Area (km²)", format=",.3f"),
                alt.Tooltip("closure_status:N", title="Closure"),
            ],
        )
        .properties(height=360)
    )
    st.altair_chart(chart_top, use_container_width=True)

with c_right:
    st.subheader("Active Fishers / Day by Gear Type (Filtered Grounds)")
    gear_break = (
        eff_sub[eff_sub["fg_id"].isin(set(view_gdf["fg_id"]))]
        .groupby("gear", as_index=False)[af_col]
        .sum()
        .rename(columns={af_col: "active_fishers_day"})
        .sort_values("active_fishers_day", ascending=False)
    )
    chart_gear = (
        alt.Chart(gear_break)
        .mark_bar(cornerRadiusEnd=3, color="#2a9d8f")
        .encode(
            x=alt.X("active_fishers_day:Q", title="Total Active Fishers / day"),
            y=alt.Y("gear:N", sort="-x", title=None),
            tooltip=[
                alt.Tooltip("gear:N", title="Gear"),
                alt.Tooltip("active_fishers_day:Q", title="Active Fishers/day", format=",.1f"),
            ],
        )
        .properties(height=360)
    )
    st.altair_chart(chart_gear, use_container_width=True)

# --- Data Table & CSV Export ---
with st.expander(f"📋 View & Download Filtered Fishing Grounds Table ({len(view_gdf):,} grounds)"):
    display_cols = [
        "fg_id", "unique_label", "primary_mma", "active_fishers_km2_day",
        "trips_km2_day", "active_fishers_day", "eff_area_km2", "effort_tier",
        "selected_gears_used", "closure_status", "villages_list",
    ]
    out_tbl = view_gdf[display_cols].sort_values("active_fishers_km2_day", ascending=False)
    st.dataframe(out_tbl, use_container_width=True, hide_index=True)
    st.download_button(
        "⬇️ Download Filtered Data (CSV)",
        data=out_tbl.to_csv(index=False).encode("utf-8"),
        file_name=f"fpm_filtered_{season_key}.csv",
        mime="text/csv",
    )
