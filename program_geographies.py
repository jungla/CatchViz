import streamlit as st
import folium
import geopandas as gpd
import pandas as pd
from streamlit_folium import st_folium

st.set_page_config(layout="wide")

# CSS snippet to remove the default blue square/outline when a map polygon is clicked
st.markdown(
    """
    <style>
    .leaflet-interactive:focus {
        outline: none !important;
    }
    svg:focus {
        outline: none !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# Using the abstract meridian grid globe for a clean data-focused feel
st.markdown("# 🌐 WCS Tanzania Marine Program Areas")
st.caption("Live, synchronized spatial distribution of regional development projects")

# 1. Configuration 
GOOGLE_SHEET_URL = "https://docs.google.com/spreadsheets/d/1XsjrpSbwfzijQiE09-mNfKnBVZ_pe89sr8GF6GTK07Q/export?format=csv&gid=1881832883"

SHAPEFILE_CMA_PATH = "shapefiles/WCS_Project_Areas_v2.gpkg"
SHAPEFILE_MPA_PATH = "shapefiles/MPAs_TZ_ZNZ.gpkg"

# Updated colors to be highly distinguishable
INITIATIVE_COLORS = {
    "MPA authority support": "#1f77b4",     # Blue
    "Ecosystem restoration": "#ff7f0e",     # Orange
    "Infrastructure support": "#2ca02c",    # Green
    "Governance support": "#9467bd",        # Purple
    "Ecosystem assessment": "#8c564b",      # Brown
    "Fisheries management": "#e377c2",      # Pink
    "Livelihood support": "#d62728"         # Red
}

# 2. Programmatic Controls: Sidebar to clear cache or force data fetch
with st.sidebar:
    st.header("⚡ Sync Management")
    if st.button("🔄 Force Fetch Live Sheet Data"):
        st.cache_data.clear()
        st.success("Cache cleared! Fetching fresh rows...")
        st.rerun()

# 3. Reading the live Google Sheet dynamically
@st.cache_data(ttl=60)
def fetch_live_sheet(url):
    try:
        df = pd.read_csv(url)
        # Clean string columns and handle empty 'nan' cells
        df['CMA/CMG'] = df['CMA/CMG'].astype(str).str.strip()
        df['General Description'] = df['General Description'].fillna("").astype(str).str.strip()
        df['Specific Intervention'] = df['Specific Intervention'].fillna("").astype(str).str.strip()
        
        # Filter out completely empty rows
        df = df[(df['CMA/CMG'] != "nan") & (df['CMA/CMG'] != "")]

        def process_group(g):
            # 1. Get UNIQUE categories for the colored squares on the map
            unique_cats = [c for c in g['General Description'].unique() if c and c.lower() != 'nan']
            
            # 2. Build the detailed intervention text for the top panel, INCLUDING the color box
            panel_lines = []
            for cat in unique_cats:
                color = INITIATIVE_COLORS.get(cat, "#7f7f7f")
                
                # HTML for the small colored box next to the text
                color_box_html = f'<div style="display:inline-block; width:12px; height:12px; background-color:{color}; border-radius:2px; margin-right:6px; border:1px solid #666; vertical-align:middle;"></div>'
                
                # Find all specific interventions belonging to this category
                interventions = [
                    i for i in g[g['General Description'] == cat]['Specific Intervention'].unique() 
                    if i and i.lower() != 'nan'
                ]
                if interventions:
                    # Format as: "[Box] Category: Intervention 1, Intervention 2"
                    panel_lines.append(f"<div style='margin-bottom:4px;'>{color_box_html}<b>{cat}:</b> {', '.join(interventions)}</div>")
                else:
                    panel_lines.append(f"<div style='margin-bottom:4px;'>{color_box_html}<b>{cat}</b></div>")
                    
            return pd.Series({
                'Categories': unique_cats,
                'ActivitiesHTML': "".join(panel_lines) # Multi-line string for the UI panel
            })
            
        return df.groupby('CMA/CMG').apply(process_group).reset_index()
    except Exception as e:
        st.error(f"Error connecting to Google Sheet: {e}")
        return None

# 4. Loading the static Shapefile framework
@st.cache_data
def load_base_shapefile(path):
    try:
        gdf = gpd.read_file(path)
        if gdf.crs != "EPSG:4326":
            gdf = gdf.to_crs(epsg=4326)
        if 'name' in gdf.columns:
            gdf['name'] = gdf['name'].astype(str).str.strip()
        return gdf
    except Exception as e:
        st.error(f"Error loading local shapefile framing: {e}")
        return None

# Load all datasets
grouped_interventions = fetch_live_sheet(GOOGLE_SHEET_URL)
cma_spatial_gdf = load_base_shapefile(SHAPEFILE_CMA_PATH)
mpa_spatial_gdf = load_base_shapefile(SHAPEFILE_MPA_PATH)

if grouped_interventions is not None and cma_spatial_gdf is not None and mpa_spatial_gdf is not None:
    
    # 5. Live left-join merge
    merged_gdf = cma_spatial_gdf.merge(grouped_interventions, left_on='name', right_on='CMA/CMG', how='left')
    
    # Ensure missing data is handled smoothly after the merge
    merged_gdf['Categories'] = merged_gdf['Categories'].apply(lambda x: x if isinstance(x, list) else [])
    merged_gdf['ActivitiesHTML'] = merged_gdf['ActivitiesHTML'].fillna("")

    # 6. Center map canvas safely (ignoring empty geometries)
    valid_geoms = merged_gdf[merged_gdf.geometry.notna() & ~merged_gdf.geometry.is_empty]
    
    if not valid_geoms.empty:
        center_lat = valid_geoms.geometry.centroid.y.mean()
        center_lon = valid_geoms.geometry.centroid.x.mean()
    else:
        # Fallback if no valid geometry is found
        center_lat, center_lon = -6.0, 39.0 
        
    m = folium.Map(location=[center_lat, center_lon], zoom_start=10, tiles="OpenStreetMap")

    # Draw MPA Background Layer FIRST
    folium.GeoJson(
        mpa_spatial_gdf,
        style_function=lambda x: {
            "fillColor": "#add8e6",
            "color": "#00008b",
            "weight": 1.5,
            "fillOpacity": 0.15,
            "dashArray": "4 4"
        },
        tooltip=folium.GeoJsonTooltip(fields=["name"], aliases=["MPA:"]) if 'name' in mpa_spatial_gdf.columns else None,
        name="Marine Protected Areas (MPA)"
    ).add_to(m)

    # Draw CFMA Base Boundaries with hover highlight (TOOLTIP REMOVED)
    folium.GeoJson(
        merged_gdf,
        style_function=lambda x: {
            "fillColor": "#f8f9fa",
            "color": "#495057",
            "weight": 2,
            "fillOpacity": 0.4
        },
        highlight_function=lambda x: {
            "fillColor": "#e9ecef",
            "color": "#000000",
            "weight": 3,
            "fillOpacity": 0.6
        },
        name="Community Managed Area (CMA)"
    ).add_to(m)

    folium.LayerControl().add_to(m)

    # 7. Render combined text labels and contextual indicator blocks
    for _, row in merged_gdf.iterrows():
        
        # Skip if geometry is missing or completely empty
        if pd.isna(row.geometry) or row.geometry.is_empty:
            continue
            
        # Get an interior point for the marker so labels stay inside curved coastal polygons
        rep_pt = row.geometry.representative_point()
        c_lat = rep_pt.y
        c_lon = rep_pt.x
        cma_name = str(row.get('name', ''))
        
        # Build the badge squares HTML
        v_interventions = row["Categories"]
        badge_html = ""
        
        if v_interventions and len(v_interventions) > 0:
            for item in v_interventions:
                color = INITIATIVE_COLORS.get(item, "#7f7f7f")
                badge_html += f'<div style="width: 14px; height: 14px; background-color: {color}; border: 1.5px solid #ffffff; border-radius: 3px; display: inline-block; margin-right: 3px; box-shadow: 0px 1px 3px rgba(0,0,0,0.3);" title="{item}"></div>'
        
        # Combine the label and the badges into a single stacked column (flex-direction: column)
        combined_marker_html = f"""
        <div style="
            pointer-events: none;
            display: flex; 
            flex-direction: column; 
            align-items: center; 
            transform: translate(-50%, -50%);
        ">
        """
        
        # Add the CMA Label (if it exists)
        if cma_name and cma_name != "nan":
            combined_marker_html += f"""
            <div style="
                font-size: 11px; 
                font-weight: 700; 
                color: #212529; 
                text-shadow: 1px 1px 2px #fff, -1px -1px 2px #fff, 1px -1px 2px #fff, -1px 1px 2px #fff; 
                white-space: nowrap; 
                margin-bottom: 2px;
            ">{cma_name}</div>
            """
            
        # Add the Badges row directly underneath (if they exist)
        if badge_html:
            combined_marker_html += f"""
            <div style="display: flex; white-space: nowrap; padding: 2px;">{badge_html}</div>
            """
            
        combined_marker_html += "</div>"
        
        # Plot the single combined marker at the center of the shape
        if (cma_name and cma_name != "nan") or badge_html:
            folium.Marker(
                location=[c_lat, c_lon],
                icon=folium.DivIcon(html=combined_marker_html, icon_anchor=(0, 0))
            ).add_to(m)

    # 8. Render App Interface
    
    # Read the map state from session state FIRST to prevent layout jumping
    map_state = st.session_state.get("wcs_map", {})
    
    # Determine what text and color to display in the info box
    info_text = "👆 <b>Click on any CMA on the map</b> to view its specific active interventions here."
    bg_color = "#e9ecef" # Default gray-ish background
    
    if map_state and map_state.get("last_active_drawing"):
        clicked_props = map_state["last_active_drawing"]["properties"]
        area_name = clicked_props.get("name", "Selected Area")
        
        # Look for our pre-formatted HTML string containing the Specific Interventions
        if "ActivitiesHTML" in clicked_props:
            activities = clicked_props["ActivitiesHTML"]
            if activities:
                info_text = f"<div style='margin-bottom:8px; font-size:16px;'><b>📍 {area_name} Interventions:</b></div>{activities}"
                bg_color = "#d4edda" # Success green
            else:
                info_text = f"<b>📍 {area_name}:</b> No active interventions registered at this time."
                bg_color = "#fff3cd" # Warning yellow
        else:
            info_text = f"<b>📍 {area_name}</b> (Marine Protected Area layer selected)"
            bg_color = "#cce5ff" # Info blue
            
    # Render the fixed-height dynamic info container BEFORE the map so nothing shifts
    st.markdown(
        f"""
        <div style="min-height: 55px; padding: 15px; border-radius: 8px; background-color: {bg_color}; margin-bottom: 15px; border: 1px solid #ced4da; display: flex; flex-direction: column; justify-content: center;">
            <span style="font-size: 15px; color: #212529; margin: 0; line-height: 1.4;">{info_text}</span>
        </div>
        """, 
        unsafe_allow_html=True
    )

    # Render the map (only return last_active_drawing to avoid reruns on pan/zoom)
    st_folium(
        m,
        width="100%",
        height=650,
        key="wcs_map",
        returned_objects=["last_active_drawing"],
    )

    # Color legend below the map
    legend_items = "".join(
        f'<span style="display:inline-flex; align-items:center; font-size:13px; color:#212529; font-weight:500;">'
        f'<span style="width:12px; height:12px; background-color:{color}; border-radius:3px; '
        f'border:1px solid rgba(0,0,0,0.3); display:inline-block; margin-right:6px;"></span>'
        f'{label}</span>'
        for label, color in INITIATIVE_COLORS.items()
    )
    st.markdown(
        f'<div style="display:flex; flex-wrap:wrap; gap:10px 18px; padding:10px 14px; '
        f'background-color:#f8f9fa; border:1px solid #e9ecef; border-radius:8px; margin-top:8px;">'
        f'{legend_items}</div>',
        unsafe_allow_html=True,
    ) 
            
else:
    st.info("Configuration check: Awaiting data from both web source connection and filesystem path frameworks.")