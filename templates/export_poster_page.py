"""
export_poster_page.py
=====================
Dedicated Streamlit page in CatchViz for generating and exporting A0 management
and scientific posters formatted with Typst (English & Kiswahili).
"""

import streamlit as st
import pandas as pd
import numpy as np
from datetime import date, datetime
from pathlib import Path

from poster_generator_lang import (
    generate_poster,
    check_typst_available,
    clean_label,
)

st.set_page_config(
    page_title="Export A0 Poster - CatchViz",
    page_icon="📜",
    layout="wide",
)

# Header
st.markdown("""
<style>
.h1-custom {
    font-family: 'Futura', serif;
    font-size: 32px !important;
    font-weight: bold;
}
.h2-custom {
    font-family: 'Futura', serif;
    font-size: 46px !important;
    color: #0284c7;
    font-weight: bold;
}
</style>
<h1 class="h1-custom">Tools</h1>
<h2 class="h2-custom">Report Generator</h2>
""", unsafe_allow_html=True)

st.markdown(
    "Generate presentation-ready, high-resolution **A0 posters (841 x 1189 mm)** from your filtered monitoring data."
)
st.markdown("---")

# Check Typst status
typst_ok, typst_info = check_typst_available()
col_status1, col_status2 = st.columns([3, 1])
with col_status1:
    if not typst_ok:
        st.warning(
            "⚠️ Typst engine not detected on system. You can still generate and download the complete Typst bundle "
            "(.typ markup + high-resolution figures) to compile on your machine (`brew install typst` or `pip install typst`)."
        )

# Choose Dataset & Poster Language
col_top1, col_top2 = st.columns([3, 1])

with col_top1:
    dataset_choice = st.radio(
        "Select Program Activity / Dataset:",
        options=[
            "Bony Fishes Landings (CATCH)",
            "Sharks and Rays Landings (SHARK)",
            "Coral Reef Restoration Projects (RESTORATION)",
        ],
        horizontal=True,
    )

with col_top2:
    lang_label = st.radio(
        "Poster Language / Lugha:",
        options=["English", "Kiswahili"],
        horizontal=True,
    )
    lang_code = "sw" if lang_label == "Kiswahili" else "en"

if "Restoration" in dataset_choice:
    report_type = "restoration"
    csv_filename = "RESTORATION_kobo_data.csv"
elif "Shark" in dataset_choice:
    report_type = "sharks_rays"
    csv_filename = "SHARK_kobo_data.csv"
else:
    report_type = "bony_fishes"
    csv_filename = "CATCH_kobo_data.csv"

is_sharks = (report_type == "sharks_rays")
is_restoration = (report_type == "restoration")
is_catch = (report_type == "bony_fishes")


@st.cache_data
def load_data(filename: str) -> pd.DataFrame:
    for candidate in [Path("kobo_data") / filename, Path(filename)]:
        if candidate.exists():
            return pd.read_csv(candidate, low_memory=False)
    return pd.DataFrame()


df_raw = load_data(csv_filename)

if df_raw.empty:
    st.error(f"Could not load data file `{csv_filename}` (checked `kobo_data/` and workspace root).")
    st.stop()

# Restoration-specific preprocessing (matching restoration.py)
if is_restoration:
    if 'Date' in df_raw.columns:
        df_raw['date'] = pd.to_datetime(df_raw['Date'], format='mixed', errors='coerce').dt.date
        df_raw['datetime'] = pd.to_datetime(df_raw['Date'], format='mixed', errors='coerce')
    if 'test' in df_raw.columns:
        df_raw = df_raw[df_raw['test'] != 'yes']

    coords_sites = pd.DataFrame(
        [
            ['moa', -4.77763, 39.19956],
            ['kigombe', -5.26431, 39.07310],
            ['msuka', -4.90274, 39.72391],
        ],
        columns=['project_site', 'latitude', 'longitude'],
    )
    if 'project_site' in df_raw.columns:
        df_raw = df_raw.drop(columns=[c for c in ['latitude', 'longitude'] if c in df_raw.columns])
        df_raw = pd.merge(df_raw, coords_sites, on='project_site', how='inner')

elif is_sharks:
    df_raw = df_raw[df_raw['survey'] == 'landing_site']

# Date handling
if is_restoration:
    date_col = 'date'
else:
    date_col = 'today'

df_raw[date_col] = pd.to_datetime(df_raw[date_col], format='mixed').dt.date

# Filters
st.subheader("⚙️ Poster Filters & Scope")
if is_restoration:
    col_f1, col_f2 = st.columns(2)
else:
    col_f1, col_f2, col_f3 = st.columns(3)

# 1. Date filter
with col_f1:
    if date_col:
        valid_dates = df_raw[date_col].dropna()
        min_date = valid_dates.min() if not valid_dates.empty else date(2022, 1, 1)
        max_date = valid_dates.max() if not valid_dates.empty else date.today()

        date_range = st.date_input(
            "Reporting Date Range:",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
        )
        if len(date_range) == 2:
            start_date, end_date = date_range
        else:
            start_date, end_date = min_date, max_date
    else:
        start_