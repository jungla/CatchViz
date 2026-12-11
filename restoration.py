import streamlit as st
import pandas as pd
import numpy as np
import altair as alt
import pydeck as pdk
from pydeck.types import String

st.set_page_config(page_title="Coral Restoration Dashboard", layout="wide")


@st.cache_data
def read_data(filename):
    df = pd.read_csv(filename, low_memory=False)
    return df


df = read_data('kobo_data/RESTORATION_kobo_data.csv')

df['datetime'] = pd.to_datetime(df['Date'], format='mixed', errors='coerce')
df['date'] = df['datetime'].dt.date
df = df[df['test'] != 'yes'].dropna(subset=['datetime'])

# Sub-site coordinates merged on 'site_name'
coords_subsites = [
    ['nursery_kirui', -4.77763, 39.19956],
    ['transplanting_kirui_shangani', -4.75601, 39.21939],
    ['transplanting_kirui_corner', -4.77067, 39.21169],
    ['transplanting_kirui_exp', -4.75253, 39.23363],
    ['nursery_kigombe', -5.26431, 39.07310],
    ['transplanting_kigombe_taa', -5.27990, 39.07984],
    ['transplanting_kigome_makome', -5.29569, 39.09755],
    ['nursery_msuka', -4.90274, 39.72391],
    ['transplanting_msuka_panga_punge', -4.8703, 39.8054]
]
coords_df = pd.DataFrame(coords_subsites, columns=['site_name', 'latitude', 'longitude'])
df = pd.merge(df, coords_df, on='site_name', how='left')

# --- Sidebar Filters ---
st.sidebar.header("Filters ⚙️")

time_agg = st.sidebar.selectbox(
    "Select Time Aggregation:",
    options=["Daily", "Weekly", "Monthly", "Yearly"],
    index=1  # Default to Weekly
)
freq_map = {"Daily": "D", "Weekly": "W-MON", "Monthly": "MS", "Yearly": "YS"}
freq = freq_map[time_agg]

if df.empty:
    st.warning("No data loaded. Please check your CSV file and column headers.")
    st.stop()

min_date = df['date'].min()
max_date = df['date'].max()

date_range = st.sidebar.date_input(
    "Select Date Range:",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
    key='restoration_date_filter'
)

start_date, end_date = date_range if len(date_range) == 2 else (min_date, max_date)

all_sites = sorted(df['project_site'].dropna().unique())
selected_site_name = st.sidebar.multiselect(
    "Select Project Site(s):",
    options=all_sites,
    default=all_sites,
    key='restoration_site_filter'
)

# --- Apply Filters ---
filtered_df = df[
    (df['date'] >= start_date) &
    (df['date'] <= end_date) &
    (df['project_site'].isin(selected_site_name))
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
    <h2 class="h2-custom">Coral Restoration Projects</h2>
""", unsafe_allow_html=True)

st.markdown(
    f"Visualizing data from **{start_date.strftime('%Y-%m-%d')}** to **{end_date.strftime('%Y-%m-%d')}** "
    f"for sites: **{', '.join(selected_site_name) if selected_site_name else 'None'}**."
)
st.markdown("---")

if filtered_df.empty:
    st.warning("No data available for the selected filters.")
    st.stop()

# --- KPI Metrics ---
site_max = filtered_df.groupby('site_name', as_index=False).max(numeric_only=True)

total_transplanted_corals = np.nansum(site_max['total_fragments_transplanted_to_date'])
total_reefstars = np.nansum(site_max['total_reef_starts_deployed_to_date'])
total_nursery_tables = np.nansum(site_max['total_tables_in_nursery_to_date'])
total_area_restored = (total_transplanted_corals / 2) / 1e4

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric(label="Coral Fragments Transplanted", value=f"{int(total_transplanted_corals):,}")
with col2:
    st.metric(label="Number of Reef Stars Installed", value=f"{int(total_reefstars):,}")
with col3:
    st.metric(label="Number of Tables in Nurseries", value=f"{int(total_nursery_tables):,}")
with col4:
    st.metric(label="Total Area Transplanted (ha)", value=f"{total_area_restored:,.2f}")
st.markdown("---")

# --- Map: Separate Layers for Nurseries vs. Transplanting Sites ---
st.header("Coral Restoration Records")
st.caption(
    "Circle positions indicate the geographic coordinates of individual coral nurseries (amber) and reef "
    "outplanting plots (crimson). Circle radii scale linearly with the cumulative number of coral fragments "
    "recorded at each sub-site over the selected period."
)

site_totals = (
    filtered_df.dropna(subset=['latitude', 'longitude'])
    .groupby(['site_name', 'site_type', 'latitude', 'longitude'], as_index=False)
    .max(numeric_only=True)
)
site_totals['total_fragments_in_nursery_to_date'] = site_totals['total_fragments_in_nursery_to_date'].fillna(0)
site_totals['total_fragments_transplanted_to_date'] = site_totals['total_fragments_transplanted_to_date'].fillna(0)

nursery_data = site_totals[site_totals['site_type'] == 'nursery'].copy()
nursery_data['category'] = 'Nursery'

transplanting_data = site_totals[site_totals['site_type'] == 'transplanting'].copy()
transplanting_data['category'] = 'Transplanting Site'

dots_layer_nursery = pdk.Layer(
    'ScatterplotLayer',
    data=nursery_data,
    get_position='[longitude, latitude]',
    get_radius="total_fragments_in_nursery_to_date / 1e3",
    radius_units=String('pixels'),
    pickable=True,
    get_fill_color='[230, 159, 0, 180]',
    get_line_color='[255, 255, 255, 220]',
    stroked=True,
    line_width_min_pixels=1,
)

dots_layer_transplanting = pdk.Layer(
    'ScatterplotLayer',
    data=transplanting_data,
    get_position='[longitude, latitude]',
    get_radius="total_fragments_transplanted_to_date / 1e3",
    radius_units=String('pixels'),
    pickable=True,
    get_fill_color='[200, 30, 60, 160]',
    get_line_color='[255, 255, 255, 220]',
    stroked=True,
    line_width_min_pixels=1,
)

st.markdown("🟡 **Nursery Sites** (sized by fragments in nursery) &nbsp;&nbsp;|&nbsp;&nbsp; 🔴 **Transplanting Sites** (sized by fragments transplanted)")

st.pydeck_chart(pdk.Deck(
    map_style='light',
    layers=[dots_layer_nursery, dots_layer_transplanting],
    initial_view_state=pdk.ViewState(
        latitude=site_totals['latitude'].mean(),
        longitude=site_totals['longitude'].mean(),
        zoom=8,
        pitch=0,
    ),
    tooltip={
        "html": """<h4>{site_name} ({category})</h4>
        <p>Fragments in Nursery: <b>{total_fragments_in_nursery_to_date}</b><br/>
        Fragments Transplanted: <b>{total_fragments_transplanted_to_date}</b></p>"""
    }
))

# --- Helper Functions for Time-Series Charts ---
all_sub_sites = sorted(filtered_df['site_name'].dropna().unique().tolist())
site_color_scale = alt.Scale(domain=all_sub_sites, scheme='tableau10')


def build_complete_grid(sites_list):
    date_idx = pd.date_range(start=start_date, end=end_date, freq=freq)
    if len(date_idx) == 0:
        date_idx = pd.DatetimeIndex([pd.to_datetime(start_date)])
    return pd.MultiIndex.from_product([sites_list, date_idx], names=['site_name', 'period']).to_frame(index=False)


def plot_activity_chart(data_df, title, y_label):
    if data_df.empty:
        st.info(f"No records for {title}.")
        return
    grouped = (
        data_df.groupby(['site_name', pd.Grouper(key='datetime', freq=freq)])['date']
        .nunique()
        .reset_index(name='days')
        .rename(columns={'datetime': 'period'})
    )
    grid = build_complete_grid(all_sub_sites)
    merged = pd.merge(grid, grouped, on=['site_name', 'period'], how='left')
    merged['days'] = merged['days'].fillna(0)

    chart = alt.Chart(merged).mark_bar().encode(
        x=alt.X('period:T', title=f'Time ({time_agg})'),
        y=alt.Y('days:Q', title=y_label),
        color=alt.Color('site_name:N', title='Site', scale=site_color_scale),
        tooltip=[
            alt.Tooltip('period:T', title='Period', format='%Y-%m-%d'),
            alt.Tooltip('site_name:N', title='Site'),
            alt.Tooltip('days:Q', title='Field Days')
        ]
    ).properties(height=280)
    st.altair_chart(chart, width='stretch')


def plot_cumulative_chart(metric_col, title, y_label, scale_factor=1.0):
    sub = filtered_df[['site_name', 'datetime', metric_col]].dropna(subset=[metric_col])
    if sub.empty:
        st.info(f"No data for {title}.")
        return
    grouped = (
        sub.groupby(['site_name', pd.Grouper(key='datetime', freq=freq)])[metric_col]
        .max()
        .reset_index()
        .rename(columns={'datetime': 'period'})
    )
    grid = build_complete_grid(all_sub_sites)
    merged = pd.merge(grid, grouped, on=['site_name', 'period'], how='left')
    merged[metric_col] = merged.groupby('site_name')[metric_col].ffill().fillna(0) * scale_factor

    chart = alt.Chart(merged).mark_line(point=True, interpolate='step-after').encode(
        x=alt.X('period:T', title=f'Time ({time_agg})'),
        y=alt.Y(f'{metric_col}:Q', title=y_label),
        color=alt.Color('site_name:N', title='Site', scale=site_color_scale),
        tooltip=[
            alt.Tooltip('period:T', title='Period', format='%Y-%m-%d'),
            alt.Tooltip('site_name:N', title='Site'),
            alt.Tooltip(f'{metric_col}:Q', title=y_label, format=',.2f' if scale_factor != 1.0 else ',.0f')
        ]
    ).properties(height=280)
    st.altair_chart(chart, width='stretch')


# --- Restoration Effort ---
st.header('Restoration Effort')

with st.container(border=True):
    st.subheader("Total days of activity (All Activities)")
    st.caption(
        "Counts of unique calendar days on which field operations were logged at each restoration site, "
        "aggregated by the selected time interval."
    )
    plot_activity_chart(filtered_df, "All Activities", "Unique Field Days")

activity_descriptions = {
    'select_activity/fragmentation': "Unique field days per site spent collecting and fragmenting donor coral colonies for nursery stocking.",
    'select_activity/transplantation': "Unique field days per site spent outplanting nursery-reared coral fragments onto degraded reef substrates.",
    'select_activity/monitoring': "Unique field days per site dedicated to ecological survival, growth, and benthic health surveys.",
    'select_activity/cleaning_and_maintaining': "Unique field days per site spent removing biofouling organisms and maintaining nursery structures."
}

col_viz1, col_viz2 = st.columns(2)
with col_viz1:
    for activity in ['select_activity/fragmentation', 'select_activity/transplantation']:
        title = activity.split('/')[1].replace("_", " ").title()
        with st.container(border=True):
            st.subheader(title)
            st.caption(activity_descriptions[activity])
            plot_activity_chart(filtered_df[filtered_df[activity] == 1], title, f"Days ({title})")

with col_viz2:
    for activity in ['select_activity/monitoring', 'select_activity/cleaning_and_maintaining']:
        title = activity.split('/')[1].replace("_", " ").title()
        with st.container(border=True):
            st.subheader(title)
            st.caption(activity_descriptions[activity])
            plot_activity_chart(filtered_df[filtered_df[activity] == 1], title, f"Days ({title})")

# --- Restoration Impact ---
st.header('Restoration Impact')

with st.container(border=True):
    st.subheader("Total area restored [ha]")
    st.caption(
        "Cumulative reef area restored over time per site, estimated from cumulative outplanted fragment counts "
        "assuming a standard planting density of 2 fragments per m² (0.5 m² per fragment, converted to hectares)."
    )
    plot_cumulative_chart(
        'total_fragments_transplanted_to_date',
        'Total area restored',
        'Transplanted Area (ha)',
        scale_factor=(0.5 / 1e4)
    )

metric_descriptions = {
    'total_fragments_transplanted_to_date': "Cumulative number of coral fragments outplanted across all substrate types to date. Step-after interpolation holds the last reported total across intervals without new survey entries.",
    'total_fragments_on_reef_stars_to_date': "Cumulative number of coral fragments secured onto mineral-accretion or coated steel Reef Star frames to date.",
    'total_fragments_on_fence_wires_to_date': "Cumulative number of coral fragments attached to horizontal mesh/fence-wire structures to date.",
    'total_fragments_on_clips_to_date': "Cumulative number of coral fragments outplanted directly onto consolidated reef substrate using Coral Clips to date."
}

col_imp1, col_imp2 = st.columns(2)
with col_imp1:
    for metric in ['total_fragments_transplanted_to_date', 'total_fragments_on_reef_stars_to_date']:
        title = metric.replace("_", " ").title()
        with st.container(border=True):
            st.subheader(title)
            st.caption(metric_descriptions[metric])
            plot_cumulative_chart(metric, title, "Fragments")

with col_imp2:
    for metric in ['total_fragments_on_fence_wires_to_date', 'total_fragments_on_clips_to_date']:
        title = metric.replace("_", " ").title()
        with st.container(border=True):
            st.subheader(title)
            st.caption(metric_descriptions[metric])
            plot_cumulative_chart(metric, title, "Fragments")

# --- Restoration Performance ---
st.header('Restoration Performance')

with st.container(border=True):
    st.subheader("Fragments transplanted per period")
    st.caption(
        "Total number of coral fragments outplanted during each time interval, summed across individual "
        "field sessions and stacked by restoration site to show periodic outplanting throughput."
    )
    perf_sub = filtered_df[['site_name', 'datetime', 'total_number_of_fragments_transplanted']].dropna(
        subset=['total_number_of_fragments_transplanted']
    )
    if perf_sub.empty:
        st.info("No transplantation session counts available.")
    else:
        perf_grouped = (
            perf_sub.groupby(['site_name', pd.Grouper(key='datetime', freq=freq)])['total_number_of_fragments_transplanted']
            .sum()
            .reset_index()
            .rename(columns={'datetime': 'period'})
        )
        grid = build_complete_grid(all_sub_sites)
        perf_merged = pd.merge(grid, perf_grouped, on=['site_name', 'period'], how='left')
        perf_merged['total_number_of_fragments_transplanted'] = perf_merged['total_number_of_fragments_transplanted'].fillna(0)

        fig_perf = alt.Chart(perf_merged).mark_bar().encode(
            x=alt.X('period:T', title=f'Time ({time_agg})'),
            y=alt.Y('total_number_of_fragments_transplanted:Q', title='Transplanted Fragments'),
            color=alt.Color('site_name:N', title='Site', scale=site_color_scale),
            tooltip=[
                alt.Tooltip('period:T', title='Period', format='%Y-%m-%d'),
                alt.Tooltip('site_name:N', title='Site'),
                alt.Tooltip('total_number_of_fragments_transplanted:Q', title='Fragments', format=',.0f')
            ]
        ).properties(height=300)
        st.altair_chart(fig_perf, width='stretch')