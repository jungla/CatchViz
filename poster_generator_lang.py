"""
poster_generator.py
===================
Self-contained generator for A0 scientific/management report posters formatted with Typst.
Designed for the WCS Tanzania CatchViz Streamlit platform.

Supports:
- English ('en') and Kiswahili ('sw') bilingual localization across figures & Typst templates
- Bony Fishes landings reports (CATCH dataset)
- Sharks and Rays landings reports (SHARK dataset)
- Coral Reef Restoration reports (RESTORATION dataset)
"""

import json
import math
import os
import shutil
import ssl
import subprocess
import urllib.request
import zipfile
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Optional, Dict, Any, Tuple, List

import pandas as pd
import numpy as np
from PIL import Image

import matplotlib
matplotlib.use('Agg')
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.collections import PatchCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon

try:
    import streamlit as st
    HAS_STREAMLIT = True
except ImportError:
    HAS_STREAMLIT = False


# ==============================================================================
# Global Poster Figure Style Configuration (Font, Colors & Transparency)
# ==============================================================================
POSTER_STYLE = {
    "font_family": "sans-serif",
    "font_list": ["Futura", "DejaVu Sans", "Arial", "Helvetica", "Liberation Sans"],
    "text_color": "#1e293b",       # Matches Typst wcs_slate
    "muted_color": "#475569",      # Matches Typst wcs_muted
    "line_color": "#cbd5e1",       # Matches Typst wcs_line
    "transparent_bg": True,        # Exports all PNG figures with transparent backgrounds
}


# ==============================================================================
# Bilingual Localization Dictionary (English & Kiswahili)
# ==============================================================================
SUPPORTED_LANGUAGES = ("en", "sw")

POSTER_I18N: Dict[str, Dict[str, str]] = {
    "en": {
        # Common & Map Labels
        "LANG_CODE": "en",
        "LANG_NAME": "English",
        "TOTAL": "Total",
        "OTHER": "Other",
        "DATE": "Date",
        "MONTH": "Month",
        "COUNT": "Count",
        "RECORDS_SHORT": "recs",
        "NO_VALID_GPS": "No valid GPS coordinates available",
        "NO_VALID_COORDS": "No valid coordinates available",
        "GPS_NOT_FOUND": "GPS data not found",
        "NO_SITE_COORDS": "No site coordinates available",
        "NO_RECORDS_FILTERS": "No records for current filters",
        "ALL_SITES_MARKETS": "All Sites & Markets",
        "ALL_RESTORATION_SITES": "All Restoration Sites",
        "ALL_SITES": "All Sites",
        "ALL_AVAILABLE_DATES": "All available dates",
        "LATEST_RECORDS": "Latest records",

        # Bony Fishes Figures & Metadata
        "SAMPLING_MONTH": "Sampling Month",
        "NUM_LANDINGS": "Number of Landings",
        "LANDING_SITE": "Landing Site",
        "NO_VALID_DATES_EFFORT": "No valid dates for effort timeline",
        "NUM_LANDINGS_RECORDED": "Number of Landings Recorded",
        "NUM_RECORDS": "Number of Records",
        "VESSEL_TYPE": "Vessel Type",
        "EFFORT_INDEX_YLABEL": "Total Effort Index (crew × boats)",
        "EFFORT_UNAVAILABLE": "Effort parameters unavailable",
        "CPUE_YLABEL": "CPUE (kg / fisher / hour)",
        "CPUE_LEGEND_TITLE": "Landing Site (solid = monthly mean, dashed = linear trend)",
        "CPUE_INSUFFICIENT": "Insufficient data to compute CPUE",
        "CPUE_MISSING": "CPUE columns missing",

        # Sharks & Rays Figures & Metadata
        "TOTAL_LENGTH_CM": "Total Length (cm)",
        "DISC_WIDTH_CM": "Disc Width (cm)",
        "LENGTH_CM": "Length (cm)",
        "NO_MORPHOMETRIC_DATA": "No morphometric size measurements available",
        "FEMALE": "Female",
        "MALE": "Male",
        "UNSEXED": "Unsexed",
        "SIZE_DIST_SUPTITLE": "Size-Frequency Distributions vs. Size at Maturity (Lm)",
        "IUCN_CR": "Critically Endangered (CR)",
        "IUCN_EN": "Endangered (EN)",
        "IUCN_VU": "Vulnerable (VU)",
        "IUCN_NT": "Near Threatened (NT)",
        "IUCN_LC": "Least Concern (LC)",
        "IUCN_CATEGORY_XLABEL": "IUCN Red List Category",
        "MATURITY_THRESHOLD": "Maturity Threshold (1.0)",
        "IMMATURE_LABEL": "Immature",
        "MATURE_ADULT_LABEL": "Mature Adult",
        "MATURITY_RATIO_XLABEL": "Maturity Ratio (Body Size / Size at Maturity)",
        "NUM_INDIVIDUALS": "Number of Individuals",
        "NO_MATURITY_DATA": "No maturity measurements available",
        "NUM_LANDINGS_GEAR": "Number of Landings Involving Gear",
        "NO_GEAR_FLAGS": "No specific gear flags recorded",
        "PARITY_LABEL": "1:1 Parity",
        "SEX_RATIO_XLABEL": "Sex Ratio (Female / Male)",
        "NUM_SPECIES": "Number of Species",
        "LOCATION": "Location",

        # Restoration Figures & Metadata
        "NURSERY_SHORT": "Nursery",
        "TRANSPLANTED_SHORT": "Transplanted",
        "RESTO_SITE_LEGEND": "Restoration Project Site (Scaled by Total Fragments)",
        "CUMULATIVE_AREA_YLABEL": "Cumulative Area (ha)",
        "RESTORATION_SITE": "Restoration Site",
        "NO_TIMESERIES_TRANSPLANT": "No time-series transplantation data",
        "ACT_FRAGMENTATION": "Fragmentation",
        "ACT_TRANSPLANTATION": "Transplantation",
        "ACT_MONITORING": "Monitoring",
        "ACT_NURSERY_CLEANING": "Nursery Cleaning",
        "FIELD_DAYS": "Field Days",
        "ZERO_DAYS": "0 days",
        "NO_RECORDS": "No records",
        "FIELD_OPS_SUPTITLE": "Field Operational Days by Restoration Activity & Site",
        "SUB_REEF_STARS": "Reef Stars",
        "SUB_FENCE_WIRES": "Fence Wires",
        "SUB_CORAL_CLIPS": "Coral Clips",
        "OUTPLANTED_FRAGMENTS": "Outplanted Fragments",
        "SUBSTRATE_TYPE": "Substrate Type",
        "NO_SUBSTRATE_COUNTS": "No substrate counts recorded",
        "MONITORING_PERIOD": "Monitoring Period",
        "FRAGMENTS_OUTPLANTED": "Fragments Outplanted",
        "NO_SESSION_OUTPLANTING": "No session outplanting records",
        "ACTIVE_FRAGMENTS_NURSERY": "Active Fragments in Nursery",
        "NURSERY_NOT_REPORTED": "Nursery fragments not reported",
        "NO_NURSERY_RECORDS": "No nursery records",
        "RESTORATION_LABEL": "Restoration",
        "NURSERY_LABEL": "Nursery",
        "TRANSPLANTING_LABEL": "Transplanting",

        # Typst Template Text Variables (Injected into .typ templates via {{KEY}})
        "POSTER_ORG_SUBTITLE": "WCS Tanzania Marine Program • CatchViz Monitoring Brief",
        "LABEL_PERIOD": "Monitoring Period",
        "LABEL_LOCATION": "Location",
        "LABEL_GENERATED": "Generated",
        "LABEL_TOTAL_CATCH": "Total Recorded Catch",
        "LABEL_TOTAL_LANDINGS": "Total Landings",
        "LABEL_AVG_CATCH": "Mean Catch per Trip",
        "LABEL_SPECIES_COUNT": "Species Recorded",
        "LABEL_TOTAL_WEIGHT": "Total Biomass Recorded",
        "LABEL_THREATENED_SHARE": "Threatened Species (CR/EN/VU)",
        "LABEL_TOTAL_TRANSPLANTED": "Fragments Outplanted",
        "LABEL_RESTORED_AREA": "Estimated Area Restored",
        "LABEL_TOTAL_REEFSTARS": "Reef Stars Deployed",
        "LABEL_NURSERY_TABLES": "Active Nursery Tables",
        "FOOTER_NOTE": "Data collected collaboratively with local Beach Management Units (BMUs) and community monitors.",
    },
    "sw": {
        # Common & Map Labels
        "LANG_CODE": "sw",
        "LANG_NAME": "Kiswahili",
        "TOTAL": "Jumla",
        "OTHER": "Nyingine",
        "DATE": "Tarehe",
        "MONTH": "Mwezi",
        "COUNT": "Idadi",
        "RECORDS_SHORT": "rekodi",
        "NO_VALID_GPS": "Hakuna majira ya GPS yaliyo sahihi",
        "NO_VALID_COORDS": "Hakuna majira ya kijiografia yaliyo sahihi",
        "GPS_NOT_FOUND": "Data za GPS hazikupatikana",
        "NO_SITE_COORDS": "Hakuna majira ya maeneo ya mradi",
        "NO_RECORDS_FILTERS": "Hakuna rekodi kwa vichujio vilivyochaguliwa",
        "ALL_SITES_MARKETS": "Mialo na Masoko Yote",
        "ALL_RESTORATION_SITES": "Maeneo Yote ya Urejesho",
        "ALL_SITES": "Maeneo Yote",
        "ALL_AVAILABLE_DATES": "Tarehe zote zilizopo",
        "LATEST_RECORDS": "Rekodi za hivi karibuni",

        # Bony Fishes Figures & Metadata
        "SAMPLING_MONTH": "Mwezi wa Ukusanyaji Data",
        "NUM_LANDINGS": "Idadi ya Mizigo Iliyoshushwa",
        "LANDING_SITE": "Mwalo",
        "NO_VALID_DATES_EFFORT": "Hakuna tarehe sahihi za juhudi za uvuvi",
        "NUM_LANDINGS_RECORDED": "Idadi ya Mizigo Iliyorekodiwa",
        "NUM_RECORDS": "Idadi ya Rekodi",
        "VESSEL_TYPE": "Aina ya Chombo",
        "EFFORT_INDEX_YLABEL": "Kielelezo cha Juhudi (wavuvi × vyombo)",
        "EFFORT_UNAVAILABLE": "Vigezo vya juhudi havipatikani",
        "CPUE_YLABEL": "CPUE (kg / mvuvi / saa)",
        "CPUE_LEGEND_TITLE": "Mwalo (mstari mnyoofu = wastani wa mwezi, wenye vitone = mwelekeo)",
        "CPUE_INSUFFICIENT": "Data hazitoshi kukokotoa CPUE",
        "CPUE_MISSING": "Safu za CPUE hazipo",

        # Sharks & Rays Figures & Metadata
        "TOTAL_LENGTH_CM": "Urefu Jumla (cm)",
        "DISC_WIDTH_CM": "Upana wa Mwili (cm)",
        "LENGTH_CM": "Urefu (cm)",
        "NO_MORPHOMETRIC_DATA": "Hakuna vipimo vya urefu vilivyopatikana",
        "FEMALE": "Jike",
        "MALE": "Dume",
        "UNSEXED": "Bila Jinsia",
        "SIZE_DIST_SUPTITLE": "Mgawanyo wa Ukubwa dhidi ya Ukubwa wa Upevukaji (Lm)",
        "IUCN_CR": "Hatarini Sana Kutoweka (CR)",
        "IUCN_EN": "Hatarini Kutoweka (EN)",
        "IUCN_VU": "Katika Hatari (VU)",
        "IUCN_NT": "Karibu na Hatari (NT)",
        "IUCN_LC": "Wasiwasi Mdogo (LC)",
        "IUCN_CATEGORY_XLABEL": "Kundi la Orodha Nyekundu ya IUCN",
        "MATURITY_THRESHOLD": "Kiwango cha Upevukaji (1.0)",
        "IMMATURE_LABEL": "Wachanga",
        "MATURE_ADULT_LABEL": "Waliopevuka",
        "MATURITY_RATIO_XLABEL": "Uwiano wa Upevukaji (Ukubwa / Ukubwa wa Upevukaji)",
        "NUM_INDIVIDUALS": "Idadi ya Samaki",
        "NO_MATURITY_DATA": "Hakuna vipimo vya upevukaji vilivyopatikana",
        "NUM_LANDINGS_GEAR": "Idadi ya Mizigo kwa Aina ya Zana",
        "NO_GEAR_FLAGS": "Hakuna rekodi za zana maalum",
        "PARITY_LABEL": "Uwiano Sawa (1:1)",
        "SEX_RATIO_XLABEL": "Uwiano wa Jinsia (Jike / Dume)",
        "NUM_SPECIES": "Idadi ya Spishi",
        "LOCATION": "Eneo",

        # Restoration Figures & Metadata
        "NURSERY_SHORT": "Kitalu",
        "TRANSPLANTED_SHORT": "Zilizopandikizwa",
        "RESTO_SITE_LEGEND": "Eneo la Mradi wa Urejesho (Ukubwa = Jumla ya Vipande)",
        "CUMULATIVE_AREA_YLABEL": "Eneo Jumla Lililorejeshwa (ha)",
        "RESTORATION_SITE": "Eneo la Urejesho",
        "NO_TIMESERIES_TRANSPLANT": "Hakuna data za mfululizo wa muda za upandikizaji",
        "ACT_FRAGMENTATION": "Ukataji Vipande",
        "ACT_TRANSPLANTATION": "Upandikizaji",
        "ACT_MONITORING": "Ufuatiliaji",
        "ACT_NURSERY_CLEANING": "Usafi wa Kitalu",
        "FIELD_DAYS": "Siku za Kazi",
        "ZERO_DAYS": "Siku 0",
        "NO_RECORDS": "Hakuna rekodi",
        "FIELD_OPS_SUPTITLE": "Siku za Kazi Shambani kwa Shughuli na Eneo",
        "SUB_REEF_STARS": "Nyota za Matumbawe",
        "SUB_FENCE_WIRES": "Nyaya za Uzio",
        "SUB_CORAL_CLIPS": "Kibanio cha Matumbawe",
        "OUTPLANTED_FRAGMENTS": "Vipande Vilivyopandikizwa",
        "SUBSTRATE_TYPE": "Aina ya Kiunzi",
        "NO_SUBSTRATE_COUNTS": "Hakuna idadi ya viunzi iliyorekodiwa",
        "MONITORING_PERIOD": "Kipindi cha Ufuatiliaji",
        "FRAGMENTS_OUTPLANTED": "Vipande Vilivyopandikizwa",
        "NO_SESSION_OUTPLANTING": "Hakuna rekodi za vipindi vya upandikizaji",
        "ACTIVE_FRAGMENTS_NURSERY": "Vipande Hai Kitaluni",
        "NURSERY_NOT_REPORTED": "Vipande vya kitaluni havikuripotiwa",
        "NO_NURSERY_RECORDS": "Hakuna rekodi za kitalu",
        "RESTORATION_LABEL": "Urejesho",
        "NURSERY_LABEL": "Kitalu",
        "TRANSPLANTING_LABEL": "Upandikizaji",

        # Typst Template Text Variables (Injected into .typ templates via {{KEY}})
        "POSTER_ORG_SUBTITLE": "Programu ya Bahari ya WCS Tanzania • Muhtasari wa Takwimu za CatchViz",
        "LABEL_PERIOD": "Kipindi cha Ufuatiliaji",
        "LABEL_LOCATION": "Eneo",
        "LABEL_GENERATED": "Imetolewa",
        "LABEL_TOTAL_CATCH": "Jumla ya Samaki Waliorekodiwa",
        "LABEL_TOTAL_LANDINGS": "Jumla ya Mizigo",
        "LABEL_AVG_CATCH": "Wastani wa Samaki kwa Safari",
        "LABEL_SPECIES_COUNT": "Spishi Zilizorekodiwa",
        "LABEL_TOTAL_WEIGHT": "Jumla ya Uzito Uliorekodiwa",
        "LABEL_THREATENED_SHARE": "Spishi Zilizo Hatarini (CR/EN/VU)",
        "LABEL_TOTAL_TRANSPLANTED": "Vipande Vilivyopandikizwa",
        "LABEL_RESTORED_AREA": "Makadirio ya Eneo Lililorejeshwa",
        "LABEL_TOTAL_REEFSTARS": "Nyota za Matumbawe Zilizowekwa",
        "LABEL_NURSERY_TABLES": "Meza Hai za Vitalu",
        "FOOTER_NOTE": "Takwimu zimekusanywa kwa ushirikiano na Vikundi vya Usimamizi wa Rasilimali za Pwani (BMU) na wakusanya takwimu wa jamii.",
    },
}

# Optional domain-value translations (data categories like boat types, gears, species groups)
DATA_VALUE_I18N: Dict[str, Dict[str, str]] = {
    "sw": {
        "canoe": "Mtumbwi",
        "small_sail_boat": "Ngalawa / Mashua Ndogo",
        "large_sail_boat": "Jahazi / Mashua Kubwa",
        "support_boat": "Boti ya Msaada",
        "fiberglass_boat": "Boti ya Faiba",
        "reef_fish": "Samaki wa Mwambani",
        "small_pelagic": "Dagaa na Samaki Wadogo",
        "tuna_like": "Jamii ya Jodari / Nguru",
        "other": "Nyingine",
        "traps": "Madema",
        "basket_traps": "Madema",
        "ring_nets": "Nyavu za Kuzungusha",
        "long_line_short": "Dhulumati Fupi",
        "long_line_long": "Dhulumati Ndefu",
        "longline": "Dhulumati",
        "hand_line": "Mshipi",
        "hook_line": "Mshipi",
        "spear": "Mkuki",
        "spear_gun": "Bunduki ya Samaki",
        "beach_seines": "Juya la Pwani",
        "drift_net": "Jarife",
        "targeted": "Waliokusudiwa",
        "bycatch": "Samaki wa Ziada (Bycatch)",
        "nursery": "Kitalu",
        "transplanting": "Upandikizaji",
    }
}


def normalize_lang(lang: Optional[str]) -> str:
    """Normalizes language code to 'en' or 'sw'."""
    if not lang:
        return "en"
    code = str(lang).strip().lower()
    if code in ("sw", "kiswahili", "swahili"):
        return "sw"
    return "en"


def get_i18n(lang: str = "en", custom_strings: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """Returns merged localization dictionary for the target language."""
    norm = normalize_lang(lang)
    strings = dict(POSTER_I18N.get(norm, POSTER_I18N["en"]))
    if custom_strings:
        strings.update({k: str(v) for k, v in custom_strings.items() if v is not None})
    return strings


def t_str(key: str, lang: str = "en", custom_strings: Optional[Dict[str, str]] = None) -> str:
    """Fetches a localized UI/chart text string with safe fallback to English."""
    if custom_strings and key in custom_strings and custom_strings[key] is not None:
        return str(custom_strings[key])
    norm = normalize_lang(lang)
    return POSTER_I18N.get(norm, POSTER_I18N["en"]).get(key, POSTER_I18N["en"].get(key, key))


# ==============================================================================
# IUCN Reference Data for Sharks and Rays
# ==============================================================================
IUCN_COLUMNS = [
    'Shark_or_Ray',
    'Scientific_name',
    'Male_size_at_maturity_cm_DW_TL',
    'Female_size_at_maturity_cm_DW_TL',
    'Red_List_Status',
    'IUCN_color'
]

IUCN_VALUES = [
    ['Ray', 'Acroteriobatus zanzibarensis', np.nan, np.nan, 'NT', '#00A859'],
    ['Ray', 'Aetobatus ocellatus', 100, 150, 'VU', '#FFD800'],
    ['Ray', 'Aetomylaeus vespertilio', 170, np.nan, 'EN', '#FF7C00'],
    ['Shark', 'Alopias pelagicus', 250, 250, 'EN', '#FF7C00'],
    ['Shark', 'Alopias superciliosus', 245, 280, 'VU', '#FFD800'],
    ['Ray', 'Bathytoshia lata', 100, 110, 'LC', '#0085C8'],
    ['Shark', 'Carcharhinus albimarginatus', 160, 160, 'VU', '#FFD800'],
    ['Shark', 'Carcharhinus altimus', 215, 225, 'NT', '#00A859'],
    ['Shark', 'Carcharhinus amblyrhynchos', 110, 120, 'EN', '#FF7C00'],
    ['Shark', 'Carcharhinus brevipinna', np.nan, np.nan, 'VU', '#FFD800'],
    ['Shark', 'Carcharhinus falciformis', 180, 180, 'VU', '#FFD800'],
    ['Shark', 'Carcharhinus humani', 75, np.nan, 'DD', '#888888'],
    ['Shark', 'Carcharhinus leucas', 160, 180, 'NT', '#00A859'],
    ['Shark', 'Carcharhinus limbatus', np.nan, np.nan, 'VU', '#FFD800'],
    ['Shark', 'Carcharhinus longimanus', 170, 175, 'CR', '#D40000'],
    ['Shark', 'Carcharhinus melanopterus', 90, 95, 'VU', '#FFD800'],
    ['Shark', 'Carcharhinus obscurus', 215, 220, 'EN', '#FF7C00'],
    ['Shark', 'Carcharhinus plumbeus', np.nan, np.nan, 'EN', '#FF7C00'],
    ['Shark', 'Carcharhinus sealei', np.nan, np.nan, 'VU', '#FFD800'],
    ['Shark', 'Carcharhinus sorrah', 90, 95, 'NT', '#00A859'],
    ['Shark', 'Carcharhinus spp', np.nan, np.nan, 'NE', '#AAAAAA'],
    ['Shark', 'Carcharodon carcharias', 310, 400, 'VU', '#FFD800'],
    ['Shark', 'Centrophorus spp', np.nan, np.nan, 'NE', '#AAAAAA'],
    ['Shark', 'Cirrhigaleus asper', 90, 85, 'DD', '#888888'],
    ['Ray', 'Dasyatidae', np.nan, np.nan, 'NE', '#AAAAAA'],
    ['Shark', 'Echinorhinus brucus', np.nan, np.nan, 'EN', '#FF7C00'],
    ['Shark', 'Galeocerdo cuvier', 250, 275, 'NT', '#00A859'],
    ['Shark', 'Hemipristis elongata', 110, 120, 'VU', '#FFD800'],
    ['Shark', 'Heptranchias perlo', 75, 90, 'NT', '#00A859'],
    ['Shark', 'Heterodontus ramalheira', np.nan, np.nan, 'DD', '#888888'],
    ['Shark', 'Hexanchus griseus', 125, 400, 'NT', '#00A859'],
    ['Shark', 'Hexanchus nakamurai', 140, 125, 'NT', '#00A859'],
    ['Ray', 'Himantura leoparda', 70, np.nan, 'VU', '#FFD800'],
    ['Ray', 'Himantura uarnak', 80, np.nan, 'VU', '#FFD800'],
    ['Shark', 'Hypogaleus hyugaensis', 100, 100, 'LC', '#0085C8'],
    ['Shark', 'Isurus oxyrinchus', 165, 265, 'EN', '#FF7C00'],
    ['Shark', 'Isurus paucus', 165, 265, 'EN', '#FF7C00'],
    ['Shark', 'Loxodon macrorhinus', 60, 80, 'LC', '#0085C8'],
    ['Ray', 'Maculabatis ambigua', 60, 60, 'NT', '#00A859'],
    ['Ray', 'Megatrygon microps', np.nan, np.nan, 'DD', '#888888'],
    ['Ray', 'Mobula eregoodoo', 100, 90, 'EN', '#FF7C00'],
    ['Ray', 'Mobula kuhlii', 115, 115, 'EN', '#FF7C00'],
    ['Ray', 'Mobula mobular', 200, 235, 'EN', '#FF7C00'],
    ['Ray', 'Mobula tarapacana', 235, 270, 'EN', '#FF7C00'],
    ['Ray', 'Mobula thurstoni', 150, 150, 'EN', '#FF7C00'],
    ['Shark', 'Mustelus manazo', 55, 60, 'EN', '#FF7C00'],
    ['Shark', 'Mustelus mosis', 65, 75, 'NT', '#00A859'],
    ['Ray', 'Neotrygon caeruleopunctata', 30, np.nan, 'NE', '#AAAAAA'],
    ['Shark', 'Odontaspis ferox', 200, 300, 'VU', '#FFD800'],
    ['Ray', 'Pastinachus ater', np.nan, np.nan, 'LC', '#0085C8'],
    ['Ray', 'Pateobatis fai', 110, np.nan, 'VU', '#FFD800'],
    ['Ray', 'Pateobatis jenkinsii', 75, np.nan, 'VU', '#FFD800'],
    ['Shark', 'Prionace glauca', 185, 185, 'NT', '#00A859'],
    ['Shark', 'Pseudoginglymostoma brevicaudatum', 60, 55, 'CR', '#D40000'],
    ['Ray', 'Rhina ancylostoma', np.nan, np.nan, 'CR', '#D40000'],
    ['Ray', 'Rhina ancylostomus', 150, 180, 'CR', '#D40000'],
    ['Ray', 'Rhinobatos austini', np.nan, np.nan, 'DD', '#888888'],
    ['Ray', 'Rhinoptera jayakari', 80, np.nan, 'NE', '#AAAAAA'],
    ['Shark', 'Rhizoprionodon acutus', 55, 60, 'VU', '#FFD800'],
    ['Ray', 'Rhynchobatus australiae', 125, 155, 'CR', '#D40000'],
    ['Shark', 'Sphyrna lewini', 140, 210, 'CR', '#D40000'],
    ['Shark', 'Sphyrna mokarran', 225, 210, 'CR', '#D40000'],
    ['Shark', 'Sphyrna spp', np.nan, np.nan, 'VU', '#FFD800'],
    ['Shark', 'Sphyrna zygaena', 250, 265, 'VU', '#FFD800'],
    ['Shark', 'Squalus mitsukurii', np.nan, np.nan, 'LC', '#0085C8'],
    ['Shark', 'Squalus spp', 90, 85, 'NE', '#AAAAAA'],
    ['Shark', 'Stegostoma tigrinum', 150, 170, 'EN', '#FF7C00'],
    ['Ray', 'Taeniura lymma', 20, np.nan, 'NT', '#00A859'],
    ['Ray', 'Taeniurops meyeni', 100, np.nan, 'VU', '#FFD800'],
    ['Ray', 'Torpedo fuscomaculata', np.nan, np.nan, 'DD', '#888888'],
    ['Shark', 'Triaenodon obesus', 105, 105, 'VU', '#FFD800'],
    ['Ray', 'Urogymnus asperrimus', 90, 100, 'VU', '#FFD800']
]

DF_IUCN = pd.DataFrame(IUCN_VALUES, columns=IUCN_COLUMNS)

IUCN_PALETTE = {
    'CR': '#D40000',
    'EN': '#FF7C00',
    'VU': '#FFD800',
    'NT': '#00A859',
    'LC': '#0085C8',
    'DD': '#888888',
    'NE': '#CCCCCC',
}

# ==============================================================================
# Restoration Coordinates & Sites (Aligned with restoration.py)
# ==============================================================================
RESTORATION_PROJECT_COORDS = [
    ['moa', -4.77763, 39.19956],
    ['kigombe', -5.26431, 39.07310],
    ['msuka', -4.90274, 39.72391]
]
DF_RESTORATION_PROJECT_COORDS = pd.DataFrame(
    RESTORATION_PROJECT_COORDS,
    columns=['project_site', 'latitude', 'longitude']
)

RESTORATION_SUBSITE_COORDS = [
    ['nursery_kirui', -4.77763, 39.19956],
    ['transplanting_kirui_shangani', -4.75601, 39.21939],
    ['transplanting_kirui_corner', -4.77067, 39.21169],
    ['transplanting_kirui_exp', -4.75253, 39.23363],
    ['nursery_kigombe', -5.26431, 39.07310],
    ['transplanting_kigombe_taa', -5.27990, 39.07984],
    ['transplanting_kigome_makome', -5.29569, 39.09755],
    ['nursery_msuka', -4.90274, 39.72391],
    ['transplanting_msuka_panga_punge', -4.87030, 39.80540]
]
DF_RESTORATION_COORDS = pd.DataFrame(
    RESTORATION_SUBSITE_COORDS,
    columns=['site_name', 'latitude', 'longitude']
)

# Built-in offline fallback rings for Mainland Tanzania, Unguja, Pemba, and Mafia
BUILTIN_TZ_COASTLINE_RINGS: List[List[Tuple[float, float]]] = [
    [
        (35.00, -3.50), (39.60, -3.50), (39.68, -4.05), (39.45, -4.35),
        (39.22, -4.66), (39.18, -4.78), (39.12, -4.95), (39.11, -5.07),
        (39.06, -5.26), (38.98, -5.43), (38.89, -5.65), (38.80, -5.88),
        (38.78, -6.05), (38.85, -6.28), (38.91, -6.44), (39.06, -6.58),
        (39.22, -6.72), (39.29, -6.82), (39.38, -6.87), (39.54, -6.99),
        (39.48, -7.22), (39.42, -7.45), (39.36, -7.68), (39.35, -7.85),
        (39.32, -8.08), (39.28, -8.32), (39.35, -8.55), (39.42, -8.75),
        (39.51, -8.93), (39.48, -9.15), (39.55, -9.42), (39.62, -9.70),
        (39.72, -9.99), (39.95, -10.12), (40.12, -10.28), (40.25, -10.27),
        (40.44, -10.48), (40.55, -10.80), (40.55, -12.00), (35.00, -12.00),
        (35.00, -3.50),
    ],
    [
        (39.295, -5.725), (39.335, -5.785), (39.355, -5.860), (39.375, -5.990),
        (39.425, -6.100), (39.430, -6.170), (39.490, -6.140), (39.535, -6.270),
        (39.550, -6.320), (39.555, -6.420), (39.465, -6.475), (39.385, -6.405),
        (39.330, -6.335), (39.270, -6.305), (39.245, -6.225), (39.185, -6.162),
        (39.210, -6.100), (39.185, -5.985), (39.245, -5.875), (39.275, -5.785),
        (39.295, -5.725),
    ],
    [
        (39.685, -4.875), (39.725, -4.910), (39.785, -4.965), (39.845, -5.035),
        (39.865, -5.085), (39.845, -5.210), (39.830, -5.310), (39.765, -5.425),
        (39.690, -5.465), (39.645, -5.360), (39.685, -5.285), (39.735, -5.250),
        (39.695, -5.175), (39.715, -5.060), (39.655, -5.020), (39.665, -4.930),
        (39.685, -4.875),
    ],
    [
        (39.915, -7.640), (39.925, -7.740), (39.885, -7.865), (39.835, -7.965),
        (39.725, -7.995), (39.655, -7.915), (39.695, -7.825), (39.760, -7.750),
        (39.845, -7.685), (39.915, -7.640),
    ],
]

_COASTLINE_RINGS_CACHE: Optional[List[List[Tuple[float, float]]]] = None

TILE_PROVIDERS = [
    (
        "osm_standard",
        "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        "© OpenStreetMap contributors",
    ),
]


def setup_mpl_style():
    """Sets professional publication styling and transparent backgrounds for all figures."""
    plt.rcParams.update({
        'figure.autolayout': False,
        'figure.dpi': 300,
        'savefig.transparent': POSTER_STYLE["transparent_bg"],
        'figure.facecolor': 'none' if POSTER_STYLE["transparent_bg"] else 'white',
        'axes.facecolor': 'none' if POSTER_STYLE["transparent_bg"] else 'white',
        'font.family': POSTER_STYLE["font_family"],
        'font.sans-serif': POSTER_STYLE["font_list"],
        'font.size': 13,
        'axes.labelsize': 14,
        'axes.titlesize': 16,
        'axes.titleweight': 'bold',
        'axes.labelweight': 'bold',
        'text.color': POSTER_STYLE["text_color"],
        'axes.labelcolor': POSTER_STYLE["text_color"],
        'axes.titlecolor': POSTER_STYLE["text_color"],
        'xtick.color': POSTER_STYLE["muted_color"],
        'ytick.color': POSTER_STYLE["muted_color"],
        'axes.edgecolor': POSTER_STYLE["line_color"],
        'axes.linewidth': 1.2,
        'xtick.labelsize': 12,
        'ytick.labelsize': 12,
        'legend.fontsize': 12,
        'legend.frameon': True,
        'legend.facecolor': 'white',
        'legend.framealpha': 0.85,
        'legend.edgecolor': '#e2e8f0',
        'figure.titlesize': 18,
    })


# ==============================================================================
# Helpers: GPS Sanitization, Basemap Tiles & Offline Coastline Fallback
# ==============================================================================
def _filter_valid_tz_coords(df: pd.DataFrame, lat_col: str, lon_col: str) -> pd.DataFrame:
    """Filters out (0, 0) Kobo GPS defaults and non-East Africa outliers."""
    out = df.copy()
    out[lat_col] = pd.to_numeric(out[lat_col], errors='coerce')
    out[lon_col] = pd.to_numeric(out[lon_col], errors='coerce')
    valid = (
        out[lat_col].between(-15.0, 2.0)
        & out[lon_col].between(28.0, 45.0)
        & ~((out[lat_col].abs() < 0.01) & (out[lon_col].abs() < 0.01))
    )
    return out[valid]


def _lonlat_to_mercator(lon: float, lat: float) -> Tuple[float, float]:
    """Converts WGS84 (lon, lat) to Web Mercator (EPSG:3857) meters."""
    R = 6378137.0
    x = math.radians(lon) * R
    lat_clamped = max(min(lat, 85.05112878), -85.05112878)
    y = math.log(math.tan(math.pi / 4.0 + math.radians(lat_clamped) / 2.0)) * R
    return x, y


def _tile_bounds_mercator(xtile: int, ytile: int, zoom: int) -> Tuple[float, float, float, float]:
    """Returns (xmin, xmax, ymin, ymax) in EPSG:3857 meters for an XYZ tile."""
    R = 6378137.0
    origin = math.pi * R
    tile_size = (2.0 * origin) / (2 ** zoom)
    xmin = -origin + xtile * tile_size
    xmax = xmin + tile_size
    ymax = origin - ytile * tile_size
    ymin = ymax - tile_size
    return xmin, xmax, ymin, ymax


def _fetch_basemap_tiles(
    xmin_m: float, xmax_m: float, ymin_m: float, ymax_m: float, zoom: int = 8
):
    """
    Fetches, caches, and stitches XYZ raster map tiles (OpenStreetMap)
    in Web Mercator (EPSG:3857).
    """
    R = 6378137.0
    origin = math.pi * R
    n = 2 ** zoom
    tile_span = (2.0 * origin) / n

    x_min_tile = max(0, int((xmin_m + origin) / tile_span))
    x_max_tile = min(n - 1, int((xmax_m + origin) / tile_span))
    y_min_tile = max(0, int((origin - ymax_m) / tile_span))
    y_max_tile = min(n - 1, int((origin - ymin_m) / tile_span))

    if (x_max_tile - x_min_tile + 1) * (y_max_tile - y_min_tile + 1) > 49:
        return None, None, None

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    headers = {
        "User-Agent": "CatchViz-WCS-Tanzania-Marine-Program/1.0 (https://tanzania.wcs.org)",
        "Accept": "image/png,image/*;q=0.8",
    }

    base_dir = Path(__file__).resolve().parent if '__file__' in globals() else Path.cwd()
    cache_root = base_dir / "posters" / ".tile_cache"

    tile_px = 256
    cols = x_max_tile - x_min_tile + 1
    rows = y_max_tile - y_min_tile + 1

    west_m, _, _, north_m = _tile_bounds_mercator(x_min_tile, y_min_tile, zoom)
    _, east_m, south_m, _ = _tile_bounds_mercator(x_max_tile, y_max_tile, zoom)
    extent_m = (west_m, east_m, south_m, north_m)

    for provider_id, url_tmpl, attribution in TILE_PROVIDERS:
        canvas = Image.new("RGBA", (cols * tile_px, rows * tile_px))
        provider_ok = True

        for ix, xt in enumerate(range(x_min_tile, x_max_tile + 1)):
            for iy, yt in enumerate(range(y_min_tile, y_max_tile + 1)):
                cache_file = cache_root / provider_id / str(zoom) / str(xt) / f"{yt}.png"
                tile_bytes = None

                if cache_file.exists() and cache_file.stat().st_size > 0:
                    tile_bytes = cache_file.read_bytes()
                else:
                    url = url_tmpl.format(z=zoom, x=xt, y=yt)
                    try:
                        req = urllib.request.Request(url, headers=headers)
                        with urllib.request.urlopen(req, timeout=8, context=ctx) as resp:
                            tile_bytes = resp.read()
                        cache_file.parent.mkdir(parents=True, exist_ok=True)
                        cache_file.write_bytes(tile_bytes)
                    except Exception:
                        provider_ok = False
                        break

                try:
                    tile_img = Image.open(BytesIO(tile_bytes)).convert("RGBA")
                    if tile_img.size != (tile_px, tile_px):
                        tile_img = tile_img.resize((tile_px, tile_px), Image.Resampling.LANCZOS)
                    canvas.paste(tile_img, (ix * tile_px, iy * tile_px))
                except Exception:
                    if cache_file.exists():
                        cache_file.unlink(missing_ok=True)
                    provider_ok = False
                    break

            if not provider_ok:
                break

        if provider_ok:
            return np.asarray(canvas), extent_m, attribution

    return None, None, None


def _ring_intersects_bbox(
    ring: List[Tuple[float, float]],
    xmin: float, xmax: float, ymin: float, ymax: float
) -> bool:
    lons = [pt[0] for pt in ring]
    lats = [pt[1] for pt in ring]
    return not (max(lons) < xmin or min(lons) > xmax or max(lats) < ymin or min(lats) > ymax)


def _extract_rings_from_geojson(
    geojson_obj: Dict[str, Any],
    xmin: float = 35.0, xmax: float = 42.5,
    ymin: float = -12.5, ymax: float = -3.0
) -> List[List[Tuple[float, float]]]:
    rings: List[List[Tuple[float, float]]] = []
    features = geojson_obj.get("features", [])
    if not features and geojson_obj.get("type") in ("Polygon", "MultiPolygon"):
        features = [{"geometry": geojson_obj}]

    for feat in features:
        geom = feat.get("geometry") or {}
        gtype = geom.get("type")
        coords = geom.get("coordinates") or []
        if gtype == "Polygon":
            if coords and coords[0]:
                ring = [(float(p[0]), float(p[1])) for p in coords[0]]
                if _ring_intersects_bbox(ring, xmin, xmax, ymin, ymax):
                    rings.append(ring)
        elif gtype == "MultiPolygon":
            for poly in coords:
                if poly and poly[0]:
                    ring = [(float(p[0]), float(p[1])) for p in poly[0]]
                    if _ring_intersects_bbox(ring, xmin, xmax, ymin, ymax):
                        rings.append(ring)
    return rings


def get_coastline_rings() -> List[List[Tuple[float, float]]]:
    """
    Offline coastline fallback: checks local GeoJSON files first, then falls
    back immediately to BUILTIN_TZ_COASTLINE_RINGS.
    """
    global _COASTLINE_RINGS_CACHE
    if _COASTLINE_RINGS_CACHE is not None:
        return _COASTLINE_RINGS_CACHE

    base_dir = Path(__file__).resolve().parent if '__file__' in globals() else Path.cwd()
    candidates = [
        base_dir / "data" / "tz_coast.geojson",
        base_dir / "data" / "tanzania_coastline.geojson",
        base_dir / "data" / "zanzibar_coast.geojson",
        base_dir / "data" / "tz_coast_10m_cache.geojson",
        Path("data/tz_coast.geojson"),
        Path("tz_coast.geojson"),
    ]

    for cand in candidates:
        if cand.exists():
            try:
                data = json.loads(cand.read_text(encoding="utf-8"))
                rings = _extract_rings_from_geojson(data)
                if rings:
                    _COASTLINE_RINGS_CACHE = rings
                    return rings
            except Exception:
                continue

    _COASTLINE_RINGS_CACHE = BUILTIN_TZ_COASTLINE_RINGS
    return _COASTLINE_RINGS_CACHE


def render_clean_map(
    ax,
    coords_df: pd.DataFrame,
    lon_col: str,
    lat_col: str,
    label_col: str,
    count_col: str,
    marker_color: str = "#1d6fa5",
    edge_color: str = "#ffffff",
    label_formatter=None,
    size_series=None,
    color_series=None,
    lang: str = "en",
):
    """
    Renders a static 300 DPI map using OpenStreetMap tiles
    with guaranteed offline coastline fallback.
    """
    lon_span = coords_df[lon_col].max() - coords_df[lon_col].min()
    lat_span = coords_df[lat_col].max() - coords_df[lat_col].min()
    pad_lon = max(0.45, lon_span * 0.38)
    pad_lat = max(0.45, lat_span * 0.38)

    xmin = coords_df[lon_col].min() - pad_lon
    xmax = coords_df[lon_col].max() + pad_lon
    ymin = coords_df[lat_col].min() - pad_lat
    ymax = coords_df[lat_col].max() + pad_lat

    max_span = max(xmax - xmin, ymax - ymin)
    zoom = 9 if max_span < 1.3 else (8 if max_span < 2.8 else (7 if max_span < 5.5 else 6))

    xmin_m, ymin_m = _lonlat_to_mercator(xmin, ymin)
    xmax_m, ymax_m = _lonlat_to_mercator(xmax, ymax)

    basemap_img, extent_m, attribution = _fetch_basemap_tiles(xmin_m, xmax_m, ymin_m, ymax_m, zoom=zoom)

    if basemap_img is not None:
        pts_m = [_lonlat_to_mercator(float(r[lon_col]), float(r[lat_col])) for _, r in coords_df.iterrows()]
        xs = [p[0] for p in pts_m]
        ys = [p[1] for p in pts_m]

        ax.imshow(basemap_img, extent=extent_m, interpolation="bilinear", zorder=1)
        ax.set_xlim(xmin_m, xmax_m)
        ax.set_ylim(ymin_m, ymax_m)
        ax.text(
            0.995, 0.01, attribution,
            transform=ax.transAxes, ha="right", va="bottom",
            fontsize=7.5, color="#334155",
            bbox=dict(boxstyle="round,pad=0.2", facecolor="white", alpha=0.75, edgecolor="none"),
            zorder=5,
        )
    else:
        if not POSTER_STYLE["transparent_bg"]:
            ax.figure.patch.set_facecolor("#e8f3fa")
            ax.set_facecolor("#e8f3fa")
        xs = coords_df[lon_col].tolist()
        ys = coords_df[lat_col].tolist()

        rings = get_coastline_rings()
        if rings:
            patches = [Polygon(ring, closed=True) for ring in rings]
            pc = PatchCollection(
                patches,
                facecolor="#f8fafc",
                edgecolor="#64748b",
                linewidth=1.25,
                zorder=1,
            )
            ax.add_collection(pc)
        ax.set_xlim(xmin, xmax)
        ax.set_ylim(ymin, ymax)

    if size_series is not None:
        sizes = size_series
    else:
        max_n = max(float(coords_df[count_col].max()), 1.0)
        sizes = 240 + (coords_df[count_col] / max_n) * 900

    colors = color_series if color_series is not None else marker_color

    ax.scatter(
        xs,
        ys,
        s=sizes,
        c=colors,
        alpha=0.88,
        edgecolors=edge_color,
        linewidth=2.0,
        zorder=3,
    )

    for (_, row), px, py in zip(coords_df.iterrows(), xs, ys):
        if label_formatter is not None:
            label_txt = label_formatter(row)
        else:
            site_name = clean_label(row[label_col], lang=lang)
            label_txt = f"{site_name} (n={int(row[count_col]):,})"

        txt = ax.annotate(
            label_txt,
            (px, py),
            textcoords="offset points",
            xytext=(0, 14),
            ha="center",
            va="bottom",
            fontsize=11,
            fontweight="bold",
            color="#0f172a",
            zorder=4,
        )
        txt.set_path_effects([pe.withStroke(linewidth=3.2, foreground="white")])

    ax.set_aspect("equal")
    ax.grid(False)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)


# ==============================================================================
# Helpers: Formatting & Typst Escaping
# ==============================================================================
def typst_escape(value: Any) -> str:
    """Escapes strings for safe inclusion in Typst markup."""
    if value is None or pd.isna(value):
        return ""
    text = str(value)
    for ch in ['\\', '#', '$', '@', '*', '`', '<', '>']:
        text = text.replace(ch, f'\\{ch}')
    text = text.replace('_', '\\_')
    return text


def clean_label(value: Any, lang: str = "en") -> str:
    """Creates a human-readable localized title label from snake_case strings."""
    if value is None or pd.isna(value):
        return ""
    raw_key = str(value).strip().lower()
    norm = normalize_lang(lang)
    if norm in DATA_VALUE_I18N and raw_key in DATA_VALUE_I18N[norm]:
        return DATA_VALUE_I18N[norm][raw_key]
    text = str(value).replace('_', ' ').strip()
    return text.title()


def find_typst_binary() -> Optional[str]:
    """Finds the Typst binary on system PATH or common macOS/Linux locations."""
    path_binary = shutil.which("typst")
    if path_binary:
        return path_binary

    candidates = [
        "/opt/homebrew/bin/typst",
        "/usr/local/bin/typst",
        os.path.expanduser("~/.cargo/bin/typst"),
        os.path.expanduser("~/.local/bin/typst"),
        "/opt/local/bin/typst",
        "/usr/bin/typst",
    ]
    for c in candidates:
        if os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    return None


def check_typst_available() -> Tuple[bool, str]:
    """Checks whether Typst CLI or Python package is available."""
    try:
        import typst
        return True, "python-typst"
    except ImportError:
        pass

    binary = find_typst_binary()
    if binary:
        return True, binary

    return False, "Not found"


def compile_typst(typst_file: Path, output_pdf: Path) -> Tuple[bool, Optional[str]]:
    """Compiles a Typst source file to PDF using PROJECT_ROOT as the Typst root."""
    root_dir = str(PROJECT_ROOT)

    try:
        import typst
        typst.compile(str(typst_file), output=str(output_pdf), root=root_dir)
        if output_pdf.exists() and output_pdf.stat().st_size > 0:
            return True, None
    except ImportError:
        pass
    except Exception as e:
        return False, f"Python typst compile error: {str(e)}"

    binary = find_typst_binary()
    if binary:
        try:
            cmd = [binary, "compile", "--root", root_dir, str(typst_file), str(output_pdf)]
            result = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if result.returncode == 0 and output_pdf.exists() and output_pdf.stat().st_size > 0:
                return True, None
            else:
                return False, f"Typst CLI error (code {result.returncode}): {result.stderr or result.stdout}"
        except Exception as e:
            return False, f"Typst execution error: {str(e)}"

    return False, (
        "Typst compiler not found. Please install Typst via `brew install typst` (macOS), "
        "`pip install typst`, or cargo `cargo install --locked typst-cli`."
    )


# ==============================================================================
# Figure Generators (Localized via lang & custom_strings)
# ==============================================================================
def plot_bony_fishes_figures(
    df: pd.DataFrame,
    output_dir: Path,
    lang: str = "en",
    custom_strings: Optional[Dict[str, str]] = None,
) -> Dict[str, Path]:
    """Generates all high-resolution figures for the Bony Fishes poster."""
    setup_mpl_style()
    figures = {}

    # 1. Geographic Distribution Map
    fig, ax = plt.subplots(figsize=(9, 6.5))
    if '_gps_latitude' in df.columns and '_gps_longitude' in df.columns and 'landing_site' in df.columns:
        df_gps = _filter_valid_tz_coords(df, '_gps_latitude', '_gps_longitude')
        med_coords = df_gps.groupby('landing_site')[['_gps_latitude', '_gps_longitude']].median().dropna()
        total_counts = df.groupby('landing_site').size().rename('count')
        coords = med_coords.join(total_counts).rename(
            columns={'_gps_latitude': 'lat', '_gps_longitude': 'lon'}
        ).reset_index()

        if not coords.empty:
            render_clean_map(
                ax=ax,
                coords_df=coords,
                lon_col='lon',
                lat_col='lat',
                label_col='landing_site',
                count_col='count',
                marker_color='#0284c7',
                edge_color='#ffffff',
                lang=lang,
            )
            plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
            map_path = output_dir / "fig_map.png"
            plt.savefig(map_path, dpi=300, bbox_inches='tight', pad_inches=0)
            plt.close(fig)
            figures['map'] = map_path
        else:
            ax.text(0.5, 0.5, t_str('NO_VALID_GPS', lang, custom_strings), ha='center', va='center')
            ax.axis('off')
            map_path = output_dir / "fig_map.png"
            plt.savefig(map_path, dpi=300, bbox_inches='tight')
            plt.close(fig)
            figures['map'] = map_path
    else:
        ax.text(0.5, 0.5, t_str('GPS_NOT_FOUND', lang, custom_strings), ha='center', va='center')
        ax.axis('off')
        map_path = output_dir / "fig_map.png"
        plt.savefig(map_path, dpi=300, bbox_inches='tight')
        plt.close(fig)
        figures['map'] = map_path

    # 2. Sampling Effort Over Time
    fig, ax = plt.subplots(figsize=(9, 5.5))
    if 'today' in df.columns:
        df_time = df.copy()
        df_time['today'] = pd.to_datetime(df_time['today'], errors='coerce')
        df_time = df_time.dropna(subset=['today'])
        if not df_time.empty:
            df_time['period'] = df_time['today'].dt.to_period('M')
            effort_time = df_time.groupby(['period', 'landing_site'])['_uuid'].count().unstack(fill_value=0)
            effort_time.columns = [clean_label(c, lang=lang) for c in effort_time.columns]

            colors = plt.cm.tab10(np.linspace(0, 1, max(1, len(effort_time.columns))))
            effort_time.plot(kind='bar', stacked=True, ax=ax, color=colors, width=0.85, edgecolor='#334155', linewidth=0.5)

            ax.set_xlabel(t_str('SAMPLING_MONTH', lang, custom_strings))
            ax.set_ylabel(t_str('NUM_LANDINGS', lang, custom_strings))

            labels = [p.strftime('%b %Y') for p in effort_time.index]
            ax.set_xticklabels(labels, rotation=45, ha='right', fontsize=10)
            ax.legend(title=t_str('LANDING_SITE', lang, custom_strings), bbox_to_anchor=(1.02, 1), loc='upper left', frameon=True)
            ax.grid(axis='y', linestyle='--', alpha=0.4)
        else:
            ax.text(0.5, 0.5, t_str('NO_VALID_DATES_EFFORT', lang, custom_strings), ha='center', va='center')
    plt.tight_layout()
    effort_path = output_dir / "fig_effort.png"
    plt.savefig(effort_path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    figures['effort'] = effort_path

    # 3. Landings by Boat Type
    fig, ax = plt.subplots(figsize=(8.5, 5))
    if 'boat_type' in df.columns:
        boat_type = df.groupby('boat_type')['_uuid'].count().sort_values(ascending=True)
        if not boat_type.empty:
            y_labels = [clean_label(x, lang=lang) for x in boat_type.index]
            bars = ax.barh(y_labels, boat_type.values, color='#0284c7', edgecolor='#0369a1', height=0.65)
            for bar in bars:
                w = bar.get_width()
                ax.text(w + max(boat_type.values) * 0.015, bar.get_y() + bar.get_height()/2, f"{int(w):,}",
                        va='center', fontsize=11, fontweight='bold', color='#1e293b')
            ax.set_xlabel(t_str('NUM_LANDINGS_RECORDED', lang, custom_strings))
            ax.grid(axis='x', linestyle='--', alpha=0.4)
            ax.set_xlim(0, max(boat_type.values) * 1.15)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()
    boat_path = output_dir / "fig_boat.png"
    plt.savefig(boat_path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    figures['boat'] = boat_path

    # 4. Landings by Species Group (Donut with minor-slice filtering)
    fig, ax = plt.subplots(figsize=(10.5, 5.5))
    if 'group_catch' in df.columns:
        group_counts = df.groupby('group_catch')['_uuid'].count().sort_values(ascending=False)
        if not group_counts.empty:
            total_n = int(group_counts.sum())
            min_pct = 0.03

            major = group_counts[group_counts / total_n >= min_pct].copy()
            minor_sum = int(group_counts[group_counts / total_n < min_pct].sum())
            if minor_sum > 0:
                major['other'] = minor_sum

            palette = ['#0d9488', '#f59e0b', '#0284c7', '#ec4899', '#8b5cf6', '#94a3b8']
            colors = [palette[i % len(palette)] for i in range(len(major))]
            labels = [clean_label(x, lang=lang) for x in major.index]

            wedges, texts, autotexts = ax.pie(
                major.values,
                labels=labels,
                autopct=lambda pct: f'{pct:.1f}%' if pct >= 4.0 else '',
                startangle=140,
                colors=colors,
                wedgeprops=dict(width=0.45, edgecolor='white', linewidth=2),
                pctdistance=0.77,
                labeldistance=1.08,
            )

            for at in autotexts:
                at.set_color('white')
                at.set_fontweight('bold')
                at.set_fontsize(11)
            for t in texts:
                t.set_fontsize(11)
                t.set_fontweight('bold')

            ax.text(
                0, 0,
                f"{t_str('TOTAL', lang, custom_strings)}\n{total_n:,}",
                ha='center', va='center',
                fontsize=14, fontweight='bold', color='#1e293b',
            )
            ax.set_aspect('equal')
    plt.tight_layout()
    group_path = output_dir / "fig_species_group.png"
    plt.savefig(group_path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    figures['species_group'] = group_path

    # 5. Landings by Gear Type (Vertical Bars)
    fig, ax = plt.subplots(figsize=(8.5, 5))
    if 'gear_type' in df.columns:
        s = pd.Series(df['gear_type'].dropna()).astype(str)
        exploded = s.str.split(expand=False).explode()
        gear_counts = exploded.value_counts().head(8).sort_values(ascending=False)
        if not gear_counts.empty:
            x_labels = [clean_label(x, lang=lang) for x in gear_counts.index]
            bars = ax.bar(x_labels, gear_counts.values, color='#0d9488', edgecolor='#115e59', width=0.65)
            for bar in bars:
                h = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2, h + max(gear_counts.values) * 0.015, f"{int(h):,}",
                        ha='center', va='bottom', fontsize=11, fontweight='bold', color='#1e293b')
            ax.set_ylabel(t_str('NUM_RECORDS', lang, custom_strings))
            ax.tick_params(axis='x', rotation=30)
            plt.setp(ax.get_xticklabels(), ha='right')
            ax.grid(axis='y', linestyle='--', alpha=0.4)
            ax.set_ylim(0, max(gear_counts.values) * 1.15)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()
    gear_path = output_dir / "fig_gear.png"
    plt.savefig(gear_path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    figures['gear'] = gear_path

    # 6. Effort by Vessel & Site
    fig, ax = plt.subplots(figsize=(8.5, 5.5))
    if {'people', 'boats_landed', 'landing_site', 'boat_type'}.issubset(df.columns):
        try:
            mean_ppl = df.groupby(['today', 'landing_site', 'boat_type'])['people'].mean()
            sum_ppl = df.groupby(['today', 'landing_site', 'boat_type'])['people'].sum()
            med_boats = df.groupby(['today', 'landing_site', 'boat_type'])['boats_landed'].median()
            effort_raw = sum_ppl + mean_ppl * med_boats

            effort_df = effort_raw.reset_index(name='effort')
            effort_grouped = effort_df.groupby(['landing_site', 'boat_type'])['effort'].sum().unstack(fill_value=0)

            if not effort_grouped.empty:
                effort_grouped.index = [clean_label(x, lang=lang) for x in effort_grouped.index]
                clean_boats = [clean_label(b, lang=lang) for b in effort_grouped.columns]
                colors = plt.cm.Spectral(np.linspace(0.1, 0.9, len(effort_grouped.columns)))
                effort_grouped.plot(kind='bar', stacked=True, ax=ax, color=colors, edgecolor='#334155', linewidth=0.5)
                ax.legend(clean_boats, title=t_str('VESSEL_TYPE', lang, custom_strings), bbox_to_anchor=(1.02, 1), loc='upper left')
                ax.set_xlabel(t_str('LANDING_SITE', lang, custom_strings))
                ax.set_ylabel(t_str('EFFORT_INDEX_YLABEL', lang, custom_strings))
                plt.xticks(rotation=30, ha='right')
                ax.grid(axis='y', linestyle='--', alpha=0.4)
        except Exception as e:
            ax.text(0.5, 0.5, f'Effort calculation: {str(e)}', ha='center', va='center')
    else:
        ax.text(0.5, 0.5, t_str('EFFORT_UNAVAILABLE', lang, custom_strings), ha='center', va='center')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()
    vessel_path = output_dir / "fig_vessel_effort.png"
    plt.savefig(vessel_path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    figures['vessel_effort'] = vessel_path

    # 7. CPUE Trends (Monthly means + IQR band + linear fit)
    fig, ax = plt.subplots(figsize=(9, 5.5))
    if {'weight_catch', 'people', 'fishing_duration', 'landing_site'}.issubset(df.columns):
        df_cpue = df.copy()
        duration = pd.to_numeric(df_cpue['fishing_duration'], errors='coerce')
        people = pd.to_numeric(df_cpue['people'], errors='coerce')
        weight = pd.to_numeric(df_cpue['weight_catch'], errors='coerce')

        valid = (duration > 0) & (people > 0) & (weight >= 0)
        df_cpue = df_cpue[valid].copy()
        df_cpue['CPUE'] = weight / people / duration
        df_cpue.replace([np.inf, -np.inf], np.nan, inplace=True)
        df_cpue['today'] = pd.to_datetime(df_cpue['today'], errors='coerce')
        df_cpue = df_cpue.dropna(subset=['today', 'CPUE'])

        if not df_cpue.empty:
            df_cpue['month'] = df_cpue['today'].dt.to_period('M').dt.to_timestamp()
            monthly = (
                df_cpue.groupby(['month', 'landing_site'])['CPUE']
                .agg(
                    mean='mean',
                    q25=lambda s: s.quantile(0.25),
                    q75=lambda s: s.quantile(0.75),
                    n='count',
                )
                .reset_index()
            )

            sites = sorted(monthly['landing_site'].unique())
            palette = ['#0284c7', '#0d9488', '#f59e0b', '#e11d48', '#7c3aed', '#059669']
            colors = [palette[i % len(palette)] for i in range(len(sites))]

            for i, site in enumerate(sites):
                site_data = monthly[monthly['landing_site'] == site].sort_values('month')
                site_label = clean_label(site, lang=lang)
                c = colors[i]

                ax.fill_between(site_data['month'], site_data['q25'], site_data['q75'], color=c, alpha=0.14)
                ax.plot(
                    site_data['month'],
                    site_data['mean'],
                    marker='o',
                    markersize=6,
                    linewidth=1.6,
                    alpha=0.85,
                    color=c,
                    label=site_label,
                )

                if len(site_data) > 3:
                    x_num = mdates.date2num(site_data['month'])
                    m, b = np.polyfit(x_num, site_data['mean'].values, 1)
                    ax.plot(site_data['month'], m * x_num + b, color=c, linestyle='--', linewidth=2.4)

            ax.set_ylabel(t_str('CPUE_YLABEL', lang, custom_strings))
            ax.set_ylim(bottom=0)
            ax.grid(axis='y', linestyle='--', alpha=0.35)
            ax.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=5, maxticks=8))
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
            plt.setp(ax.get_xticklabels(), rotation=25, ha='right')

            ncol_leg = min(len(sites), 4)
            ax.legend(
                title=t_str('CPUE_LEGEND_TITLE', lang, custom_strings),
                loc='upper center',
                bbox_to_anchor=(0.5, 1.18),
                ncol=ncol_leg,
                frameon=False,
                fontsize=10.5,
                title_fontsize=10.5,
            )
        else:
            ax.text(0.5, 0.5, t_str('CPUE_INSUFFICIENT', lang, custom_strings), ha='center', va='center')
    else:
        ax.text(0.5, 0.5, t_str('CPUE_MISSING', lang, custom_strings), ha='center', va='center')

    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()
    cpue_path = output_dir / "fig_cpue.png"
    plt.savefig(cpue_path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    figures['cpue'] = cpue_path

    return figures

def plot_sharks_rays_size_distribution(
    df_merged: pd.DataFrame,
    output_dir: Path,
    lang: str = "en",
    custom_strings: Optional[Dict[str, str]] = None,
) -> Path:
    """
    Generates a single aggregate size-frequency distribution relative to
    published size-at-maturity (Size / Lm) across all species, with Sharks
    (Total Length / Lm) on the left y-axis and Rays (Disc Width / Lm) on the
    right twin y-axis with side-by-side bars.
    """
    setup_mpl_style()
    size_dist_path = output_dir / "fig_size_dist.png"

    df_size = df_merged.copy()
    df_size['size_cm'] = np.nan

    has_taxon = 'Shark_or_Ray' in df_size.columns
    is_shark = df_size['Shark_or_Ray'] == 'Shark' if has_taxon else pd.Series(False, index=df_size.index)
    is_ray = df_size['Shark_or_Ray'] == 'Ray' if has_taxon else pd.Series(False, index=df_size.index)

    if 'total_length' in df_size.columns:
        df_size.loc[is_shark, 'size_cm'] = pd.to_numeric(df_size.loc[is_shark, 'total_length'], errors='coerce')
    if 'disc_width' in df_size.columns:
        df_size.loc[is_ray, 'size_cm'] = pd.to_numeric(df_size.loc[is_ray, 'disc_width'], errors='coerce')

    # Fallback if Shark_or_Ray is missing
    if not (is_shark.any() or is_ray.any()):
        tl = pd.to_numeric(df_size['total_length'], errors='coerce') if 'total_length' in df_size.columns else pd.Series(np.nan, index=df_size.index)
        dw = pd.to_numeric(df_size['disc_width'], errors='coerce') if 'disc_width' in df_size.columns else pd.Series(np.nan, index=df_size.index)
        df_size['size_cm'] = tl.fillna(dw)

    # Resolve sex-specific Lm (fallback to mean/available Lm when sex is unrecorded or single-sex Lm exists)
    lm_f = (
        pd.to_numeric(df_size['Female_size_at_maturity_cm_DW_TL'], errors='coerce')
        if 'Female_size_at_maturity_cm_DW_TL' in df_size.columns
        else pd.Series(np.nan, index=df_size.index)
    )
    lm_m = (
        pd.to_numeric(df_size['Male_size_at_maturity_cm_DW_TL'], errors='coerce')
        if 'Male_size_at_maturity_cm_DW_TL' in df_size.columns
        else pd.Series(np.nan, index=df_size.index)
    )
    lm_mean = pd.concat([lm_f, lm_m], axis=1).mean(axis=1)

    sex_col = df_size['sex'] if 'sex' in df_size.columns else pd.Series(np.nan, index=df_size.index)
    df_size['lm_cm'] = np.where(
        sex_col == 'Female',
        lm_f.fillna(lm_mean),
        np.where(sex_col == 'Male', lm_m.fillna(lm_mean), lm_mean),
    )
    df_size['rel_size'] = df_size['size_cm'] / df_size['lm_cm']

    df_valid = df_size.dropna(subset=['rel_size'])
    df_valid = df_valid[(df_valid['rel_size'] > 0) & (df_valid['rel_size'] <= 3.0)]

    fig, ax = plt.subplots(figsize=(9.5, 5.2))

    if df_valid.empty:
        ax.text(0.5, 0.5, t_str('NO_MATURITY_DATA', lang, custom_strings), ha='center', va='center')
        ax.axis('off')
        plt.tight_layout()
        plt.savefig(size_dist_path, dpi=300, bbox_inches='tight')
        plt.close(fig)
        return size_dist_path

    norm_lang = normalize_lang(lang)
    bins = np.linspace(0, 2.5, 21)
    bin_centers = 0.5 * (bins[:-1] + bins[1:])
    bin_width = bins[1] - bins[0]
    bar_w = bin_width * 0.42

    lbl_thresh = t_str('MATURITY_THRESHOLD', lang, custom_strings)
    lbl_immature = t_str('IMMATURE_LABEL', lang, custom_strings)
    lbl_mature = t_str('MATURE_ADULT_LABEL', lang, custom_strings)
    y_base_lbl = t_str('NUM_INDIVIDUALS', lang, custom_strings)

    shark_color = '#0284c7'
    ray_color = '#0d9488'

    if has_taxon and df_valid['Shark_or_Ray'].isin(['Shark', 'Ray']).any():
        shark_df = df_valid[df_valid['Shark_or_Ray'] == 'Shark']
        ray_df = df_valid[df_valid['Shark_or_Ray'] == 'Ray']

        shark_sp = shark_df['Scientific_name'].nunique() if 'Scientific_name' in shark_df.columns else 0
        ray_sp = ray_df['Scientific_name'].nunique() if 'Scientific_name' in ray_df.columns else 0

        s_name = "Papa" if norm_lang == "sw" else "Sharks"
        r_name = "Taa" if norm_lang == "sw" else "Rays"

        shark_lbl = (
            f"{s_name} (TL / Lm, n={len(shark_df):,}, {shark_sp} spp.)"
        )
        ray_lbl = (
            f"{r_name} (DW / Lm, n={len(ray_df):,}, {ray_sp} spp.)"
        )

        ax2 = ax.twinx()
        handles, labels = [], []

        if not shark_df.empty:
            s_counts, _ = np.histogram(shark_df['rel_size'].values, bins=bins)
            b1 = ax.bar(
                bin_centers - bar_w / 2,
                s_counts,
                width=bar_w,
                color=shark_color,
                edgecolor='white',
                linewidth=0.8,
                label=shark_lbl,
            )
            max_y1 = max(float(s_counts.max()), 1.0)
            ax.set_ylim(0, max_y1 * 1.24)
            handles.append(b1)
            labels.append(shark_lbl)
        else:
            ax.set_ylim(0, 1.0)

        ax.set_ylabel(f"{y_base_lbl} — {s_name}", fontsize=11, color=shark_color)
        ax.tick_params(axis='y', colors=shark_color)
        ax.spines['left'].set_color(shark_color)
        ax.spines['top'].set_visible(False)

        if not ray_df.empty:
            r_counts, _ = np.histogram(ray_df['rel_size'].values, bins=bins)
            b2 = ax2.bar(
                bin_centers + bar_w / 2,
                r_counts,
                width=bar_w,
                color=ray_color,
                edgecolor='white',
                linewidth=0.8,
                label=ray_lbl,
            )
            max_y2 = max(float(r_counts.max()), 1.0)
            ax2.set_ylim(0, max_y2 * 1.24)
            handles.append(b2)
            labels.append(ray_lbl)
        else:
            ax2.set_ylim(0, 1.0)

        ax2.set_ylabel(f"{y_base_lbl} — {r_name}", fontsize=11, color=ray_color)
        ax2.tick_params(axis='y', colors=ray_color)
        ax2.spines['right'].set_color(ray_color)
        ax2.spines['top'].set_visible(False)

        thresh_line = ax.axvline(1.0, color='#0f172a', linestyle='--', linewidth=2.2, label=lbl_thresh)
        handles.append(thresh_line)
        labels.append(lbl_thresh)

        imm_lines = [f"{lbl_immature}:"]
        mat_lines = [f"{lbl_mature}:"]
        if not shark_df.empty:
            s_imm = (shark_df['rel_size'] < 1.0).mean() * 100
            imm_lines.append(f"{s_name} {s_imm:.1f}%")
            mat_lines.append(f"{s_name} {100.0 - s_imm:.1f}%")
        if not ray_df.empty:
            r_imm = (ray_df['rel_size'] < 1.0).mean() * 100
            imm_lines.append(f"{r_name} {r_imm:.1f}%")
            mat_lines.append(f"{r_name} {100.0 - r_imm:.1f}%")

        ax.text(
            0.48, 0.94,
            "\n".join(imm_lines),
            transform=ax.get_xaxis_transform(),
            ha='center', va='top', fontsize=10.5, fontweight='bold', color='#b91c1c'
        )
        ax.text(
            1.65, 0.94,
            "\n".join(mat_lines),
            transform=ax.get_xaxis_transform(),
            ha='center', va='top', fontsize=10.5, fontweight='bold', color='#047857'
        )

        ax.legend(handles, labels, loc='upper right', fontsize=9.5, frameon=True)
    else:
        counts_hist, _, _ = ax.hist(
            df_valid['rel_size'].values,
            bins=bins,
            color=shark_color,
            edgecolor='white',
            linewidth=0.8,
            label=f"{t_str('TOTAL', lang, custom_strings)} (n={len(df_valid):,})",
        )
        max_y = float(np.max(counts_hist)) if np.size(counts_hist) > 0 else 1.0
        imm_pct = (df_valid['rel_size'] < 1.0).mean() * 100
        ax.text(
            0.48, 0.94,
            f"{lbl_immature}:\n{imm_pct:.1f}%",
            transform=ax.get_xaxis_transform(),
            ha='center', va='top', fontsize=10.5, fontweight='bold', color='#b91c1c'
        )
        ax.text(
            1.65, 0.94,
            f"{lbl_mature}:\n{100.0 - imm_pct:.1f}%",
            transform=ax.get_xaxis_transform(),
            ha='center', va='top', fontsize=10.5, fontweight='bold', color='#047857'
        )
        ax.axvline(1.0, color='#0f172a', linestyle='--', linewidth=2.2, label=lbl_thresh)
        ax.set_ylim(0, max_y * 1.24)
        ax.set_ylabel(y_base_lbl, fontsize=11)
        ax.legend(loc='upper right', fontsize=9.5, frameon=True)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)

    ax.set_xlim(0, 2.5)
    ax.set_xlabel(t_str('MATURITY_RATIO_XLABEL', lang, custom_strings), fontsize=11)
    ax.grid(axis='y', linestyle='--', alpha=0.35)

    plt.tight_layout()
    plt.savefig(size_dist_path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    return size_dist_path

def plot_sharks_rays_figures(
    df: pd.DataFrame,
    output_dir: Path,
    lang: str = "en",
    custom_strings: Optional[Dict[str, str]] = None,
) -> Dict[str, Path]:
    """Generates all high-resolution figures for the Sharks and Rays poster."""
    setup_mpl_style()
    figures = {}

    df_merged = df.copy()
    if 'Scientific_name' in df_merged.columns:
        df_merged = pd.merge(df_merged, DF_IUCN, on='Scientific_name', how='left')

    # 1. Geographic Map
    fig, ax = plt.subplots(figsize=(9, 6.5))
    if '_gps_latitude' in df_merged.columns and '_gps_longitude' in df_merged.columns:
        loc_col = 'landing_site' if 'landing_site' in df_merged.columns else 'market'
        df_gps = _filter_valid_tz_coords(df_merged, '_gps_latitude', '_gps_longitude')

        med_coords = df_gps.groupby(loc_col)[['_gps_latitude', '_gps_longitude']].median().dropna()
        total_counts = df_merged.groupby(loc_col).size().rename('count')
        coords = med_coords.join(total_counts).rename(
            columns={'_gps_latitude': 'lat', '_gps_longitude': 'lon'}
        ).reset_index()

        if not coords.empty:
            render_clean_map(
                ax=ax,
                coords_df=coords,
                lon_col='lon',
                lat_col='lat',
                label_col=loc_col,
                count_col='count',
                marker_color='#ea580c',
                edge_color='#ffffff',
                lang=lang,
            )
            plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
            map_path = output_dir / "fig_map.png"
            plt.savefig(map_path, dpi=300, bbox_inches='tight', pad_inches=0)
            plt.close(fig)
            figures['map'] = map_path
        else:
            ax.text(0.5, 0.5, t_str('NO_VALID_COORDS', lang, custom_strings), ha='center', va='center')
            ax.axis('off')
            map_path = output_dir / "fig_map.png"
            plt.savefig(map_path, dpi=300, bbox_inches='tight')
            plt.close(fig)
            figures['map'] = map_path
    else:
        ax.axis('off')
        map_path = output_dir / "fig_map.png"
        plt.savefig(map_path, dpi=300, bbox_inches='tight')
        plt.close(fig)
        figures['map'] = map_path

    # 2. Top Landed Species by IUCN Status
    fig, ax = plt.subplots(figsize=(10, 5))
    if 'Scientific_name' in df_merged.columns and 'Red_List_Status' in df_merged.columns:
        sp_counts = df_merged.groupby(['Scientific_name', 'Red_List_Status'])['_uuid'].count().reset_index()
        top_sp = sp_counts.sort_values(by='_uuid', ascending=True).tail(12)

        if not top_sp.empty:
            colors = [IUCN_PALETTE.get(status, '#888888') for status in top_sp['Red_List_Status']]
            bars = ax.barh(top_sp['Scientific_name'], top_sp['_uuid'], color=colors, edgecolor='#1e293b', height=0.65)

            for bar, status in zip(bars, top_sp['Red_List_Status']):
                w = bar.get_width()
                ax.text(w + max(top_sp['_uuid']) * 0.015, bar.get_y() + bar.get_height()/2,
                        f"{int(w):,} [{status}]", va='center', fontsize=11, fontweight='bold', color='#0f172a')

            ax.set_xlabel(t_str('NUM_LANDINGS_RECORDED', lang, custom_strings))
            ax.grid(axis='x', linestyle='--', alpha=0.4)
            ax.set_xlim(0, max(top_sp['_uuid']) * 1.25)

            legend_elements = [
                Patch(facecolor=IUCN_PALETTE['CR'], edgecolor='#333', label=t_str('IUCN_CR', lang, custom_strings)),
                Patch(facecolor=IUCN_PALETTE['EN'], edgecolor='#333', label=t_str('IUCN_EN', lang, custom_strings)),
                Patch(facecolor=IUCN_PALETTE['VU'], edgecolor='#333', label=t_str('IUCN_VU', lang, custom_strings)),
                Patch(facecolor=IUCN_PALETTE['NT'], edgecolor='#333', label=t_str('IUCN_NT', lang, custom_strings)),
                Patch(facecolor=IUCN_PALETTE['LC'], edgecolor='#333', label=t_str('IUCN_LC', lang, custom_strings)),
            ]
            ax.legend(handles=legend_elements, loc='lower right', frameon=True, fontsize=10)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()
    species_path = output_dir / "fig_species.png"
    plt.savefig(species_path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    figures['species'] = species_path

    # 3. IUCN Red List Status Composition
    fig, ax = plt.subplots(figsize=(10, 5))
    if 'Red_List_Status' in df_merged.columns:
        iucn_order = ['CR', 'EN', 'VU', 'NT', 'LC', 'DD', 'NE']
        counts = df_merged['Red_List_Status'].value_counts()
        ordered_counts = [counts.get(s, 0) for s in iucn_order if counts.get(s, 0) > 0]
        ordered_statuses = [s for s in iucn_order if counts.get(s, 0) > 0]

        if ordered_counts:
            colors = [IUCN_PALETTE.get(s, '#888888') for s in ordered_statuses]
            bars = ax.bar(ordered_statuses, ordered_counts, color=colors, edgecolor='#1e293b', width=0.65)
            for bar in bars:
                h = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2, h + max(ordered_counts)*0.015, f"{int(h):,}",
                        ha='center', va='bottom', fontsize=11, fontweight='bold')
            ax.set_ylabel(t_str('NUM_LANDINGS', lang, custom_strings))
            ax.set_xlabel(t_str('IUCN_CATEGORY_XLABEL', lang, custom_strings))
            ax.grid(axis='y', linestyle='--', alpha=0.4)
            ax.set_ylim(0, max(ordered_counts) * 1.15)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()
    iucn_path = output_dir / "fig_iucn.png"
    plt.savefig(iucn_path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    figures['iucn'] = iucn_path

    # 4. Maturity Ratio Distribution
    fig, ax = plt.subplots(figsize=(8.5, 5))
    df_mat = df_merged.copy()
    df_mat['maturity'] = np.nan

    ray_male = (df_mat['sex'] == 'Male') & (df_mat['Shark_or_Ray'] == 'Ray')
    if 'disc_width' in df_mat.columns and 'Male_size_at_maturity_cm_DW_TL' in df_mat.columns:
        df_mat.loc[ray_male, 'maturity'] = pd.to_numeric(df_mat.loc[ray_male, 'disc_width'], errors='coerce') / pd.to_numeric(df_mat.loc[ray_male, 'Male_size_at_maturity_cm_DW_TL'], errors='coerce')

    ray_female = (df_mat['sex'] == 'Female') & (df_mat['Shark_or_Ray'] == 'Ray')
    if 'disc_width' in df_mat.columns and 'Female_size_at_maturity_cm_DW_TL' in df_mat.columns:
        df_mat.loc[ray_female, 'maturity'] = pd.to_numeric(df_mat.loc[ray_female, 'disc_width'], errors='coerce') / pd.to_numeric(df_mat.loc[ray_female, 'Female_size_at_maturity_cm_DW_TL'], errors='coerce')

    shark_male = (df_mat['sex'] == 'Male') & (df_mat['Shark_or_Ray'] == 'Shark')
    if 'total_length' in df_mat.columns and 'Male_size_at_maturity_cm_DW_TL' in df_mat.columns:
        df_mat.loc[shark_male, 'maturity'] = pd.to_numeric(df_mat.loc[shark_male, 'total_length'], errors='coerce') / pd.to_numeric(df_mat.loc[shark_male, 'Male_size_at_maturity_cm_DW_TL'], errors='coerce')

    shark_female = (df_mat['sex'] == 'Female') & (df_mat['Shark_or_Ray'] == 'Shark')
    if 'total_length' in df_mat.columns and 'Female_size_at_maturity_cm_DW_TL' in df_mat.columns:
        df_mat.loc[shark_female, 'maturity'] = pd.to_numeric(df_mat.loc[shark_female, 'total_length'], errors='coerce') / pd.to_numeric(df_mat.loc[shark_female, 'Female_size_at_maturity_cm_DW_TL'], errors='coerce')

    valid_mat = df_mat['maturity'].dropna()
    valid_mat = valid_mat[(valid_mat >= 0) & (valid_mat <= 3)]

    if not valid_mat.empty:
        bins = np.linspace(0, 3, 16)
        n, _, patches = ax.hist(valid_mat, bins=bins, color='#0284c7', edgecolor='white', linewidth=1.2)
        for p, b in zip(patches, bins[:-1]):
            if b < 1.0:
                p.set_facecolor('#ef4444')
            else:
                p.set_facecolor('#10b981')

        ax.axvline(1.0, color='black', linestyle='--', linewidth=2.5, label=t_str('MATURITY_THRESHOLD', lang, custom_strings))
        immature_pct = (valid_mat < 1.0).mean() * 100
        ax.text(0.45, max(n)*0.85, f"{t_str('IMMATURE_LABEL', lang, custom_strings)}:\n{immature_pct:.1f}%", fontsize=12, fontweight='bold', color='#b91c1c')
        ax.text(1.5, max(n)*0.85, f"{t_str('MATURE_ADULT_LABEL', lang, custom_strings)}:\n{100-immature_pct:.1f}%", fontsize=12, fontweight='bold', color='#047857')

        ax.set_xlabel(t_str('MATURITY_RATIO_XLABEL', lang, custom_strings))
        ax.set_ylabel(t_str('NUM_INDIVIDUALS', lang, custom_strings))
        ax.grid(axis='y', linestyle='--', alpha=0.4)
        ax.legend(loc='upper right')
    else:
        ax.text(0.5, 0.5, t_str('NO_MATURITY_DATA', lang, custom_strings), ha='center', va='center')

    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()
    mat_path = output_dir / "fig_maturity.png"
    plt.savefig(mat_path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    figures['maturity'] = mat_path

    # 5. Fishing Gear Utilization
    # 5. Fishing Gear Utilization (Grouped by Sharks vs. Rays)
    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    gears = [
        'gear_type/basket_traps', 'gear_type/hook_line', 'gear_type/spear_gun',
        'gear_type/beach_seines', 'gear_type/ring_nets', 'gear_type/gill_nets_3',
        'gear_type/gill_nets_6', 'gear_type/longline', 'gear_type/reef_seine_set_net',
        'gear_type/drift_net'
    ]

    has_taxon = 'Shark_or_Ray' in df_merged.columns
    is_shark = df_merged['Shark_or_Ray'] == 'Shark' if has_taxon else pd.Series(False, index=df_merged.index)
    is_ray = df_merged['Shark_or_Ray'] == 'Ray' if has_taxon else pd.Series(False, index=df_merged.index)

    gear_data = []
    for g in gears:
        if g in df_merged.columns:
            flag = pd.to_numeric(df_merged[g], errors='coerce') == 1
            total_cnt = int(flag.sum())
            if total_cnt > 0:
                name = clean_label(g.replace('gear_type/', ''), lang=lang)
                if has_taxon and (is_shark.any() or is_ray.any()):
                    shark_cnt = int((flag & is_shark).sum())
                    ray_cnt = int((flag & is_ray).sum())
                    gear_data.append((name, shark_cnt, ray_cnt, total_cnt))
                else:
                    gear_data.append((name, total_cnt, 0, total_cnt))

    if gear_data:
        gear_data.sort(key=lambda x: x[3])
        names, shark_vals, ray_vals, total_vals = zip(*gear_data)
        y = np.arange(len(names))

        if has_taxon and (is_shark.any() or is_ray.any()):
            bar_h = 0.38
            max_val = max(max(shark_vals), max(ray_vals), 1)
            shark_lbl = "Papa" if normalize_lang(lang) == "sw" else "Sharks"
            ray_lbl = "Taa" if normalize_lang(lang) == "sw" else "Rays"

            bars_shark = ax.barh(
                y + bar_h / 2, shark_vals, height=bar_h,
                color='#0284c7', edgecolor='#0369a1', label=shark_lbl
            )
            bars_ray = ax.barh(
                y - bar_h / 2, ray_vals, height=bar_h,
                color='#0d9488', edgecolor='#115e59', label=ray_lbl
            )

            for bar in bars_shark:
                w = bar.get_width()
                if w > 0:
                    ax.text(
                        w + max_val * 0.015, bar.get_y() + bar.get_height() / 2,
                        f"{int(w):,}", va='center', fontsize=9.5, fontweight='bold', color='#1e293b'
                    )
            for bar in bars_ray:
                w = bar.get_width()
                if w > 0:
                    ax.text(
                        w + max_val * 0.015, bar.get_y() + bar.get_height() / 2,
                        f"{int(w):,}", va='center', fontsize=9.5, fontweight='bold', color='#1e293b'
                    )

            ax.set_yticks(y)
            ax.set_yticklabels(names)
            ax.set_xlim(0, max_val * 1.18)
            ax.legend(loc='lower right', frameon=True, fontsize=10.5)
        else:
            bars = ax.barh(names, total_vals, color='#0d9488', edgecolor='#115e59', height=0.65)
            for bar in bars:
                w = bar.get_width()
                ax.text(
                    w + max(total_vals) * 0.015, bar.get_y() + bar.get_height() / 2,
                    f"{int(w):,}", va='center', fontsize=11, fontweight='bold', color='#1e293b'
                )
            ax.set_xlim(0, max(total_vals) * 1.15)

        ax.set_xlabel(t_str('NUM_LANDINGS_GEAR', lang, custom_strings))
        ax.grid(axis='x', linestyle='--', alpha=0.4)
    else:
        ax.text(0.5, 0.5, t_str('NO_GEAR_FLAGS', lang, custom_strings), ha='center', va='center')

    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()
    gear_path = output_dir / "fig_gear.png"
    plt.savefig(gear_path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    figures['gear'] = gear_path

    # 6. Targeted vs Bycatch Donut Chart
    fig, ax = plt.subplots(figsize=(6.5, 5))
    if 'targeted' in df_merged.columns:
        targeted_counts = df_merged['targeted'].value_counts()
        if not targeted_counts.empty:
            labels = [clean_label(x, lang=lang) for x in targeted_counts.index]
            colors = ['#f59e0b', '#0284c7', '#94a3b8'][:len(targeted_counts)]
            wedges, texts, autotexts = ax.pie(
                targeted_counts.values,
                labels=labels,
                autopct='%1.1f%%',
                startangle=140,
                colors=colors,
                wedgeprops=dict(width=0.45, edgecolor='white', linewidth=2),
                pctdistance=0.75
            )
            for at in autotexts:
                at.set_color('white')
                at.set_fontweight('bold')
                at.set_fontsize(12)
            for t in texts:
                t.set_fontsize(12)
                t.set_fontweight('bold')
    plt.tight_layout()
    targeted_path = output_dir / "fig_targeted.png"
    plt.savefig(targeted_path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    figures['targeted'] = targeted_path


    # 6. Targeted vs Bycatch Donut Chart

    fig, ax = plt.subplots(figsize=(6.5, 5))
    if 'targeted' in df_merged.columns:
        targeted_counts = df_merged['targeted'].dropna().value_counts()
        if not targeted_counts.empty:
            total_n = int(targeted_counts.sum())
            labels = [clean_label(x, lang=lang) for x in targeted_counts.index]
            palette = {'targeted': '#f59e0b', 'bycatch': '#0284c7'}
            colors = [palette.get(str(k).strip().lower(), '#94a3b8') for k in targeted_counts.index]

            def _fmt_pct_count(pct: float) -> str:
                count = int(round((pct / 100.0) * total_n))
                return f"{pct:.1f}%\n({count:,})" if pct >= 4.0 else ""

            wedges, texts, autotexts = ax.pie(
                targeted_counts.values,
                labels=labels,
                autopct=_fmt_pct_count,
                startangle=140,
                colors=colors,
                wedgeprops=dict(width=0.45, edgecolor='white', linewidth=2),
                pctdistance=0.77,
                labeldistance=1.08,
            )
            for at in autotexts:
                at.set_color('white')
                at.set_fontweight('bold')
                at.set_fontsize(10.5)
            for t in texts:
                t.set_fontsize(12)
                t.set_fontweight('bold')

            ax.text(
                0, 0,
                f"{t_str('TOTAL', lang, custom_strings)}\n{total_n:,}",
                ha='center', va='center',
                fontsize=14, fontweight='bold', color='#1e293b',
            )
            ax.set_aspect('equal')
        else:
            ax.text(0.5, 0.5, t_str('NO_RECORDS', lang, custom_strings), ha='center', va='center')
            ax.axis('off')
    else:
        ax.text(0.5, 0.5, t_str('NO_RECORDS', lang, custom_strings), ha='center', va='center')
        ax.axis('off')

    plt.tight_layout()
    targeted_path = output_dir / "fig_targeted.png"
    plt.savefig(targeted_path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    figures['targeted'] = targeted_path

    # 7. Sex Ratio Distribution
    # 7. Sex Ratio Distribution
    fig, ax = plt.subplots(figsize=(8.5, 5))
    if 'sex' in df_merged.columns and 'Scientific_name' in df_merged.columns:
        df_sex = df_merged.dropna(subset=['Scientific_name', 'sex']).copy()
        sex_norm = df_sex['sex'].astype(str).str.strip().str.lower()

        females = df_sex[sex_norm.isin(['female', 'f', 'jike'])].groupby('Scientific_name').size()
        males = df_sex[sex_norm.isin(['male', 'm', 'dume'])].groupby('Scientific_name').size()

        sex_ratio = (females / males).replace([np.inf, -np.inf], np.nan).dropna()
        sex_ratio = sex_ratio[(sex_ratio >= 0) & (sex_ratio <= 3)]

        if not sex_ratio.empty:
            bins = np.linspace(0, 3, 16)
            ax.hist(sex_ratio, bins=bins, color='#ec4899', edgecolor='white', linewidth=1.2)
            ax.axvline(1.0, color='black', linestyle='--', linewidth=2.5, label=t_str('PARITY_LABEL', lang, custom_strings))
            ax.set_xlabel(t_str('SEX_RATIO_XLABEL', lang, custom_strings))
            ax.set_ylabel(t_str('NUM_SPECIES', lang, custom_strings))
            ax.grid(axis='y', linestyle='--', alpha=0.4)
            ax.legend()
        else:
            ax.text(0.5, 0.5, t_str('NO_RECORDS', lang, custom_strings), ha='center', va='center')
            ax.axis('off')
    else:
        ax.text(0.5, 0.5, t_str('NO_RECORDS', lang, custom_strings), ha='center', va='center')
        ax.axis('off')

    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()
    sex_path = output_dir / "fig_sex_ratio.png"
    plt.savefig(sex_path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    figures['sex_ratio'] = sex_path

    # 8. Sampling Effort Over Time
    fig, ax = plt.subplots(figsize=(9, 5))
    date_col = 'date' if 'date' in df_merged.columns else ('today' if 'today' in df_merged.columns else None)
    if date_col:
        df_time = df_merged.copy()
        df_time['dt'] = pd.to_datetime(df_time[date_col], errors='coerce')
        df_time = df_time.dropna(subset=['dt'])
        if not df_time.empty:
            df_time['period'] = df_time['dt'].dt.to_period('M')
            loc_col = 'landing_site' if 'landing_site' in df_time.columns else 'market'
            effort_time = df_time.groupby(['period', loc_col])['_uuid'].count().unstack(fill_value=0)
            effort_time.columns = [clean_label(c, lang=lang) for c in effort_time.columns]

            colors = plt.cm.tab10(np.linspace(0, 1, max(1, len(effort_time.columns))))
            effort_time.plot(kind='bar', stacked=True, ax=ax, color=colors, width=0.85, edgecolor='#334155', linewidth=0.5)
            labels = [p.strftime('%b %Y') for p in effort_time.index]
            ax.set_xticklabels(labels, rotation=45, ha='right', fontsize=10)
            ax.set_xlabel(t_str('MONTH', lang, custom_strings))
            ax.set_ylabel(t_str('NUM_LANDINGS', lang, custom_strings))
            ax.legend(title=t_str('LOCATION', lang, custom_strings), bbox_to_anchor=(1.02, 1), loc='upper left', frameon=True)
            ax.grid(axis='y', linestyle='--', alpha=0.4)
    plt.tight_layout()
    effort_path = output_dir / "fig_effort.png"
    plt.savefig(effort_path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    figures['effort'] = effort_path

    # 9. Size-Frequency Distribution vs. Size at Maturity (Lm)
    figures['size_dist'] = plot_sharks_rays_size_distribution(df_merged, output_dir, lang=lang, custom_strings=custom_strings)

    return figures


def plot_restoration_figures(
    df: pd.DataFrame,
    output_dir: Path,
    lang: str = "en",
    custom_strings: Optional[Dict[str, str]] = None,
) -> Dict[str, Path]:
    """Generates all high-resolution figures for the Coral Reef Restoration poster."""
    setup_mpl_style()
    figures = {}

    df_plot = df.copy()
    if 'test' in df_plot.columns:
        df_plot = df_plot[df_plot['test'] != 'yes']

    if 'project_site' in df_plot.columns:
        if 'latitude' not in df_plot.columns or 'longitude' not in df_plot.columns:
            df_plot = pd.merge(df_plot, DF_RESTORATION_PROJECT_COORDS, on='project_site', how='left')
    elif 'site_name' in df_plot.columns and ('latitude' not in df_plot.columns or 'longitude' not in df_plot.columns):
        df_plot = pd.merge(df_plot, DF_RESTORATION_COORDS, on='site_name', how='left')

    num_cols = [
        'total_fragments_transplanted_to_date',
        'total_fragments_in_nursery_to_date',
        'total_reef_starts_deployed_to_date',
        'total_tables_in_nursery_to_date',
        'total_number_of_fragments_transplanted',
        'total_fragments_on_reef_stars_to_date',
        'total_fragments_on_fence_wires_to_date',
        'total_fragments_on_clips_to_date'
    ]
    for nc in num_cols:
        if nc in df_plot.columns:
            df_plot[nc] = pd.to_numeric(df_plot[nc], errors='coerce')

    date_col = 'datetime' if 'datetime' in df_plot.columns else ('Date' if 'Date' in df_plot.columns else ('date' if 'date' in df_plot.columns else None))
    if date_col and not df_plot.empty:
        df_plot['dt'] = pd.to_datetime(df_plot[date_col], format='mixed', errors='coerce')
    else:
        df_plot['dt'] = pd.NaT

    # 1. Map of Restoration Project Sites
    fig, ax = plt.subplots(figsize=(8, 5.5))
    map_group_col = 'project_site' if 'project_site' in df_plot.columns else 'site_name'
    if not df_plot.empty and 'latitude' in df_plot.columns and 'longitude' in df_plot.columns and map_group_col in df_plot.columns:
        df_gps = _filter_valid_tz_coords(df_plot, 'latitude', 'longitude')
        site_agg = df_gps.groupby([map_group_col, 'latitude', 'longitude'], as_index=False).agg({
            'total_fragments_in_nursery_to_date': 'max',
            'total_fragments_transplanted_to_date': 'max',
            '_uuid': 'count'
        })

        if not site_agg.empty:
            sizes_list = []
            for _, r in site_agg.iterrows():
                nurs_val = r['total_fragments_in_nursery_to_date'] if pd.notna(r['total_fragments_in_nursery_to_date']) else 0
                trans_val = r['total_fragments_transplanted_to_date'] if pd.notna(r['total_fragments_transplanted_to_date']) else 0
                sizes_list.append(max(180, min(1300, (nurs_val + trans_val) / 12 + 180)))

            lbl_nurs = t_str('NURSERY_SHORT', lang, custom_strings)
            lbl_trans = t_str('TRANSPLANTED_SHORT', lang, custom_strings)
            lbl_recs = t_str('RECORDS_SHORT', lang, custom_strings)

            def resto_proj_label(r):
                nurs_val = r['total_fragments_in_nursery_to_date'] if pd.notna(r['total_fragments_in_nursery_to_date']) else 0
                trans_val = r['total_fragments_transplanted_to_date'] if pd.notna(r['total_fragments_transplanted_to_date']) else 0
                tot = nurs_val + trans_val
                detail = (
                    f"{lbl_nurs}: {int(nurs_val):,} | {lbl_trans}: {int(trans_val):,}"
                    if tot > 0 else f"{int(r['_uuid'])} {lbl_recs}"
                )
                return f"{clean_label(r[map_group_col], lang=lang)}\n({detail})"

            render_clean_map(
                ax=ax,
                coords_df=site_agg,
                lon_col='longitude',
                lat_col='latitude',
                label_col=map_group_col,
                count_col='_uuid',
                marker_color='#0d9488',
                edge_color='#1e293b',
                label_formatter=resto_proj_label,
                size_series=sizes_list,
                lang=lang,
            )
            legend_elements = [
                Line2D([0], [0], marker='o', color='w', label=t_str('RESTO_SITE_LEGEND', lang, custom_strings),
                       markerfacecolor='#0d9488', markersize=11, markeredgecolor='#1e293b'),
            ]
            ax.legend(handles=legend_elements, loc='lower right', frameon=True, fontsize=9)
        else:
            ax.text(0.5, 0.5, t_str('NO_SITE_COORDS', lang, custom_strings), ha='center', va='center')
            ax.axis('off')
    else:
        ax.text(0.5, 0.5, t_str('NO_RECORDS_FILTERS', lang, custom_strings), ha='center', va='center')
        ax.axis('off')
    plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
    map_p = output_dir / "fig_map.png"
    plt.savefig(map_p, dpi=300, bbox_inches='tight', pad_inches=0)
    plt.close(fig)
    figures['map'] = map_p

    # 2. Cumulative Area Restored Over Time
    fig, ax = plt.subplots(figsize=(8, 4.8))
    series_group_col = 'site_name' if 'site_name' in df_plot.columns else 'project_site'
    if not df_plot.empty and 'dt' in df_plot.columns and 'total_fragments_transplanted_to_date' in df_plot.columns and series_group_col in df_plot.columns:
        valid_df = df_plot.dropna(subset=['dt', 'total_fragments_transplanted_to_date']).sort_values('dt')
        if not valid_df.empty:
            for site in valid_df[series_group_col].dropna().unique():
                sdf = valid_df[valid_df[series_group_col] == site].copy()
                sdf['area_ha'] = (sdf['total_fragments_transplanted_to_date'] / 2) / 1e4
                sdf['area_ha_cum'] = sdf['area_ha'].cummax()
                ax.plot(sdf['dt'], sdf['area_ha_cum'], marker='o', markersize=4, linewidth=2.2, label=clean_label(site, lang=lang))
            ax.set_xlabel(t_str('DATE', lang, custom_strings), fontsize=11)
            ax.set_ylabel(t_str('CUMULATIVE_AREA_YLABEL', lang, custom_strings), fontsize=11)
            ax.grid(True, linestyle='--', alpha=0.4)
            ax.legend(title=t_str('RESTORATION_SITE', lang, custom_strings), frameon=True, fontsize=8.5)
        else:
            ax.text(0.5, 0.5, t_str('NO_TIMESERIES_TRANSPLANT', lang, custom_strings), ha='center', va='center')
    else:
        ax.text(0.5, 0.5, t_str('NO_RECORDS_FILTERS', lang, custom_strings), ha='center', va='center')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()
    area_p = output_dir / "fig_area_restored.png"
    plt.savefig(area_p, dpi=300, bbox_inches='tight')
    plt.close(fig)
    figures['area_restored'] = area_p

    # 3. Field Activity Effort
    fig, axes = plt.subplots(2, 2, figsize=(8.5, 6))
    act_map = [
        ('select_activity/fragmentation', t_str('ACT_FRAGMENTATION', lang, custom_strings), '#0284c7'),
        ('select_activity/transplantation', t_str('ACT_TRANSPLANTATION', lang, custom_strings), '#f43f5e'),
        ('select_activity/monitoring', t_str('ACT_MONITORING', lang, custom_strings), '#0d9488'),
        ('select_activity/cleaning_and_maintaining', t_str('ACT_NURSERY_CLEANING', lang, custom_strings), '#f59e0b')
    ]
    act_group_col = 'site_name' if 'site_name' in df_plot.columns else 'project_site'
    for idx, (col_name, title, bar_col) in enumerate(act_map):
        ax_curr = axes[idx // 2, idx % 2]
        if not df_plot.empty and col_name in df_plot.columns and act_group_col in df_plot.columns:
            act_df = df_plot[pd.to_numeric(df_plot[col_name], errors='coerce') == 1]
            if not act_df.empty:
                counts = act_df.drop_duplicates(subset=['_uuid', act_group_col]).groupby(act_group_col)['_uuid'].count().sort_values(ascending=False)
                labels = [clean_label(x, lang=lang) for x in counts.index]
                bars = ax_curr.bar(labels, counts.values, color=bar_col, edgecolor='#1e293b', width=0.55)
                for b in bars:
                    h = b.get_height()
                    ax_curr.text(b.get_x() + b.get_width()/2, h + max(counts.values)*0.02, f"{int(h)}",
                                 ha='center', va='bottom', fontsize=8.5, fontweight='bold')
                ax_curr.set_title(title, fontsize=10.5, pad=5)
                ax_curr.set_ylabel(t_str('FIELD_DAYS', lang, custom_strings), fontsize=9)
                ax_curr.tick_params(axis='x', rotation=25, labelsize=8)
                ax_curr.grid(axis='y', linestyle='--', alpha=0.35)
                ax_curr.set_ylim(0, max(counts.values) * 1.25 if len(counts) > 0 else 10)
            else:
                ax_curr.text(0.5, 0.5, t_str('ZERO_DAYS', lang, custom_strings), ha='center', va='center')
                ax_curr.set_title(title, fontsize=10.5)
        else:
            ax_curr.text(0.5, 0.5, t_str('NO_RECORDS', lang, custom_strings), ha='center', va='center')
            ax_curr.set_title(title, fontsize=10.5)
        ax_curr.spines['top'].set_visible(False)
        ax_curr.spines['right'].set_visible(False)
    plt.suptitle(t_str('FIELD_OPS_SUPTITLE', lang, custom_strings), fontsize=13, fontweight='bold', y=0.98)
    plt.tight_layout()
    act_p = output_dir / "fig_activities.png"
    plt.savefig(act_p, dpi=300, bbox_inches='tight')
    plt.close(fig)
    figures['activities'] = act_p

    # 4. Cumulative Fragments by Substrate Type
    fig, ax = plt.subplots(figsize=(8, 4.8))
    sub_cols = [
        ('total_fragments_on_reef_stars_to_date', t_str('SUB_REEF_STARS', lang, custom_strings), '#f59e0b'),
        ('total_fragments_on_fence_wires_to_date', t_str('SUB_FENCE_WIRES', lang, custom_strings), '#0284c7'),
        ('total_fragments_on_clips_to_date', t_str('SUB_CORAL_CLIPS', lang, custom_strings), '#0d9488')
    ]
    has_sub = False
    if not df_plot.empty and 'dt' in df_plot.columns:
        valid_time = df_plot.dropna(subset=['dt']).sort_values('dt')
        for cname, label, clr in sub_cols:
            if cname in valid_time.columns:
                series = valid_time.dropna(subset=[cname])
                if not series.empty:
                    has_sub = True
                    cum_max = series[cname].cummax()
                    ax.plot(series['dt'], cum_max, marker='s', markersize=3.5, linewidth=2.2, color=clr, label=label)
    if has_sub:
        ax.set_xlabel(t_str('DATE', lang, custom_strings), fontsize=11)
        ax.set_ylabel(t_str('OUTPLANTED_FRAGMENTS', lang, custom_strings), fontsize=11)
        ax.grid(True, linestyle='--', alpha=0.4)
        ax.legend(title=t_str('SUBSTRATE_TYPE', lang, custom_strings), frameon=True, fontsize=9)
    else:
        ax.text(0.5, 0.5, t_str('NO_SUBSTRATE_COUNTS', lang, custom_strings), ha='center', va='center')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()
    sub_p = output_dir / "fig_substrate.png"
    plt.savefig(sub_p, dpi=300, bbox_inches='tight')
    plt.close(fig)
    figures['substrate'] = sub_p

    # 5. Session Outplanting Output
    fig, ax = plt.subplots(figsize=(8, 4.8))
    sess_group_col = 'site_name' if 'site_name' in df_plot.columns else 'project_site'
    if not df_plot.empty and 'dt' in df_plot.columns and 'total_number_of_fragments_transplanted' in df_plot.columns and sess_group_col in df_plot.columns:
        valid_sess = df_plot.dropna(subset=['dt', 'total_number_of_fragments_transplanted']).copy()
        if not valid_sess.empty:
            valid_sess['period'] = valid_sess['dt'].dt.to_period('M')
            sess_agg = valid_sess.groupby(['period', sess_group_col])['total_number_of_fragments_transplanted'].sum().unstack(fill_value=0)
            sess_agg.columns = [clean_label(c, lang=lang) for c in sess_agg.columns]
            colors = plt.cm.Set2(np.linspace(0, 1, max(1, len(sess_agg.columns))))
            sess_agg.plot(kind='bar', stacked=True, ax=ax, color=colors, width=0.75, edgecolor='#334155', linewidth=0.5)
            labels = [p.strftime('%b %Y') for p in sess_agg.index]
            ax.set_xticklabels(labels, rotation=45, ha='right', fontsize=9)
            ax.set_xlabel(t_str('MONITORING_PERIOD', lang, custom_strings), fontsize=11)
            ax.set_ylabel(t_str('FRAGMENTS_OUTPLANTED', lang, custom_strings), fontsize=11)
            ax.legend(title=t_str('RESTORATION_SITE', lang, custom_strings), frameon=True, fontsize=8.5)
            ax.grid(axis='y', linestyle='--', alpha=0.4)
        else:
            ax.text(0.5, 0.5, t_str('NO_SESSION_OUTPLANTING', lang, custom_strings), ha='center', va='center')
    else:
        ax.text(0.5, 0.5, t_str('NO_RECORDS_FILTERS', lang, custom_strings), ha='center', va='center')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()
    sess_p = output_dir / "fig_session_transplanted.png"
    plt.savefig(sess_p, dpi=300, bbox_inches='tight')
    plt.close(fig)
    figures['session_transplanted'] = sess_p

    # 6. Coral Nursery Stock & Table Capacity
    fig, ax = plt.subplots(figsize=(8, 4.8))
    if not df_plot.empty and 'site_name' in df_plot.columns and 'total_fragments_in_nursery_to_date' in df_plot.columns:
        nursery_df = df_plot[df_plot['site_type'] == 'nursery'] if 'site_type' in df_plot.columns else df_plot
        if not nursery_df.empty:
            nurs_agg = nursery_df.groupby('site_name')['total_fragments_in_nursery_to_date'].max().dropna()
            nurs_agg = nurs_agg[nurs_agg > 0].sort_values(ascending=True)
            if not nurs_agg.empty:
                y_labels = [clean_label(x, lang=lang) for x in nurs_agg.index]
                bars = ax.barh(y_labels, nurs_agg.values, color='#0d9488', edgecolor='#115e59', height=0.55)
                for b in bars:
                    w = b.get_width()
                    ax.text(w + max(nurs_agg.values)*0.015, b.get_y() + b.get_height()/2, f"{int(w):,}",
                            va='center', fontsize=10, fontweight='bold', color='#1e293b')
                ax.set_xlabel(t_str('ACTIVE_FRAGMENTS_NURSERY', lang, custom_strings), fontsize=11)
                ax.grid(axis='x', linestyle='--', alpha=0.4)
                ax.set_xlim(0, max(nurs_agg.values) * 1.25)
            else:
                ax.text(0.5, 0.5, t_str('NURSERY_NOT_REPORTED', lang, custom_strings), ha='center', va='center')
        else:
            ax.text(0.5, 0.5, t_str('NO_NURSERY_RECORDS', lang, custom_strings), ha='center', va='center')
    else:
        ax.text(0.5, 0.5, t_str('NO_RECORDS_FILTERS', lang, custom_strings), ha='center', va='center')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()
    nurs_p = output_dir / "fig_nursery_stock.png"
    plt.savefig(nurs_p, dpi=300, bbox_inches='tight')
    plt.close(fig)
    figures['nursery_stock'] = nurs_p

    return figures


# ==============================================================================
# Typst Template Engine
# ==============================================================================
PROJECT_ROOT = Path(__file__).resolve().parent if '__file__' in globals() else Path.cwd()
TEMPLATES_DIR = PROJECT_ROOT / "templates"


def load_and_fill_template(template_candidates: list, replacements: Dict[str, str]) -> str:
    """Loads a Typst template file from TEMPLATES_DIR and populates placeholders."""
    target_path = None
    for name in template_candidates:
        p = TEMPLATES_DIR / name
        if p.exists():
            target_path = p
            break

    if target_path is None:
        raise FileNotFoundError(
            f"Typst template not found in {TEMPLATES_DIR}. Looked for: {template_candidates}. "
            "Please ensure template files exist in the 'templates/' subfolder."
        )

    content = target_path.read_text(encoding='utf-8')
    for key, val in replacements.items():
        content = content.replace(f"/*{{{{{key}}}}}*/", str(val))
        content = content.replace(f"{{{{{key}}}}}", str(val))

    return content


def _base_template_replacements(
    lang: str,
    logo_filename: str,
    custom_strings: Optional[Dict[str, str]] = None,
) -> Dict[str, str]:
    """Builds escaped Typst placeholder variables for all localized text labels."""
    i18n_dict = get_i18n(lang, custom_strings)
    replacements = {k: typst_escape(v) for k, v in i18n_dict.items()}
    replacements['LANG'] = normalize_lang(lang)
    replacements['LOGO_FILENAME'] = logo_filename
    replacements['GENERATED_TIME'] = datetime.now().strftime("%Y-%m-%d %H:%M")
    return replacements


def build_bony_fishes_typst(
    df: pd.DataFrame,
    figures: Dict[str, Path],
    metadata: Dict[str, Any],
    logo_filename: str,
    lang: str = "en",
    custom_strings: Optional[Dict[str, str]] = None,
) -> str:
    """Builds complete Typst markup for the Bony Fishes A0 poster."""
    norm_lang = normalize_lang(lang)
    total_catch = df['weight_catch'].sum() if 'weight_catch' in df.columns else 0.0
    num_records = len(df)
    avg_catch = df['weight_catch'].mean() if ('weight_catch' in df.columns and num_records > 0) else 0.0

    start_date = metadata.get('start_date') or t_str('ALL_AVAILABLE_DATES', norm_lang, custom_strings)
    end_date = metadata.get('end_date') or t_str('LATEST_RECORDS', norm_lang, custom_strings)
    selected_location = metadata.get('selected_location') or t_str('ALL_SITES_MARKETS', norm_lang, custom_strings)

    replacements = _base_template_replacements(norm_lang, logo_filename, custom_strings)
    replacements.update({
        'START_DATE': typst_escape(str(start_date)),
        'END_DATE': typst_escape(str(end_date)),
        'SELECTED_LOCATION': typst_escape(clean_label(selected_location, lang=norm_lang)),
        'TOTAL_CATCH': f"{total_catch:,.1f} kg",
        'NUM_RECORDS': f"{num_records:,}",
        'AVG_CATCH': f"{avg_catch:,.2f} kg",
    })

    # Supports language-specific templates first (e.g., catch_template_sw.typ) with fallback to catch_template.typ
    candidates = [f"catch_template_{norm_lang}.typ", "catch_template.typ"]
    return load_and_fill_template(candidates, replacements)


def build_sharks_rays_typst(
    df: pd.DataFrame,
    figures: Dict[str, Path],
    metadata: Dict[str, Any],
    logo_filename: str,
    lang: str = "en",
    custom_strings: Optional[Dict[str, str]] = None,
) -> str:
    """Builds complete Typst markup for the Sharks & Rays A0 poster."""
    norm_lang = normalize_lang(lang)
    num_records = len(df)
    num_species = len(df['Scientific_name'].dropna().unique()) if 'Scientific_name' in df.columns else 0
    total_weight = df['weight'].sum() if 'weight' in df.columns else 0.0

    threat_pct = 0.0
    threat_count = 0
    if 'Scientific_name' in df.columns:
        merged = pd.merge(df, DF_IUCN, on='Scientific_name', how='left')
        threat_mask = merged['Red_List_Status'].isin(['CR', 'EN', 'VU'])
        threat_count = int(threat_mask.sum())
        threat_pct = (threat_count / max(1, num_records)) * 100

    default_loc = t_str('ALL_SITES_MARKETS', norm_lang, custom_strings)
    start_date = metadata.get('start_date') or t_str('ALL_AVAILABLE_DATES', norm_lang, custom_strings)
    end_date = metadata.get('end_date') or t_str('LATEST_RECORDS', norm_lang, custom_strings)
    selected_location = metadata.get('selected_location') or default_loc
    if isinstance(selected_location, (list, tuple)):
        selected_location = ", ".join(clean_label(x, lang=norm_lang) for x in selected_location) if selected_location else default_loc
    else:
        selected_location = clean_label(selected_location, lang=norm_lang)

    replacements = _base_template_replacements(norm_lang, logo_filename, custom_strings)
    replacements.update({
        'START_DATE': typst_escape(str(start_date)),
        'END_DATE': typst_escape(str(end_date)),
        'SELECTED_LOCATION': typst_escape(str(selected_location)),
        'NUM_RECORDS': f"{num_records:,}",
        'NUM_SPECIES': f"{num_species}",
        'TOTAL_WEIGHT': f"{total_weight:,.1f} kg",
        'THREAT_PCT': f"{threat_pct:.1f}%",
        'THREAT_COUNT': f"{threat_count:,}",
    })

    candidates = [f"elasmobranchs_template_{norm_lang}.typ", "elasmobranchs_template.typ"]
    return load_and_fill_template(candidates, replacements)


def build_restoration_typst(
    df: pd.DataFrame,
    figures: Dict[str, Path],
    metadata: Dict[str, Any],
    logo_filename: str,
    lang: str = "en",
    custom_strings: Optional[Dict[str, str]] = None,
) -> str:
    """Builds complete Typst markup for the Coral Reef Restoration A0 poster."""
    norm_lang = normalize_lang(lang)
    df_clean = df[df['test'] != 'yes'].copy() if 'test' in df.columns else df.copy()

    total_transplanted = 0
    total_reefstars = 0
    total_nursery_tables = 0
    total_area_ha = 0.0

    if not df_clean.empty and 'site_name' in df_clean.columns:
        if 'total_fragments_transplanted_to_date' in df_clean.columns:
            total_transplanted = int(np.nansum(df_clean.groupby('site_name')['total_fragments_transplanted_to_date'].apply(lambda x: pd.to_numeric(x, errors='coerce').max())))
        if 'total_reef_starts_deployed_to_date' in df_clean.columns:
            total_reefstars = int(np.nansum(df_clean.groupby('site_name')['total_reef_starts_deployed_to_date'].apply(lambda x: pd.to_numeric(x, errors='coerce').max())))
        if 'total_tables_in_nursery_to_date' in df_clean.columns:
            total_nursery_tables = int(np.nansum(df_clean.groupby('site_name')['total_tables_in_nursery_to_date'].apply(lambda x: pd.to_numeric(x, errors='coerce').max())))
        total_area_ha = (total_transplanted / 2) / 1e4

    default_loc = t_str('ALL_RESTORATION_SITES', norm_lang, custom_strings)
    start_date = metadata.get('start_date') or t_str('ALL_AVAILABLE_DATES', norm_lang, custom_strings)
    end_date = metadata.get('end_date') or t_str('LATEST_RECORDS', norm_lang, custom_strings)
    selected_location = metadata.get('selected_location') or default_loc
    if isinstance(selected_location, (list, tuple)):
        selected_location = ", ".join(clean_label(x, lang=norm_lang) for x in selected_location) if selected_location else default_loc
    else:
        selected_location = clean_label(selected_location, lang=norm_lang)

    site_table_rows = []
    recs_lbl = t_str('RECORDS_SHORT', norm_lang, custom_strings)
    if not df_clean.empty and 'site_name' in df_clean.columns:
        agg_dict = {
            'total_fragments_in_nursery_to_date': lambda x: pd.to_numeric(x, errors='coerce').max(),
            'total_fragments_transplanted_to_date': lambda x: pd.to_numeric(x, errors='coerce').max(),
            '_uuid': 'count'
        }
        if 'site_type' in df_clean.columns:
            agg_dict['site_type'] = 'first'

        site_grp = df_clean.groupby('site_name', as_index=False).agg(agg_dict)
        for _, row in site_grp.iterrows():
            raw_name = str(row['site_name'])
            s_name = typst_escape(clean_label(raw_name, lang=norm_lang))
            raw_type = row.get('site_type')
            if pd.isna(raw_type) or not str(raw_type).strip():
                raw_type = 'nursery' if 'nursery' in raw_name.lower() else 'transplanting'
            s_type = typst_escape(clean_label(raw_type, lang=norm_lang))

            if str(raw_type).lower() == 'transplanting' and pd.notna(row['total_fragments_transplanted_to_date']):
                s_frags = f"{int(row['total_fragments_transplanted_to_date']):,}"
            elif pd.notna(row['total_fragments_in_nursery_to_date']):
                s_frags = f"{int(row['total_fragments_in_nursery_to_date']):,}"
            else:
                s_frags = f"{int(row['_uuid']):,} {recs_lbl}"
            site_table_rows.append(f"        [{s_name}], [{s_type}], [{s_frags}],")

    all_sites_lbl = typst_escape(t_str('ALL_SITES', norm_lang, custom_strings))
    resto_lbl = typst_escape(t_str('RESTORATION_LABEL', norm_lang, custom_strings))
    site_table_markup = "\n".join(site_table_rows) if site_table_rows else f"        [{all_sites_lbl}], [{resto_lbl}], [{total_transplanted:,}],"

    replacements = _base_template_replacements(norm_lang, logo_filename, custom_strings)
    replacements.update({
        'START_DATE': typst_escape(str(start_date)),
        'END_DATE': typst_escape(str(end_date)),
        'SELECTED_LOCATION': typst_escape(str(selected_location)),
        'TOTAL_TRANSPLANTED': f"{total_transplanted:,}",
        'RESTORED_AREA_HA': f"{total_area_ha:,.2f} ha",
        'TOTAL_REEFSTARS': f"{total_reefstars:,}",
        'TOTAL_NURSERY_TABLES': f"{total_nursery_tables:,}",
        'SITE_TABLE_ROWS': site_table_markup,
    })

    candidates = [f"restoration_template_{norm_lang}.typ", "restoration_template.typ"]
    return load_and_fill_template(candidates, replacements)


# ==============================================================================
# Master Generator Function (Single Language & Bilingual Batch)
# ==============================================================================
def generate_poster(
    df: pd.DataFrame,
    report_type: str = "bony_fishes",
    metadata: Optional[Dict[str, Any]] = None,
    output_dir: Optional[Path] = None,
    keep_temp: bool = False,
    lang: str = "en",
    custom_strings: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Main entry point for generating a single-language ('en' or 'sw') A0 poster."""
    if metadata is None:
        metadata = {}

    norm_lang = normalize_lang(lang or metadata.get("lang", "en"))
    merged_custom = dict(metadata.get("custom_strings", {}))
    if custom_strings:
        merged_custom.update(custom_strings)

    if output_dir is None:
        base_dir = Path(__file__).resolve().parent if '__file__' in globals() else Path.cwd()
        work_dir = base_dir / "posters" / report_type
    else:
        work_dir = Path(output_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    figures_dir = work_dir / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)

    logo_filename = "wcs_logo.png"
    target_logo = figures_dir / logo_filename

    base_script_dir = Path(__file__).resolve().parent if '__file__' in globals() else Path.cwd()
    candidate_logos = [
        base_script_dir / "img" / "WCS-logo_only.png",
        base_script_dir / "img" / "WCS-logo.png",
        base_script_dir / "img" / "WCS-logo_white.png",
    ]
    logo_copied = False
    for cand in candidate_logos:
        if cand.exists():
            shutil.copy(cand, target_logo)
            logo_copied = True
            break

    if not logo_copied:
        fig, ax = plt.subplots(figsize=(2, 2))
        ax.text(0.5, 0.5, "WCS", fontsize=30, ha='center', va='center', fontweight='bold', color='#0284c7')
        ax.axis('off')
        plt.savefig(target_logo, bbox_inches='tight', transparent=True)
        plt.close(fig)

    if report_type == "sharks_rays" or "shark" in report_type.lower():
        figures = plot_sharks_rays_figures(df, figures_dir, lang=norm_lang, custom_strings=merged_custom)
        typst_markup = build_sharks_rays_typst(df, figures, metadata, logo_filename, lang=norm_lang, custom_strings=merged_custom)
        base_prefix = "sharks_rays_poster"
    elif report_type == "restoration" or "resto" in report_type.lower():
        figures = plot_restoration_figures(df, figures_dir, lang=norm_lang, custom_strings=merged_custom)
        typst_markup = build_restoration_typst(df, figures, metadata, logo_filename, lang=norm_lang, custom_strings=merged_custom)
        base_prefix = "restoration_poster"
    else:
        figures = plot_bony_fishes_figures(df, figures_dir, lang=norm_lang, custom_strings=merged_custom)
        typst_markup = build_bony_fishes_typst(df, figures, metadata, logo_filename, lang=norm_lang, custom_strings=merged_custom)
        base_prefix = "bony_fishes_poster"

    prefix = base_prefix
    typ_path = work_dir / f"{prefix}.typ"
    typ_path.write_text(typst_markup, encoding='utf-8')

    master_tpl = TEMPLATES_DIR / f"master_template_{norm_lang}.typ"
    if not master_tpl.exists():
        master_tpl = TEMPLATES_DIR / "master_template.typ"
    if not master_tpl.exists():
        master_tpl = work_dir.parent.parent / "templates" / "master_template.typ"

    master_dst = work_dir / "master_template.typ"
    if master_tpl.exists():
        shutil.copy2(master_tpl, master_dst)
    else:
        raise FileNotFoundError(f"Could not find master_template.typ in {TEMPLATES_DIR}")

    zip_path = work_dir / f"{prefix}_bundle.zip"
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        zipf.write(typ_path, arcname=typ_path.name)
        zipf.write(master_dst, arcname="master_template.typ")
        for fig_file in figures_dir.glob("*.png"):
            zipf.write(fig_file, arcname=f"figures/{fig_file.name}")

    zip_bytes = zip_path.read_bytes()

    pdf_path = work_dir / f"{prefix}.pdf"
    typst_available, typst_info = check_typst_available()

    result = {
        'success': False,
        'lang': norm_lang,
        'pdf_path': None,
        'pdf_bytes': None,
        'typ_path': typ_path,
        'figures_dir': figures_dir,
        'zip_path': zip_path,
        'zip_bytes': zip_bytes,
        'message': '',
        'typst_available': typst_available,
        'work_dir': work_dir
    }

    if typst_available:
        success, error_msg = compile_typst(typ_path, pdf_path)
        if success and pdf_path.exists():
            result['success'] = True
            result['pdf_path'] = pdf_path
            result['pdf_bytes'] = pdf_path.read_bytes()
            result['message'] = f"[{norm_lang.upper()}] Report Successfully Generated ({pdf_path.stat().st_size / 1024 / 1024:.2f} MB)"
        else:
            result['message'] = f"[{norm_lang.upper()}] Typst compilation error: {error_msg}"
    else:
        result['message'] = (
            f"[{norm_lang.upper()}] Typst compiler not found on system. Generated Typst markup and figures bundle (.zip). "
            "Install Typst via `brew install typst` or `pip install typst` to enable direct PDF compilation."
        )

    return result


def generate_bilingual_posters(
    df: pd.DataFrame,
    report_type: str = "bony_fishes",
    metadata: Optional[Dict[str, Any]] = None,
    output_dir: Optional[Path] = None,
    languages: Tuple[str, ...] = ("en", "sw"),
    custom_strings_by_lang: Optional[Dict[str, Dict[str, str]]] = None,
    keep_temp: bool = False,
) -> Dict[str, Dict[str, Any]]:
    """
    Generates posters sequentially for each requested language in the same output
    directory and filename so relative template paths remain consistent.
    """
    results: Dict[str, Dict[str, Any]] = {}
    base_out = Path(output_dir) if output_dir is not None else (
        (Path(__file__).resolve().parent if '__file__' in globals() else Path.cwd()) / "posters" / report_type
    )

    for raw_lang in languages:
        norm_lang = normalize_lang(raw_lang)
        lang_custom = (custom_strings_by_lang or {}).get(norm_lang)
        results[norm_lang] = generate_poster(
            df=df,
            report_type=report_type,
            metadata=metadata,
            output_dir=base_out,
            keep_temp=keep_temp,
            lang=norm_lang,
            custom_strings=lang_custom,
        )
    return results


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Generate A0 scientific posters in English and/or Kiswahili using Typst.")
    parser.add_argument("--type", choices=["bony_fishes", "sharks_rays", "restoration"], default="bony_fishes", help="Report type")
    parser.add_argument("--csv", type=str, required=True, help="Path to input CSV file")
    parser.add_argument("--output-dir", type=str, default="./poster_output", help="Output directory")
    parser.add_argument("--lang", choices=["en", "sw", "both"], default="en", help="Language to generate: 'en', 'sw', or 'both'")

    args = parser.parse_args()

    df_data = pd.read_csv(args.csv, low_memory=False)
    if args.type == "restoration" and 'test' in df_data.columns:
        df_data = df_data[df_data['test'] != 'yes']

    out_dir = Path(args.output_dir)

    if args.lang == "both":
        batch = generate_bilingual_posters(
            df=df_data,
            report_type=args.type,
            output_dir=out_dir,
            languages=("en", "sw"),
        )
        for lang_code, res in batch.items():
            print(res['message'])
            if res['pdf_path']:
                print(f"PDF Output ({lang_code}): {res['pdf_path']}")
    else:
        result = generate_poster(
            df=df_data,
            report_type=args.type,
            output_dir=out_dir,
            lang=args.lang,
        )
        print(result['message'])
        if result['pdf_path']:
            print(f"PDF Output ({args.lang}): {result['pdf_path']}")
