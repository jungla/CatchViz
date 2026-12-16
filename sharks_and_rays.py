import random
import streamlit as st
import pandas as pd
import numpy as np
import altair as alt
import pydeck as pdk
from pydeck.types import String

from fishualize import fish, fish_palettes, get_fishape_data_uri
from poster_generator_lang import DF_IUCN, IUCN_PALETTE, clean_label

st.set_page_config(page_title="Sharks & Rays Landings Dashboard", layout="wide")

# --- Elasmobranch (Shark & Ray) Palette Selection ---
ELASMOBRANCH_PALETTES = [
    "Ginglymostoma_cirratum",  # Nurse shark
    "Prionace_glauca",         # Blue shark
    "Taeniura_lymma",          # Bluespotted ribbontail ray
    "Zapteryx_brevirostris",   # Lesser guitarfish
]
available_elasmobranchs = [sp for sp in ELASMOBRANCH_PALETTES if sp in fish_palettes()]

# Pick a random shark/ray colormap once per browser session (changes on every page load/reload)
if "shark_ray_palette" not in st.session_state:
    st.session_state["shark_ray_palette"] = random.choice(available_elasmobranchs)

ACTIVE_PALETTE_NAME = st.session_state["shark_ray_palette"]
ACTIVE_COLORS = fish(n=7, option=ACTIVE_PALETTE_NAME)
SHARK_COLOR = ACTIVE_COLORS[0]
RAY_COLOR = ACTIVE_COLORS[3]
ACCENT_COLOR = ACTIVE_COLORS[5]


def hex_to_rgba(hex_color: str, alpha: int = 180) -> list[int]:
    h = hex_color.lstrip("#")
    return [int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha]


@st.cache_data
def read_data(filename):
    df = pd.read_csv(filename, low_memory=False)
    return df


def normalize_scientific_name(series):
    """Replace underscores with spaces, collapse extra whitespace, and capitalize binomial names."""
    cleaned = (
        series.astype(str)
        .str.replace('_', ' ', regex=False)
        .str.strip()
        .str.replace(r'\s+', ' ', regex=True)
    )
    cleaned = cleaned.replace({'': np.nan, 'nan': np.nan, 'None': np.nan, 'NaN': np.nan})
    return cleaned.str.capitalize()


def parse_kobo_dates(df):
    """Coalesce multiple Kobo date fields and parse ISO8601 + day-first formats reliably."""
    date_candidates = [c for c in ['today', 'date', 'start', '_submission_time', 'end'] if c in df.columns]
    if not date_candidates:
        return pd.Series(pd.NaT, index=df.index)

    parsed = pd.Series(pd.NaT, index=df.index, dtype='datetime64[ns]')
    for col in date_candidates:
        missing = parsed.isna()
        if not missing.any():
            break
        raw = df.loc[missing, col].astype(str).str.strip().replace({'': np.nan, 'nan': np.nan, 'None': np.nan})
        iso_dt = pd.to_datetime(raw, format='ISO8601', errors='coerce', utc=True).dt.tz_localize(None)
        still_missing = iso_dt.isna() & raw.notna()
        if still_missing.any():
            fallback_dt = pd.to_datetime(raw[still_missing], dayfirst=True, errors='coerce')
            iso_dt.loc[still_missing] = fallback_dt
        parsed.loc[missing] = iso_dt

    return parsed


def coalesce_columns(df, candidates):
    """Combine primary and legacy Kobo column names into a single series."""
    present = [c for c in candidates if c in df.columns]
    if not present:
        return pd.Series(np.nan, index=df.index, dtype='object')
    out = df[present[0]].copy()
    for col in present[1:]:
        out = out.fillna(df[col])
    return out


def get_default_active_locations(df, col_name, dt_col='datetime', recency_days=180, min_median_ratio=0.15):
    """Select sites/markets with recent data and substantial sample sizes relative to other locations."""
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


df = read_data('kobo_data/SHARK_kobo_data.csv')

# --- Sidebar Filters ---
st.sidebar.header("Filters ⚙️")

if df.empty:
    st.warning("No data loaded. Please check your CSV file and column headers.")
    st.stop()

if 'Scientific_name' in df.columns:
    df['Scientific_name'] = normalize_scientific_name(df['Scientific_name'])
    iucn_ref = DF_IUCN.copy()
    iucn_ref['Scientific_name'] = normalize_scientific_name(iucn_ref['Scientific_name'])
    iucn_ref = iucn_ref.drop_duplicates(subset=['Scientific_name'])
    df = pd.merge(df, iucn_ref, on='Scientific_name', how='left')

raw_row_count = len(df)
df['datetime'] = parse_kobo_dates(df)
df = df.dropna(subset=['datetime']).copy()
df['date'] = df['datetime'].dt.date

# Normalize location columns across form versions
df['site_clean'] = coalesce_columns(df, ['landing_site', 'site', 'landing_site_name', 'location'])
df['market_clean'] = coalesce_columns(df, ['market', 'market_name'])

time_agg = st.sidebar.selectbox(
    "Select Time Aggregation:",
    options=["Daily", "Weekly", "Monthly", "Yearly"],
    index=2  # Default to Monthly
)
freq_map = {"Daily": "D", "Weekly": "W-MON", "Monthly": "MS", "Yearly": "YS"}
freq = freq_map[time_agg]

min_date = df['date'].min()
max_date = df['date'].max()

date_range = st.sidebar.date_input(
    "Select Date Range:",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
    key='shark_date_filter'
)

start_date, end_date = date_range if len(date_range) == 2 else (min_date, max_date)

all_markets = sorted(df['market_clean'].dropna().unique())
default_markets = get_default_active_locations(df, 'market_clean', dt_col='datetime')
selected_markets = st.sidebar.multiselect(
    "Select Market(s):",
    options=all_markets,
    default=default_markets,
    key='shark_market_filter',
    help="Defaults to markets with ongoing data collection in the past 6 months and substantial record counts."
)

all_sites = sorted(df['site_clean'].dropna().unique())
default_sites = get_default_active_locations(df, 'site_clean', dt_col='datetime')
selected_sites = st.sidebar.multiselect(
    "Select Landing Site(s):",
    options=all_sites,
    default=default_sites,
    key='shark_site_filter',
    help="Defaults to landing sites with ongoing data collection in the past 6 months and substantial record counts."
)

all_groups = ['Ray', 'Shark']
selected_groups = st.sidebar.multiselect(
    "Select Group(s):",
    options=all_groups,
    default=all_groups,
    key='shark_selected_groups'
)

# --- Apply Filters ---
taxon_col = 'Shark_or_Ray' if 'Shark_or_Ray' in df.columns else ('type' if 'type' in df.columns else None)

mask = (df['date'] >= start_date) & (df['date'] <= end_date)
if taxon_col:
    if set(selected_groups) == set(all_groups):
        mask &= df[taxon_col].isin(selected_groups) | df[taxon_col].isna()
    else:
        mask &= df[taxon_col].isin(selected_groups)

has_site_filter = len(all_sites) > 0
has_market_filter = len(all_markets) > 0

if has_site_filter or has_market_filter:
    loc_mask = pd.Series(False, index=df.index)
    if selected_sites:
        loc_mask |= df['site_clean'].isin(selected_sites)
    if selected_markets:
        loc_mask |= df['market_clean'].isin(selected_markets)
    if selected_sites or selected_markets:
        loc_mask |= (df['site_clean'].isna() & df['market_clean'].isna())
    mask &= loc_mask

filtered_df = df[mask].copy()
filtered_df['display_location'] = (
    filtered_df['site_clean']
    .fillna(filtered_df['market_clean'])
    .fillna('Unspecified Location')
)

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
    <h2 class="h2-custom">Landings of Sharks and Rays</h2>
""", unsafe_allow_html=True)

active_labels = selected_sites + selected_markets
st.markdown(
    f"Visualizing data from **{start_date.strftime('%Y-%m-%d')}** to **{end_date.strftime('%Y-%m-%d')}** "
    f"for locations: **{', '.join(active_labels) if active_labels else 'None'}**."
)
st.markdown("---")

if filtered_df.empty:
    st.warning("No data available for the selected filters. Showing a preview of all loaded data.")
    st.header("Original Data Preview (Top 10 rows)")
    st.dataframe(df.head(10), width='stretch')
    st.stop()

# --- KPI Metrics ---
total_records = len(filtered_df)
total_species = filtered_df['Scientific_name'].dropna().nunique() if 'Scientific_name' in filtered_df.columns else 0
total_weight = np.nansum(pd.to_numeric(filtered_df['weight'], errors='coerce')) if 'weight' in filtered_df.columns else 0.0
threat_count = int(filtered_df['Red_List_Status'].isin(['CR', 'EN', 'VU']).sum()) if 'Red_List_Status' in filtered_df.columns else 0
threat_pct = (threat_count / max(1, total_records)) * 100

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric(label="Number of Records", value=f"{total_records:,}")
with col2:
    st.metric(label="Number of Species Landed", value=f"{total_species:,}")
with col3:
    st.metric(label="Total Catch (kg)", value=f"{total_weight:,.2f}")
with col4:
    st.metric(label="Threatened (CR/EN/VU)", value=f"{threat_pct:.1f}%", delta=f"{threat_count:,} records", delta_color="off")
st.markdown("---")

# --- Map ---
st.header("Landing Records")
st.caption(
    "Median GPS coordinates of elasmobranch landing sites and markets after filtering out invalid "
    "coordinates. Circle radii scale proportionally with the total number of individual shark and ray "
    "records logged at each location."
)

if {'_gps_latitude', '_gps_longitude'}.issubset(filtered_df.columns):
    gps_df = filtered_df.copy()
    gps_df['_gps_latitude'] = pd.to_numeric(gps_df['_gps_latitude'], errors='coerce')
    gps_df['_gps_longitude'] = pd.to_numeric(gps_df['_gps_longitude'], errors='coerce')
    valid_gps = gps_df[
        gps_df['_gps_latitude'].between(-15.0, 2.0) &
        gps_df['_gps_longitude'].between(28.0, 45.0) &
        ~((gps_df['_gps_latitude'].abs() < 0.01) & (gps_df['_gps_longitude'].abs() < 0.01))
    ]

    med_coords = valid_gps.groupby('display_location')[['_gps_latitude', '_gps_longitude']].median().dropna()
    total_counts = filtered_df.groupby('display_location').size().rename('count')
    coords = med_coords.join(total_counts).rename(
        columns={'_gps_latitude': 'lat', '_gps_longitude': 'lon'}
    ).reset_index()

    if not coords.empty:
        dots_layer = pdk.Layer(
            'ScatterplotLayer',
            data=coords,
            get_position='[lon, lat]',
            get_radius='count / 50',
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
            get_text='display_location',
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
                "html": "<h4>{display_location}</h4><p>Records: <b>{count}</b></p>"
            }
        ))
    else:
        st.info("No valid GPS coordinates available for the selected filters.")

# --- Sampling Effort Over Time ---
active_locs = sorted(filtered_df['display_location'].dropna().unique().tolist())
loc_palette = fish(n=max(len(active_locs), 2), option=ACTIVE_PALETTE_NAME)[:len(active_locs)]
loc_color_scale = alt.Scale(domain=active_locs, range=loc_palette)

with st.container(border=True):
    st.subheader('Sampling Effort')
    st.caption(
        "Temporal distribution of recorded shark and ray landings across sampling locations, "
        "aggregated by the selected time step."
    )
    effort_time = (
        filtered_df.groupby(['display_location', pd.Grouper(key='datetime', freq=freq)])
        .size()
        .reset_index(name='records')
        .rename(columns={'datetime': 'period'})
    )
    fig_effort = alt.Chart(effort_time).mark_bar().encode(
        x=alt.X('period:T', title=f'Date ({time_agg})'),
        y=alt.Y('records:Q', title='Number of Records', stack='zero'),
        color=alt.Color('display_location:N', title='Location', scale=loc_color_scale),
        tooltip=[
            alt.Tooltip('period:T', title='Period', format='%Y-%m-%d'),
            alt.Tooltip('display_location:N', title='Location'),
            alt.Tooltip('records:Q', title='Records', format=',')
        ]
    ).properties(height=280)
    st.altair_chart(fig_effort, width='stretch')

# --- Life History Traits & IUCN Categories ---
st.header('Life History Traits and IUCN Categories')

iucn_order = ['CR', 'EN', 'VU', 'NT', 'LC', 'DD', 'NE']
iucn_color_scale = alt.Scale(
    domain=iucn_order,
    range=[IUCN_PALETTE[s] for s in iucn_order]
)

# Precompute Size & Maturity Ratio (aligned with poster_generator_lang.py)
mat_df = filtered_df.copy()
mat_df['size_cm'] = np.nan
is_shark = mat_df['Shark_or_Ray'] == 'Shark' if 'Shark_or_Ray' in mat_df.columns else pd.Series(False, index=mat_df.index)
is_ray = mat_df['Shark_or_Ray'] == 'Ray' if 'Shark_or_Ray' in mat_df.columns else pd.Series(False, index=mat_df.index)

if 'total_length' in mat_df.columns:
    mat_df.loc[is_shark, 'size_cm'] = pd.to_numeric(mat_df.loc[is_shark, 'total_length'], errors='coerce')
if 'disc_width' in mat_df.columns:
    mat_df.loc[is_ray, 'size_cm'] = pd.to_numeric(mat_df.loc[is_ray, 'disc_width'], errors='coerce')

lm_f = pd.to_numeric(mat_df.get('Female_size_at_maturity_cm_DW_TL', np.nan), errors='coerce')
lm_m = pd.to_numeric(mat_df.get('Male_size_at_maturity_cm_DW_TL', np.nan), errors='coerce')
lm_mean = pd.concat([lm_f, lm_m], axis=1).mean(axis=1)

sex_series = mat_df['sex'] if 'sex' in mat_df.columns else pd.Series(np.nan, index=mat_df.index)
mat_df['lm_cm'] = np.where(
    sex_series == 'Female',
    lm_f.fillna(lm_mean),
    np.where(sex_series == 'Male', lm_m.fillna(lm_mean), lm_mean)
)
mat_df['maturity'] = mat_df['size_cm'] / mat_df['lm_cm']
valid_mat_df = mat_df[(mat_df['maturity'] > 0) & (mat_df['maturity'] <= 3.0)].copy()

# --- Row 1: Species Composition & IUCN Red List Status ---
row1_col1, row1_col2 = st.columns(2)

with row1_col1:
    with st.container(border=True):
        st.subheader("Top Landed Species by IUCN Status")
        st.caption(
            "Twelve most frequently recorded elasmobranch species ranked by total landing count and "
            "color-coded by IUCN Red List conservation status (CR = Critically Endangered, EN = Endangered, "
            "VU = Vulnerable, NT = Near Threatened, LC = Least Concern, DD/NE = Data Deficient/Not Evaluated)."
        )
        sp_df = filtered_df.dropna(subset=['Scientific_name']).copy()
        sp_df['Scientific_name'] = normalize_scientific_name(sp_df['Scientific_name'])
        sp_df['Red_List_Status'] = sp_df['Red_List_Status'].fillna('NE')

        sp_counts = (
            sp_df.groupby(['Scientific_name', 'Red_List_Status'], dropna=False)
            .size()
            .reset_index(name='records')
        )
        top_sp = sp_counts.sort_values('records', ascending=False).head(12)

        fig_species = alt.Chart(top_sp).mark_bar().encode(
            y=alt.Y(
                'Scientific_name:N',
                title=None,
                sort='-x',
                axis=alt.Axis(labelLimit=250, labelOverlap=False)
            ),
            x=alt.X('records:Q', title='Number of Records'),
            color=alt.Color('Red_List_Status:N', scale=iucn_color_scale, title='IUCN Status'),
            tooltip=[
                alt.Tooltip('Scientific_name:N', title='Species'),
                alt.Tooltip('Red_List_Status:N', title='IUCN Status'),
                alt.Tooltip('records:Q', title='Landings', format=',')
            ]
        ).properties(height=300)
        st.altair_chart(fig_species, width='stretch')

with row1_col2:
    with st.container(border=True):
        st.subheader("IUCN Red List Status of Landings")
        st.caption(
            "Total number of individual elasmobranchs landed across each IUCN Red List threat category, "
            "highlighting the proportion of catch composed of threatened species (CR, EN, and VU)."
        )
        counts_ser = filtered_df['Red_List_Status'].fillna('NE').value_counts()
        iucn_status_df = pd.DataFrame({
            'Red_List_Status': [s for s in iucn_order if counts_ser.get(s, 0) > 0],
            'records': [int(counts_ser.get(s, 0)) for s in iucn_order if counts_ser.get(s, 0) > 0]
        })

        fig_IUCN = alt.Chart(iucn_status_df).mark_bar().encode(
            x=alt.X('Red_List_Status:N', title='IUCN Red List Category', sort=iucn_order),
            y=alt.Y('records:Q', title='Number of Landings'),
            color=alt.Color('Red_List_Status:N', scale=iucn_color_scale, legend=alt.Legend(title="IUCN Status")),
            tooltip=[
                alt.Tooltip('Red_List_Status:N', title='IUCN Status'),
                alt.Tooltip('records:Q', title='Landings', format=',')
            ]
        ).properties(height=300)
        st.altair_chart(fig_IUCN, width='stretch')

# --- Row 2: Size-Frequency vs. Maturity (Lm) & Sex Ratio Across Species ---
row2_col1, row2_col2 = st.columns(2)

with row2_col1:
    with st.container(border=True):
        st.subheader("Size-Frequency Distribution vs. Size at Maturity (Lm)")
        st.caption(
            "Relative body size (Total Length / Lm for sharks, left axis; Disc Width / Lm for rays, right axis). "
            "Values below the vertical dashed threshold of 1.0 represent immature individuals."
        )

        if valid_mat_df.empty:
            st.info("No valid morphometric size-at-maturity measurements available.")
        else:
            bins = np.linspace(0, 2.5, 21)
            bin_edges_left = bins[:-1]
            bin_edges_right = bins[1:]
            bin_centers = 0.5 * (bin_edges_left + bin_edges_right)
            bin_labels = [f"{l:.2f}–{r:.2f}" for l, r in zip(bin_edges_left, bin_edges_right)]

            shark_vals = valid_mat_df.loc[valid_mat_df['Shark_or_Ray'] == 'Shark', 'maturity'].values
            ray_vals = valid_mat_df.loc[valid_mat_df['Shark_or_Ray'] == 'Ray', 'maturity'].values

            s_counts, _ = np.histogram(shark_vals, bins=bins)
            r_counts, _ = np.histogram(ray_vals, bins=bins)

            hist_df = pd.DataFrame({
                'bin_center': bin_centers,
                'bin_left': bin_edges_left,
                'bin_right': bin_edges_right,
                'bin_range': bin_labels,
                'Sharks': s_counts,
                'Rays': r_counts,
            })

            shark_imm = (shark_vals < 1.0).mean() * 100 if len(shark_vals) > 0 else 0.0
            ray_imm = (ray_vals < 1.0).mean() * 100 if len(ray_vals) > 0 else 0.0
            st.markdown(
                f"**Immature (< 1.0 Lm):** Sharks **{shark_imm:.1f}%** (n={len(shark_vals):,}) &nbsp;|&nbsp; "
                f"Rays **{ray_imm:.1f}%** (n={len(ray_vals):,})"
            )

            base_x = alt.X('bin_center:Q', title='Maturity Ratio (Body Size / Lm)', scale=alt.Scale(domain=[0, 2.5]))

            shark_bars = alt.Chart(hist_df).mark_bar(color=SHARK_COLOR, opacity=0.88, width=7).encode(
                x=base_x,
                xOffset=alt.value(-3.5),
                y=alt.Y('Sharks:Q', title='Sharks (Individuals)', axis=alt.Axis(titleColor=SHARK_COLOR, labelColor=SHARK_COLOR)),
                tooltip=[
                    alt.Tooltip('bin_range:N', title='Size / Lm Bin'),
                    alt.Tooltip('Sharks:Q', title='Sharks Count', format=',')
                ]
            )

            ray_bars = alt.Chart(hist_df).mark_bar(color=RAY_COLOR, opacity=0.88, width=7).encode(
                x=base_x,
                xOffset=alt.value(3.5),
                y=alt.Y('Rays:Q', title='Rays (Individuals)', axis=alt.Axis(titleColor=RAY_COLOR, labelColor=RAY_COLOR)),
                tooltip=[
                    alt.Tooltip('bin_range:N', title='Size / Lm Bin'),
                    alt.Tooltip('Rays:Q', title='Rays Count', format=',')
                ]
            )

            lm_rule = alt.Chart(pd.DataFrame({'x': [1.0]})).mark_rule(
                color='#0f172a', strokeDash=[6, 4], strokeWidth=2
            ).encode(x='x:Q')

            dual_size_chart = alt.layer(shark_bars, ray_bars, lm_rule).resolve_scale(
                y='independent'
            ).properties(height=280)
            st.altair_chart(dual_size_chart, width='stretch')

with row2_col2:
    with st.container(border=True):
        st.subheader('Sex Ratio Across Species')
        st.caption(
            "Frequency distribution of species-level female-to-male landing ratios (Females / Males) for "
            "species with paired sex records. The vertical dashed line at 1.0 denotes 1:1 sex parity; "
            "values above 1.0 indicate female-biased catches."
        )

        df_sex = filtered_df.dropna(subset=['Scientific_name', 'sex']).copy()
        sex_norm = df_sex['sex'].astype(str).str.strip().str.lower()
        females = df_sex[sex_norm.isin(['female', 'f', 'jike'])].groupby('Scientific_name').size()
        males = df_sex[sex_norm.isin(['male', 'm', 'dume'])].groupby('Scientific_name').size()

        sex_ratio = (females / males).replace([np.inf, -np.inf], np.nan).dropna()
        sex_ratio = sex_ratio[(sex_ratio >= 0) & (sex_ratio <= 3.0)].reset_index(name='ratio')

        if sex_ratio.empty:
            st.info("Insufficient male/female paired records to compute species sex ratios.")
        else:
            fig_sex_ratio = alt.Chart(sex_ratio).mark_bar(
                color=ACCENT_COLOR, stroke='white', strokeWidth=1
            ).encode(
                x=alt.X('ratio:Q', title='Sex Ratio (Female / Male)', bin=alt.Bin(extent=[0, 3], step=0.2)),
                y=alt.Y('count():Q', title='Number of Species'),
                tooltip=[
                    alt.Tooltip('count():Q', title='Number of Species', format=',')
                ]
            )
            parity_line = alt.Chart(pd.DataFrame({'x': [1.0]})).mark_rule(
                color='black', strokeDash=[5, 4], size=2
            ).encode(x='x:Q')
            st.altair_chart((fig_sex_ratio + parity_line).properties(height=305), width='stretch')

# --- Row 3: Fishing Gear Utilization & Targeted vs. Bycatch ---
row3_col1, row3_col2 = st.columns(2)

with row3_col1:
    with st.container(border=True):
        st.subheader('Fishing Gear Utilization (Sharks vs. Rays)')
        st.caption(
            "Number of landing records associated with each gear type, separated by sharks and rays. "
            "Trips utilizing multiple gears contribute to each reported gear category."
        )

        gears = [
            'gear_type/basket_traps', 'gear_type/hook_line', 'gear_type/spear_gun',
            'gear_type/beach_seines', 'gear_type/ring_nets', 'gear_type/gill_nets_3',
            'gear_type/gill_nets_6', 'gear_type/longline', 'gear_type/reef_seine_set_net',
            'gear_type/drift_net'
        ]

        gear_rows = []
        for g in gears:
            if g in filtered_df.columns:
                flag = pd.to_numeric(filtered_df[g], errors='coerce') == 1
                total_cnt = int(flag.sum())
                if total_cnt > 0:
                    g_label = clean_label(g.replace('gear_type/', ''))
                    for grp in ['Shark', 'Ray']:
                        cnt = int((flag & (filtered_df['Shark_or_Ray'] == grp)).sum())
                        gear_rows.append({'gear': g_label, 'group': grp, 'count': cnt, 'total': total_cnt})

        if gear_rows:
            gear_df = pd.DataFrame(gear_rows)
            gear_order = (
                gear_df[['gear', 'total']].drop_duplicates().sort_values('total', ascending=False)['gear'].tolist()
            )
            taxon_scale = alt.Scale(domain=['Shark', 'Ray'], range=[SHARK_COLOR, RAY_COLOR])

            fig_gear = alt.Chart(gear_df).mark_bar().encode(
                y=alt.Y('gear:N', title=None, sort=gear_order),
                yOffset=alt.YOffset('group:N'),
                x=alt.X('count:Q', title='Number of Landings Involving Gear'),
                color=alt.Color('group:N', scale=taxon_scale, title='Group'),
                tooltip=[
                    alt.Tooltip('gear:N', title='Gear Type'),
                    alt.Tooltip('group:N', title='Group'),
                    alt.Tooltip('count:Q', title='Landings', format=',')
                ]
            ).properties(height=280)
            st.altair_chart(fig_gear, width='stretch')
        else:
            st.info("No specific gear flags recorded for the selected filters.")

with row3_col2:
    with st.container(border=True):
        st.subheader('Targeted vs. Bycatch')
        st.caption(
            "Proportion of recorded elasmobranch landings reported as intentionally targeted versus "
            "incidental bycatch during fishing operations."
        )

        if 'targeted' in filtered_df.columns and not filtered_df['targeted'].dropna().empty:
            raw_series = filtered_df['targeted'].dropna().astype(str).str.strip().str.lower()
            label_map = {
                'yes': 'Targeted',
                '1': 'Targeted',
                'true': 'Targeted',
                'targeted': 'Targeted',
                'no': 'Bycatch',
                '0': 'Bycatch',
                'false': 'Bycatch',
                'bycatch': 'Bycatch',
            }
            mapped = raw_series.map(label_map).fillna(raw_series.apply(clean_label))

            targeted_counts = mapped.value_counts().reset_index()
            targeted_counts.columns = ['label', 'count']
            total_t = int(targeted_counts['count'].sum())
            targeted_counts['pct'] = (targeted_counts['count'] / total_t * 100).round(1)

            palette_map = {'Targeted': ACCENT_COLOR, 'Bycatch': SHARK_COLOR}
            fallback_colors = [RAY_COLOR, ACTIVE_COLORS[2], ACTIVE_COLORS[4]]
            domain = targeted_counts['label'].tolist()
            range_colors = [
                palette_map.get(lbl, fallback_colors[i % len(fallback_colors)])
                for i, lbl in enumerate(domain)
            ]

            donut = alt.Chart(targeted_counts).mark_arc(
                innerRadius=60, outerRadius=105, stroke='white', strokeWidth=2
            ).encode(
                theta=alt.Theta('count:Q', stack=True),
                color=alt.Color(
                    'label:N',
                    scale=alt.Scale(domain=domain, range=range_colors),
                    title='Catch Intent'
                ),
                tooltip=[
                    alt.Tooltip('label:N', title='Intent'),
                    alt.Tooltip('count:Q', title='Records', format=','),
                    alt.Tooltip('pct:Q', title='Share (%)', format='.1f')
                ]
            )

            center_text = alt.Chart(pd.DataFrame({'text': [f"Total: {total_t:,}"]})).mark_text(
                size=14, fontWeight='bold', color='#1e293b'
            ).encode(text='text:N')

            st.altair_chart(alt.layer(donut, center_text).properties(height=280), width='stretch')
        else:
            st.info("No targeted/bycatch records available.")

st.sidebar.markdown("---")
st.sidebar.caption(f"🎨 Active palette: *{ACTIVE_PALETTE_NAME.replace('_', ' ')}*")
st.sidebar.info(
    f"Loaded {len(df):,} of {raw_row_count:,} records with valid dates. "
    "Data collected with KoboToolbox at landing sites in Tanzania and updated every 10 days. "
    "Raw data can be found at https://zenodo.org/records/15229813"
)

# --- Footer: fishualize Attribution & Active Species Silhouette ---
@st.cache_data(show_spinner=False, ttl=86400)
def load_silhouette_uri(species_name: str, fill_hex: str):
    return get_fishape_data_uri(option=species_name, fill=fill_hex, alpha=0.92)


silhouette_uri = load_silhouette_uri(ACTIVE_PALETTE_NAME, ACCENT_COLOR)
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
               style="color: {SHARK_COLOR}; font-weight: 600; text-decoration: none;">
                fishualize
            </a>
        </span>
    </div>
    """,
    unsafe_allow_html=True,
)
