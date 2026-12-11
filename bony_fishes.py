import random
import streamlit as st
import pandas as pd
import numpy as np
import altair as alt
from datetime import date
import pydeck as pdk
from pydeck.types import String

from fishualize import fish, fish_palettes, get_fishape_data_uri

st.set_page_config(page_title="Bony Fishes Landings Dashboard", layout="wide")

# --- Bony Fish (Osteichthyes / Actinopterygii) Palette Selection ---
NON_BONY_PALETTES = {
    "Ginglymostoma_cirratum",  # Nurse shark
    "Prionace_glauca",         # Blue shark
    "Taeniura_lymma",          # Bluespotted ribbontail ray
    "Zapteryx_brevirostris",   # Lesser guitarfish
    "Petromyzon_marinus",      # Sea lamprey (jawless fish)
}
BONY_FISH_PALETTES = [sp for sp in fish_palettes() if sp not in NON_BONY_PALETTES]

# Pick a random bony fish colormap once per browser session (changes on every page load/reload)
if "bony_fish_palette" not in st.session_state:
    st.session_state["bony_fish_palette"] = random.choice(BONY_FISH_PALETTES)

ACTIVE_PALETTE_NAME = st.session_state["bony_fish_palette"]
ACTIVE_COLORS = fish(n=7, option=ACTIVE_PALETTE_NAME)
PRIMARY_COLOR = ACTIVE_COLORS[1]
SECONDARY_COLOR = ACTIVE_COLORS[3]
ACCENT_COLOR = ACTIVE_COLORS[5]


def hex_to_rgba(hex_color: str, alpha: int = 180) -> list[int]:
    h = hex_color.lstrip("#")
    return [int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha]


@st.cache_data
def read_data(filename):
    df = pd.read_csv(filename, low_memory=False)
    return df


def get_default_active_sites(df, col_name, dt_col='datetime', recency_days=180, min_median_ratio=0.15):
    """Select sites with recent data and substantial sample sizes relative to other sites."""
    if col_name not in df.columns or df[col_name].dropna().empty:
        return []
    max_dt = df[dt_col].max()
    recent_cutoff = max_dt - pd.Timedelta(days=recency_days)

    stats = df.dropna(subset=[col_name]).groupby(col_name).agg(
        total_records=(dt_col, 'count'),
        last_record=(dt_col, 'max')
    )
    median_records = stats['total_records'].median()
    active = stats[
        (stats['last_record'] >= recent_cutoff) &
        (stats['total_records'] >= median_records * min_median_ratio)
    ].index.tolist()

    return sorted(active) if active else sorted(stats.index.tolist())


df = read_data('kobo_data/CATCH_kobo_data.csv')

# --- Sidebar Filters ---
st.sidebar.header("Filters ⚙️")

if df.empty:
    st.warning("No data loaded. Please check your CSV file and column headers.")
    st.stop()

df['datetime'] = pd.to_datetime(df['today'], format='mixed', errors='coerce')
df = df.dropna(subset=['datetime'])
df['today'] = df['datetime'].dt.date

time_agg = st.sidebar.selectbox(
    "Select Time Aggregation:",
    options=["Daily", "Weekly", "Monthly", "Yearly"],
    index=2  # Default to Monthly for multi-year catch data
)
freq_map = {"Daily": "D", "Weekly": "W-MON", "Monthly": "MS", "Yearly": "YS"}
freq = freq_map[time_agg]

min_date = max(date(2022, 1, 1), df['today'].min())
max_date = df['today'].max()

date_range = st.sidebar.date_input(
    "Select Date Range:",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
    key='bony_date_filter'
)

start_date, end_date = date_range if len(date_range) == 2 else (min_date, max_date)

all_sites = sorted(df['landing_site'].dropna().unique())
default_sites = get_default_active_sites(df, 'landing_site', dt_col='datetime')
selected_sites = st.sidebar.multiselect(
    "Select Site(s):",
    options=all_sites,
    default=default_sites,
    key='bony_site_filter',
    help="Defaults to sites with ongoing data collection in the past 6 months and substantial record counts."
)

all_groups = sorted(df['group_catch'].dropna().unique())
default_groups = [g for g in ['reef_fish', 'tuna_like', 'small_pelagic'] if g in all_groups]
selected_groups = st.sidebar.multiselect(
    "Select Group(s):",
    options=all_groups,
    default=default_groups if default_groups else all_groups,
    key='bony_group_filter'
)

# --- Apply Filters ---
filtered_df = df[
    (df['today'] >= start_date) &
    (df['today'] <= end_date) &
    (df['landing_site'].isin(selected_sites)) &
    (df['group_catch'].isin(selected_groups))
].copy()

# --- Header ---
st.markdown("""
    <style>
    .h1-custom {
        font-family: 'Futura', sans-serif;
        font-size: 30px !important;
        font-weight: bold;
        margin-bottom: 0;
    }
    .h2-custom {
        font-family: 'Futura', sans-serif;
        font-size: 50px !important;
        color: silver;
        font-weight: bold;
        margin-top: 0;
    }
    </style>
    <h1 class="h1-custom">Field Activities</h1>
    <h2 class="h2-custom">Landings of Bony Fishes</h2>
""", unsafe_allow_html=True)

st.markdown(
    f"Visualizing data from **{start_date.strftime('%Y-%m-%d')}** to **{end_date.strftime('%Y-%m-%d')}** "
    f"for sites: **{', '.join(selected_sites) if selected_sites else 'None'}**."
)
st.markdown("---")

if filtered_df.empty:
    st.warning("No data available for the selected filters. Showing a preview of all loaded data.")
    st.header("Original Data Preview (Top 10 rows)")
    st.dataframe(df.head(10), width='stretch')
    st.stop()

# --- KPIs ---
total_catch = np.nansum(filtered_df['weight_catch'])
num_records_filtered = len(filtered_df)
avg_catch_per_record = np.nanmean(filtered_df['weight_catch'])

col1, col2, col3 = st.columns(3)
with col1:
    st.metric(label="Total Catch (kg)", value=f"{total_catch:,.2f}")
with col2:
    st.metric(label="Number of Records", value=f"{num_records_filtered:,}")
with col3:
    st.metric(label="Average Catch per Record (kg)", value=f"{avg_catch_per_record:,.2f}")
st.markdown("---")

# Consistent site color scale across all charts
active_sites = sorted(filtered_df['landing_site'].dropna().unique().tolist())
site_palette = fish(n=max(len(active_sites), 2), option=ACTIVE_PALETTE_NAME)[:len(active_sites)]
site_color_scale = alt.Scale(domain=active_sites, range=site_palette)

# --- Map ---
st.header("Landing Records")
st.caption(
    "Median GPS coordinates of recorded landings per landing site. Circle radii scale proportionally "
    "with the total number of KoboToolbox catch records logged at each site within the selected filters."
)

coords = (
    filtered_df.dropna(subset=['_gps_latitude', '_gps_longitude'])
    .groupby('landing_site', as_index=False)
    .agg(
        lat=('_gps_latitude', 'median'),
        lon=('_gps_longitude', 'median'),
        records=('_uuid', 'count'),
        total_kg=('weight_catch', 'sum')
    )
)

if not coords.empty:
    dots_layer = pdk.Layer(
        'ScatterplotLayer',
        data=coords,
        get_position='[lon, lat]',
        get_radius='records / 25',
        radius_units=String('pixels'),
        get_fill_color=hex_to_rgba(ACCENT_COLOR, 185),
        get_line_color=[255, 255, 255, 220],
        stroked=True,
        line_width_min_pixels=1,
        pickable=True,
    )

    labels_layer = pdk.Layer(
        "TextLayer",
        data=coords,
        get_position='[lon, lat]',
        get_text='landing_site',
        get_size=13,
        get_color=[20, 20, 20, 230],
        get_alignment_baseline=String('bottom'),
        get_pixel_offset=[0, -10],
    )

    st.pydeck_chart(pdk.Deck(
        map_style='light',
        layers=[dots_layer, labels_layer],
        initial_view_state=pdk.ViewState(
            latitude=coords['lat'].mean(),
            longitude=coords['lon'].mean(),
            zoom=7,
            pitch=0,
        ),
        tooltip={
            "html": """<h4>{landing_site}</h4>
            <p>Records: <b>{records}</b><br/>
            Total Catch: <b>{total_kg} kg</b></p>"""
        }
    ))
else:
    st.info("No valid GPS coordinates available for the selected filters.")

# --- Sampling Effort Over Time ---
with st.container(border=True):
    st.subheader('Sampling Effort')
    st.caption(
        "Number of individual catch records logged per landing site across each selected time interval, "
        "reflecting temporal monitoring coverage and sampling intensity."
    )
    effort_time = (
        filtered_df.groupby(['landing_site', pd.Grouper(key='datetime', freq=freq)])['_uuid']
        .count()
        .reset_index()
        .rename(columns={'datetime': 'period', '_uuid': 'records'})
    )
    fig_effort = alt.Chart(effort_time).mark_bar().encode(
        x=alt.X('period:T', title=f'Date ({time_agg})'),
        y=alt.Y('records:Q', title='Number of Records', stack='zero'),
        color=alt.Color('landing_site:N', title='Landing Site', scale=site_color_scale),
        tooltip=[
            alt.Tooltip('period:T', title='Period', format='%Y-%m-%d'),
            alt.Tooltip('landing_site:N', title='Landing Site'),
            alt.Tooltip('records:Q', title='Records', format=',')
        ]
    ).properties(height=300)
    st.altair_chart(fig_effort, width='stretch')

# --- Side-by-Side Breakdown Charts ---
col_viz1, col_viz2 = st.columns(2)

with col_viz1:
    with st.container(border=True):
        st.subheader("Landings by Type of Boat")
        st.caption(
            "Total number of recorded landing events disaggregated by fishing vessel category, "
            "ordered from highest to lowest frequency."
        )
        boat_type = (
            filtered_df.dropna(subset=['boat_type'])
            .groupby('boat_type', as_index=False)['_uuid']
            .count()
            .rename(columns={'_uuid': 'records'})
        )
        fig_boat = alt.Chart(boat_type).mark_bar(color=PRIMARY_COLOR).encode(
            x=alt.X('boat_type:N', title='Type of Fishing Vessel', sort='-y'),
            y=alt.Y('records:Q', title='Number of Records'),
            tooltip=[
                alt.Tooltip('boat_type:N', title='Vessel Type'),
                alt.Tooltip('records:Q', title='Records', format=',')
            ]
        ).properties(height=280)
        st.altair_chart(fig_boat, width='stretch')

    with st.container(border=True):
        st.subheader("Landings by Species Group")
        st.caption(
            "Stacked counts of recorded landings across landing sites, partitioned by functional catch "
            "categories (e.g., reef fish, small pelagics, tuna-like species)."
        )
        site_catch_df = (
            filtered_df.groupby(['group_catch', 'landing_site'], as_index=False)['_uuid']
            .count()
            .rename(columns={'_uuid': 'records'})
        )
        group_domain = sorted(filtered_df['group_catch'].dropna().unique().tolist())
        group_palette = fish(n=max(len(group_domain), 2), option=ACTIVE_PALETTE_NAME, begin=0.1, end=0.9)[:len(group_domain)]
        fig_group = alt.Chart(site_catch_df).mark_bar().encode(
            x=alt.X('landing_site:N', title='Landing Site', sort='-y'),
            y=alt.Y('records:Q', title='Number of Landings'),
            color=alt.Color('group_catch:N', title='Species Group', scale=alt.Scale(domain=group_domain, range=group_palette)),
            tooltip=[
                alt.Tooltip('landing_site:N', title='Landing Site'),
                alt.Tooltip('group_catch:N', title='Species Group'),
                alt.Tooltip('records:Q', title='Landings', format=',')
            ]
        ).properties(height=280)
        st.altair_chart(fig_group, width='stretch')

with col_viz2:
    with st.container(border=True):
        st.subheader("Landings by Gear Type")
        st.caption(
            "Frequency of fishing gear types reported across catch records. Because multiple gears can be "
            "deployed during a single trip, counts reflect total gear-use mentions rather than mutually exclusive trips."
        )
        s = filtered_df['gear_type'].dropna().astype(str)
        exploded_words = s.str.split().explode()
        gear_type = exploded_words.value_counts().reset_index()
        gear_type.columns = ['gear_type', 'count']

        fig_gear = alt.Chart(gear_type).mark_bar(color=SECONDARY_COLOR).encode(
            x=alt.X('gear_type:N', title='Type of Gear', sort='-y'),
            y=alt.Y('count:Q', title='Number of Records'),
            tooltip=[
                alt.Tooltip('gear_type:N', title='Gear Type'),
                alt.Tooltip('count:Q', title='Records', format=',')
            ]
        ).properties(height=280)
        st.altair_chart(fig_gear, width='stretch')

    with st.container(border=True):
        st.subheader("Total Fisher Effort by Type of Vessel")
        st.caption(
            "Estimated total fishing effort (in fisher-days) per landing site and vessel category, calculated "
            "by multiplying daily mean crew size per boat by median boats landed per site-day (or summing "
            "sampled crew where total boat counts were unrecorded)."
        )
        daily_vessel = (
            filtered_df.dropna(subset=['boat_type'])
            .groupby(['today', 'landing_site', 'boat_type'], as_index=False)
            .agg(
                mean_crew=('people', 'mean'),
                sum_crew=('people', 'sum'),
                boats=('boats_landed', 'median')
            )
        )
        daily_vessel['effort'] = np.where(
            daily_vessel['boats'].notna() & (daily_vessel['boats'] > 0),
            daily_vessel['mean_crew'] * daily_vessel['boats'],
            daily_vessel['sum_crew']
        )
        effort_df = daily_vessel.groupby(['landing_site', 'boat_type'], as_index=False)['effort'].sum()

        vessel_domain = sorted(effort_df['boat_type'].dropna().unique().tolist())
        vessel_palette = fish(n=max(len(vessel_domain), 2), option=ACTIVE_PALETTE_NAME, direction=-1)[:len(vessel_domain)]
        fig_effort_vessel = alt.Chart(effort_df).mark_bar().encode(
            x=alt.X('landing_site:N', title='Landing Site', sort='-y'),
            y=alt.Y('effort:Q', title='Estimated Fisher-Days'),
            color=alt.Color('boat_type:N', title='Vessel Type', scale=alt.Scale(domain=vessel_domain, range=vessel_palette)),
            tooltip=[
                alt.Tooltip('landing_site:N', title='Landing Site'),
                alt.Tooltip('boat_type:N', title='Vessel Type'),
                alt.Tooltip('effort:Q', title='Fisher-Days', format=',.0f')
            ]
        ).properties(height=280)
        st.altair_chart(fig_effort_vessel, width='stretch')

# --- Catch and Yield Analysis ---
st.header("Catch and Yield Analysis")

with st.container(border=True):
    st.subheader("Catch Per Unit Effort (CPUE)")
    st.caption(
        "Daily mean catch per unit effort (kg / fisher / hour), computed as total catch weight divided "
        "by crew size and active fishing duration. Solid lines show ordinary least squares (OLS) linear "
        "trends per landing site over time."
    )
    valid_cpue = filtered_df[
        (filtered_df['people'] > 0) &
        (filtered_df['fishing_duration'] > 0) &
        (filtered_df['weight_catch'].notna())
    ].copy()

    valid_cpue['CPUE'] = valid_cpue['weight_catch'] / valid_cpue['people'] / valid_cpue['fishing_duration']
    cpue_daily = (
        valid_cpue.groupby(['datetime', 'landing_site'], as_index=False)['CPUE']
        .mean()
        .dropna()
    )

    if cpue_daily.empty:
        st.info("No valid CPUE records available for the selected filters.")
    else:
        base_cpue = alt.Chart(cpue_daily).encode(
            x=alt.X('datetime:T', title='Date'),
            y=alt.Y('CPUE:Q', title='CPUE [kg / fisher / hour]'),
            color=alt.Color('landing_site:N', title='Landing Site', scale=site_color_scale)
        )

        points = base_cpue.mark_circle(size=45, opacity=0.55).encode(
            tooltip=[
                alt.Tooltip('datetime:T', title='Date', format='%Y-%m-%d'),
                alt.Tooltip('landing_site:N', title='Landing Site'),
                alt.Tooltip('CPUE:Q', title='Mean CPUE (kg/fisher/hr)', format='.2f')
            ]
        )

        trendline = base_cpue.transform_regression(
            'datetime', 'CPUE', method='linear', groupby=['landing_site']
        ).mark_line(size=3)

        st.altair_chart((points + trendline).properties(height=340), width='stretch')

# --- Additional Peskas-Style Catch & Efficiency Plots ---
col_yield1, col_yield2 = st.columns(2)

with col_yield1:
    with st.container(border=True):
        st.subheader("Landed Biomass Over Time by Species Group")
        st.caption(
            "Total recorded catch weight (kg) aggregated across each selected time interval and "
            "partitioned by functional species group, highlighting seasonal biomass shifts."
        )
        catch_ts = (
            filtered_df.dropna(subset=['weight_catch', 'group_catch'])
            .groupby(['group_catch', pd.Grouper(key='datetime', freq=freq)])['weight_catch']
            .sum()
            .reset_index()
            .rename(columns={'datetime': 'period', 'weight_catch': 'total_kg'})
        )

        if catch_ts.empty:
            st.info("No catch weight records available for the selected filters.")
        else:
            biomass_groups = sorted(catch_ts['group_catch'].dropna().unique().tolist())
            biomass_palette = fish(n=max(len(biomass_groups), 2), option=ACTIVE_PALETTE_NAME, begin=0.1, end=0.9)[:len(biomass_groups)]
            fig_biomass_ts = alt.Chart(catch_ts).mark_bar().encode(
                x=alt.X('period:T', title=f'Date ({time_agg})'),
                y=alt.Y('total_kg:Q', title='Landed Catch Weight [kg]', stack='zero'),
                color=alt.Color('group_catch:N', title='Species Group', scale=alt.Scale(domain=biomass_groups, range=biomass_palette)),
                tooltip=[
                    alt.Tooltip('period:T', title='Period', format='%Y-%m-%d'),
                    alt.Tooltip('group_catch:N', title='Species Group'),
                    alt.Tooltip('total_kg:Q', title='Catch Weight (kg)', format=',.1f')
                ]
            ).properties(height=300)
            st.altair_chart(fig_biomass_ts, width='stretch')

with col_yield2:
    with st.container(border=True):
        st.subheader("CPUE Distribution by Vessel Type")
        st.caption(
            "Distribution of catch per unit effort (kg / fisher / hour) across fishing vessel categories "
            "(box = interquartile range, vertical line = median, trimmed at the 98th percentile for clarity)."
        )
        cpue_vessel_df = valid_cpue.dropna(subset=['boat_type', 'CPUE']).copy()

        if cpue_vessel_df.empty:
            st.info("No valid vessel CPUE records available for the selected filters.")
        else:
            upper_cap = cpue_vessel_df['CPUE'].quantile(0.98)
            cpue_trimmed = cpue_vessel_df[cpue_vessel_df['CPUE'] <= upper_cap]

            vessel_order = (
                cpue_trimmed.groupby('boat_type')['CPUE']
                .median()
                .sort_values(ascending=False)
                .index.tolist()
            )

            fig_cpue_box = alt.Chart(cpue_trimmed).mark_boxplot(
                extent='min-max',
                size=28,
                box=alt.MarkConfig(
                    fill=PRIMARY_COLOR,
                    fillOpacity=0.85,
                    stroke='#0f172a',
                    strokeWidth=1.5
                ),
                median=alt.MarkConfig(
                    color='#ffffff',
                    stroke='#0f172a',
                    strokeWidth=2.5
                ),
                rule=alt.MarkConfig(
                    color='#0f172a',
                    strokeWidth=1.5
                ),
                ticks=alt.MarkConfig(
                    color='#0f172a',
                    strokeWidth=1.5,
                    size=14
                )
            ).encode(
                y=alt.Y('boat_type:N', title=None, sort=vessel_order),
                x=alt.X('CPUE:Q', title='CPUE [kg / fisher / hour]'),
                tooltip=[
                    alt.Tooltip('boat_type:N', title='Vessel Type'),
                    alt.Tooltip('median(CPUE):Q', title='Median CPUE', format='.2f'),
                    alt.Tooltip('q1(CPUE):Q', title='25th Percentile', format='.2f'),
                    alt.Tooltip('q3(CPUE):Q', title='75th Percentile', format='.2f')
                ]
            ).properties(height=300)
            st.altair_chart(fig_cpue_box, width='stretch')

st.sidebar.markdown("---")
st.sidebar.caption(f"🎨 Active palette: *{ACTIVE_PALETTE_NAME.replace('_', ' ')}*")
st.sidebar.info(
    "Data collected with KoboToolbox at landing sites in Tanzania and updated every 10 days. "
    "Raw data can be found at https://zenodo.org/records/15229813"
)

# --- Footer: fishualize Attribution & Active Species Silhouette ---
@st.cache_data(show_spinner=False, ttl=86400)
def load_silhouette_uri(species_name: str, fill_hex: str):
    return get_fishape_data_uri(option=species_name, fill=fill_hex, alpha=0.92)


silhouette_uri = load_silhouette_uri(ACTIVE_PALETTE_NAME, PRIMARY_COLOR)
species_display = ACTIVE_PALETTE_NAME.replace("_", " ")
icon_html = (
    f'<img src="{silhouette_uri}" alt="{species_display} silhouette" '
    f'style="height: 24px; width: auto; vertical-align: middle;" />'
    if silhouette_uri
    else ""
)

st.markdown("---")
st.markdown(
    f"""
    <div style="display: flex; align-items: center; justify-content: center; gap: 8px;
                padding: 6px 0 14px 0; color: #475569; font-size: 0.88rem;">
        {icon_html}
        <span>
            Colormap <em>{species_display}</em> &middot;
            <a href="https://github.com/nschiett/fishualize" target="_blank"
               style="color: {PRIMARY_COLOR}; font-weight: 600; text-decoration: none;">
                fishualize
            </a>
        </span>
    </div>
    """,
    unsafe_allow_html=True,
)
