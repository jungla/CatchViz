"""
fishualize.py — Standalone, zero-install fish color palettes and Matplotlib colormaps.

Drop this single file into any project folder (e.g., on a Render server) and import it directly:
    from fishualize import fish, fish_cmap, fish_palettes, register_colormaps

Contains all 175 species palettes extracted from fishcolors.csv.
Requires only `numpy` and `matplotlib`.
"""

from typing import Dict, List, Optional, Union
import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgba, to_hex

# ---------------------------------------------------------------------------
# All 175 Fish Species Color Palettes
# ---------------------------------------------------------------------------
FISH_COLORS: Dict[str, List[str]] = {
    "Acanthisthius_brasilianus": [
        "#527E87",
        "#B88244",
        "#B8B69E",
        "#B48F2C",
        "#A37903"
    ],
    "Acanthostracion_polygonius": [
        "#0F1926",
        "#025940",
        "#02734A",
        "#038C33",
        "#03A62C"
    ],
    "Acanthostracion_polygonius_y": [
        "#491212",
        "#F27127",
        "#F24C27",
        "#BF281B",
        "#CE471C"
    ],
    "Acanthurus_chirurgus": [
        "#00010D",
        "#032CA6",
        "#034AA6",
        "#035AA6",
        "#93ABBF"
    ],
    "Acanthurus_coeruleus": [
        "#0476D9",
        "#01260E",
        "#618C03",
        "#BFB304",
        "#A68B03"
    ],
    "Acanthurus_leucosternon": [
        "#071140",
        "#0e34b2",
        "#207cf5",
        "#9ec8ff",
        "#fbfb53"
    ],
    "Acanthurus_olivaceus": [
        "#fdc718",
        "#3e938b",
        "#1d373a",
        "#1942cd",
        "#73d8fe"
    ],
    "Acanthurus_sohal": [
        "#E96C0C",
        "#CDEE40",
        "#8BD4F7",
        "#1927DD",
        "#0D0006"
    ],
    "Acanthurus_triostegus": [
        "#110F0E",
        "#673821",
        "#BD9931",
        "#EEE436",
        "#E9E9DC"
    ],
    "Alosa_fallax": [
        "#7992a6",
        "#C0D1CE",
        "#BCB584",
        "#70684D",
        "#383733"
    ],
    "Aluterus_scriptus": [
        "#011C40",
        "#035AA6",
        "#05AFF2",
        "#05C7F2",
        "#05DBF2"
    ],
    "Anchoviella_lepidentostole": [
        "#8A7036",
        "#937366",
        "#CE9B89",
        "#A7988D",
        "#E7E9E4"
    ],
    "Anisotremus_virginicus": [
        "#0487D9",
        "#BFA004",
        "#A6681C",
        "#3B3217",
        "#553A19"
    ],
    "Antennarius_commerson": [
        "#26677f",
        "#635c72",
        "#89374f",
        "#c46f3e",
        "#b79e4b"
    ],
    "Antennarius_multiocellatus": [
        "#420a01",
        "#854007",
        "#c39328",
        "#dbc51c",
        "#f3f33a"
    ],
    "Atherinella_brasiliensis": [
        "#677381",
        "#917249",
        "#B1A5A0",
        "#BFB4AC",
        "#E7E2DA"
    ],
    "Aulostomus_chinensis": [
        "#6A150E",
        "#DB8165",
        "#F1E201",
        "#747B4E",
        "#0A0203"
    ],
    "Balistapus_undulatus": [
        "#E27B0C",
        "#FED105",
        "#6CA167",
        "#145A76",
        "#1E1719"
    ],
    "Balistes_vetula": [
        "#0086DA",
        "#0468BF",
        "#009BEC",
        "#A29641",
        "#9E8430"
    ],
    "Balistoides_conspicillum": [
        "#CE9E01",
        "#F0EB00",
        "#93AC38",
        "#5CA0B4",
        "#06101B"
    ],
    "Barbus_barbus": [
        "#6B472C",
        "#8D4F20",
        "#CA925B",
        "#CFC99F",
        "#89aac6"
    ],
    "Bodianus_pulchellus": [
        "#de0502",
        "#d44d78",
        "#c190b2",
        "#78bbdc",
        "#fdf50a"
    ],
    "Bodianus_rufus": [
        "#fcdd23",
        "#f8b100",
        "#ca697c",
        "#ab74cf",
        "#48439b"
    ],
    "Bryaninops_natans": [
        "#ea3df6",
        "#dd2f24",
        "#d6822f",
        "#f9d449",
        "#dcdbea"
    ],
    "Callanthias_australis": [
        "#DD75D3",
        "#E16305",
        "#F2CB05",
        "#719F47",
        "#7E8CF3"
    ],
    "Cantherhines_macrocerus": [
        "#F3F0FA",
        "#FFF1E0",
        "#F2935C",
        "#F27141",
        "#BF604B"
    ],
    "Centropyge_loricula": [
        "#8F1D1E",
        "#EA3228",
        "#FFC737",
        "#3E52A1",
        "#000000"
    ],
    "Cephalopholis_argus": [
        "#105fe8",
        "#0de6fe",
        "#efd289",
        "#70601e",
        "#041a2c"
    ],
    "Cephalopholis_fulva": [
        "#CE803F",
        "#EDC695",
        "#FFCF9A",
        "#B15A00",
        "#ED9256"
    ],
    "Cetengraulis_edentulus": [
        "#806607",
        "#807A50",
        "#5C6560",
        "#9BA59D",
        "#A6AEA6"
    ],
    "Chaetodon_ephippium": [
        "#010101",
        "#6daabd",
        "#caecb3",
        "#f3cb04",
        "#e28027"
    ],
    "Chaetodon_larvatus": [
        "#010310",
        "#3886c4",
        "#d0d8da",
        "#fef99a",
        "#e0700a"
    ],
    "Chaetodon_pelewensis": [
        "#E2B000",
        "#F7F656",
        "#2449A2",
        "#809098",
        "#0D1115"
    ],
    "Chaetodon_sedentarius": [
        "#655A5A",
        "#BFB304",
        "#DBC470",
        "#E4D6C0",
        "#F8E5D7"
    ],
    "Chaetodontoplus_conspicillatus": [
        "#01040e",
        "#65aff3",
        "#5e9a9c",
        "#f8cd50",
        "#80784a"
    ],
    "Chlorurus_microrhinos": [
        "#623dbf",
        "#1664ff",
        "#0ee6f9",
        "#14b8ce",
        "#14aa62"
    ],
    "Chlorurus_spilurus": [
        "#a790db",
        "#4a79bc",
        "#00a5ff",
        "#04eab8",
        "#d8d643"
    ],
    "Chormis_multilineata": [
        "#DEB06C",
        "#9C6F00",
        "#F2B705",
        "#D29300",
        "#8C4E03"
    ],
    "Chromis_vanderbilti": [
        "#0d132a",
        "#1f2b98",
        "#808ffc",
        "#eee115",
        "#d69209"
    ],
    "Cirrhilabrus_solorensis": [
        "#214dbe",
        "#2fd2f6",
        "#00f293",
        "#fef500",
        "#ff7657"
    ],
    "Cirrhilabrus_tonozukai": [
        "#754ab3",
        "#0627b3",
        "#fdc300",
        "#be245b",
        "#e841bd"
    ],
    "Clepticus_brasiliensis": [
        "#A6036D",
        "#D9A404",
        "#BF6B04",
        "#A62103",
        "#A07DAF"
    ],
    "Clepticus_parrae": [
        "#e28928",
        "#c464aa",
        "#7c43a9",
        "#001847",
        "#0646cf"
    ],
    "Coris_gaimard": [
        "#006bff",
        "#00957e",
        "#d0e005",
        "#fd873e",
        "#7c6d46"
    ],
    "Coryphaena_hippurus": [
        "#003c74",
        "#4a88f8",
        "#02b6a3",
        "#9dce03",
        "#f1e700"
    ],
    "Ctenochaetus_strigosus": [
        "#FEFB51",
        "#EFA904",
        "#8F6D67",
        "#644C71",
        "#20A6F8"
    ],
    "Dermatolepis_inermis": [
        "#853709",
        "#542110",
        "#F2B705",
        "#F29F05",
        "#BF5B04"
    ],
    "Elacatinus_figaro": [
        "#1C1C1B",
        "#FFEB08",
        "#F2CB05",
        "#F2B705",
        "#AEB021"
    ],
    "Elagatis_bipinnulata": [
        "#1a91eb",
        "#144c69",
        "#07868c",
        "#49a85f",
        "#81e74a"
    ],
    "Epibulus_insidiator": [
        "#0e1823",
        "#9ab8ce",
        "#669638",
        "#d8a828",
        "#f15e22"
    ],
    "Epinephelus_fasciatus": [
        "#e5d8d6",
        "#ca8c9f",
        "#7d292b",
        "#d7443f",
        "#efaf30"
    ],
    "Epinephelus_lanceolatus": [
        "#2a3f6e",
        "#3e92e0",
        "#c0ced1",
        "#fcd34b",
        "#f79409"
    ],
    "Epinephelus_marginatus": [
        "#7D8556",
        "#784849",
        "#553748",
        "#C1892D",
        "#95C0A1"
    ],
    "Epinephelus_striatus": [
        "#543329",
        "#7e321d",
        "#b4362a",
        "#da5a5a",
        "#dcc1ae"
    ],
    "Esox_lucius": [
        "#E1E2DD",
        "#C6C7B6",
        "#BBA88A",
        "#935933",
        "#5C2C18"
    ],
    "Etheostoma_barrenense": [
        "#89dce5",
        "#4f9e5c",
        "#e5d898",
        "#ba511c",
        "#59130a"
    ],
    "Etheostoma_spectabile": [
        "#cc3d24",
        "#f3c558",
        "#6dae90",
        "#30b4cc",
        "#004f7a"
    ],
    "Exallias_brevis": [
        "#3D1614",
        "#861705",
        "#C02909",
        "#AB6B64",
        "#BAE3E4"
    ],
    "Forcipiger_longirostris": [
        "#e3b01d",
        "#fefb29",
        "#bbd84e",
        "#afe8fc",
        "#696c8f"
    ],
    "Gadus_morhua": [
        "#5D784C",
        "#ADDAB3",
        "#778E3F",
        "#B1F0EE",
        "#6E927D"
    ],
    "Ginglymostoma_cirratum": [
        "#D9C5BD",
        "#67939A",
        "#A59D83",
        "#AAAEA1",
        "#949D9B"
    ],
    "Gomphosus_varius": [
        "#6d62af",
        "#163885",
        "#41deff",
        "#a9fc21",
        "#107e68"
    ],
    "Gramma_brasiliensis": [
        "#D94AB3",
        "#8404D9",
        "#6503A6",
        "#F27405",
        "#0D0D0D"
    ],
    "Gramma_loreto": [
        "#020122",
        "#492ad7",
        "#a511df",
        "#e3386a",
        "#f0bf0b"
    ],
    "Gymnothorax_funebris": [
        "#5C732C",
        "#B4B611",
        "#43603C",
        "#809D5B",
        "#99A11F"
    ],
    "Haemulon_squamipinna": [
        "#E5BD00",
        "#BFA004",
        "#7E9FB2",
        "#97A8AD",
        "#E1D100"
    ],
    "Halichoeres_bivittatus": [
        "#a2bf64",
        "#7ed7da",
        "#3e8ca5",
        "#c19aa1",
        "#c77344"
    ],
    "Halichoeres_brasiliensis": [
        "#056CF2",
        "#0583F2",
        "#05AFF2",
        "#05C7F2",
        "#05DBF2"
    ],
    "Halichoeres_dimidiatus": [
        "#325CD9",
        "#0476D9",
        "#F2B705",
        "#F29F05",
        "#3344A3"
    ],
    "Halichoeres_garnoti": [
        "#d29b02",
        "#faee09",
        "#8fae22",
        "#2f83a8",
        "#1a1c2b"
    ],
    "Halichoeres_radiatus": [
        "#f1cecc",
        "#f4a647",
        "#65d1b2",
        "#4e8672",
        "#5b4a4c"
    ],
    "Hamulon_plumieri": [
        "#63BBF2",
        "#4997F0",
        "#5E5B04",
        "#A66D03",
        "#8C5D23"
    ],
    "Harengula_jaguana": [
        "#7995c1",
        "#7b8c95",
        "#a7b8a6",
        "#f0ebe7",
        "#fac2af"
    ],
    "Hemitaurichthys_polylepis": [
        "#574A3C",
        "#835813",
        "#BE8B00",
        "#FFE514",
        "#C6D4D9"
    ],
    "Heretopriacanthus_cruentatus": [
        "#D6352B",
        "#6E201B",
        "#BF3A2A",
        "#FF6244",
        "#F24C3D"
    ],
    "Hexagrammos_lagocephalus": [
        "#3E271D",
        "#A45019",
        "#FE2A02",
        "#D5AE06",
        "#637613"
    ],
    "Hippocampus_reidi": [
        "#F2CB05",
        "#F2B705",
        "#D98E04",
        "#D57326",
        "#8C310F"
    ],
    "Histiophryne_psychedelica": [
        "#80cce1",
        "#9da376",
        "#9f7707",
        "#764409",
        "#6a0a09"
    ],
    "Holacanthus_ciliaris": [
        "#d6930e",
        "#d6d206",
        "#7ea310",
        "#5aaaf9",
        "#2436b0"
    ],
    "Holocentrus_adscensionis": [
        "#BF961B",
        "#A67417",
        "#F19564",
        "#F2784B",
        "#D94B2B"
    ],
    "Hypleurochilus_fissicornis": [
        "#F29F05",
        "#ECEAD9",
        "#CAB6A2",
        "#BF712C",
        "#817158"
    ],
    "Hypoplectrus_puella": [
        "#2e9fe6",
        "#00ebf0",
        "#e2dd4d",
        "#e8a302",
        "#50331c"
    ],
    "Hypsoblennius_invemar": [
        "#30618C",
        "#21355D",
        "#229BAE",
        "#E3E2C3",
        "#D65638"
    ],
    "Hypsypops_rubicundus": [
        "#0c59fe",
        "#15e0fa",
        "#fec700",
        "#fb7200",
        "#fc0f00"
    ],
    "Koumansetta_rainfordi": [
        "#db3d06",
        "#fcd723",
        "#8eb035",
        "#7db3e2",
        "#3d3e52"
    ],
    "Labrisomus_cricota": [
        "#764743",
        "#2F3033",
        "#BC846C",
        "#F2785C",
        "#8C423B"
    ],
    "Labrisomus_nuchipinnis": [
        "#8C8303",
        "#F2B705",
        "#D96704",
        "#592B02",
        "#F24405"
    ],
    "Lampris_guttatus": [
        "#13317d",
        "#7ea7d3",
        "#85d3c3",
        "#d99279",
        "#f75107"
    ],
    "Lepomis_megalotis": [
        "#56c0bf",
        "#8ee5b0",
        "#f6d25c",
        "#d5752d",
        "#5e1a0a"
    ],
    "Lile_piquitinga": [
        "#857C3C",
        "#7C7056",
        "#595741",
        "#373C38",
        "#CAD9D6"
    ],
    "Lutjanus_jocu": [
        "#CBB1B9",
        "#E3AE8E",
        "#BECCD9",
        "#C89F6D",
        "#BF7E04"
    ],
    "Lutjanus_sebae": [
        "#e5e9ea",
        "#a2bac5",
        "#ce3d21",
        "#992216",
        "#490d07"
    ],
    "Lycengraulis_grossidens": [
        "#C29315",
        "#B4945C",
        "#D3D1CF",
        "#D7EDF1",
        "#EDF9F9"
    ],
    "Melichthys_vidua": [
        "#142E2B",
        "#899275",
        "#E9E868",
        "#F2C26C",
        "#F396B4"
    ],
    "Micropterus_punctulatus": [
        "#727250",
        "#655323",
        "#2a2712",
        "#b3ac66",
        "#434727"
    ],
    "Minilabrus_striatus": [
        "#E57C05",
        "#FAF500",
        "#2abf01",
        "#05DEF5",
        "#0A7CA1"
    ],
    "Mugil_liza": [
        "#4E4139",
        "#888862",
        "#B5AFB1",
        "#D6D5DB",
        "#E4EDF4"
    ],
    "Mycteroperca_bonaci": [
        "#A79C9A",
        "#775D60",
        "#B0C9D9",
        "#95AFBE",
        "#5A646F"
    ],
    "Myrichthys_ocellatus": [
        "#C3BF9D",
        "#FFC700",
        "#FFE624",
        "#848176",
        "#535157"
    ],
    "Naso_lituratus": [
        "#27253b",
        "#626175",
        "#90b3fa",
        "#e9ef6f",
        "#ff9100"
    ],
    "Nemateleotris_magnifica": [
        "#BA9FF7",
        "#DA8679",
        "#661F0F",
        "#CB480D",
        "#D0CA80"
    ],
    "Neogobius_melanostomus": [
        "#64CCFC",
        "#EDE27B",
        "#bb904e",
        "#825841",
        "#1A0202"
    ],
    "Odonus_niger": [
        "#264f7f",
        "#119efa",
        "#3af4f4",
        "#3eb7a9",
        "#b4502b"
    ],
    "Oncorhynchus_gorbuscha": [
        "#d294af",
        "#d5a892",
        "#4a6446",
        "#58827e",
        "#474750"
    ],
    "Oncorhynchus_keta": [
        "#516959",
        "#7b9ea4",
        "#889b76",
        "#6e7a30",
        "#c5b968"
    ],
    "Oncorhynchus_kisutch": [
        "#cc8394",
        "#ac563b",
        "#cda97c",
        "#7c8ec5",
        "#2b3c51"
    ],
    "Oncorhynchus_mykiss": [
        "#c4cfbf",
        "#81754e",
        "#cba660",
        "#86551c",
        "#e3babb"
    ],
    "Oncorhynchus_nerka": [
        "#cb6986",
        "#ab3140",
        "#95a150",
        "#6692bb",
        "#3b4c5c"
    ],
    "Oncorhynchus_tshawytscha": [
        "#9a9391",
        "#78847f",
        "#aac197",
        "#b1af53",
        "#d0937d"
    ],
    "Opisthonema_oglinum": [
        "#366698",
        "#52838C",
        "#767F8F",
        "#72ABB1",
        "#E3ECE9"
    ],
    "Ostorhinchus_angustatus": [
        "#fbfceb",
        "#f0e990",
        "#db9cab",
        "#6c402c",
        "#291e15"
    ],
    "Ostracion_cubicus": [
        "#0e1326",
        "#784e38",
        "#99732b",
        "#c7aa2e",
        "#f7ed4c"
    ],
    "Ostracion_whitleyi": [
        "#191819",
        "#233253",
        "#305395",
        "#62AFD7",
        "#CBEAF1"
    ],
    "Oxymonacanthus_longirostris": [
        "#15110b",
        "#4a7b80",
        "#7ac7db",
        "#e4c041",
        "#d9822f"
    ],
    "Parablennius_marmoreus": [
        "#A8ECF7",
        "#F2B33D",
        "#F27C38",
        "#733426",
        "#5C2619"
    ],
    "Parablennius_pilicornis": [
        "#8FC7C4",
        "#32BDFF",
        "#03A678",
        "#559055",
        "#5C7A45"
    ],
    "Paracanthurus_hepatus": [
        "#782e00",
        "#ded324",
        "#6099fd",
        "#2e3bf8",
        "#061135"
    ],
    "Paralabrax_clathratus": [
        "#43431D",
        "#7D804B",
        "#A9A56D",
        "#D3C793",
        "#E6EEE0"
    ],
    "Paranthias_furcifer": [
        "#725C76",
        "#60272C",
        "#F29F05",
        "#B6A6AC",
        "#D94929"
    ],
    "Pareiorhaphis_garbei": [
        "#49351C",
        "#624D1E",
        "#A13601",
        "#C67E22",
        "#BA8D55"
    ],
    "Parupeneus_insularis": [
        "#6edcf9",
        "#fce15e",
        "#e9ccd4",
        "#fd0409",
        "#471839"
    ],
    "Petromyzon_marinus": [
        "#514337",
        "#7B533E",
        "#9C7148",
        "#AC955F",
        "#ADA185"
    ],
    "Phractocephalus_hemioliopterus": [
        "#C11800",
        "#ED5903",
        "#e8b332",
        "#80695c",
        "#c5c7a7"
    ],
    "Pleuronectes_platessa": [
        "#D5531F",
        "#B23B09",
        "#794422",
        "#A56029",
        "#D29C63"
    ],
    "Pomacanthus_imperator": [
        "#04093a",
        "#0527b4",
        "#555dfe",
        "#faf830",
        "#b8980f"
    ],
    "Pomacanthus_paru": [
        "#005281",
        "#000008",
        "#0096CB",
        "#D2D904",
        "#F28705"
    ],
    "Pomacanthus_xanthometopon": [
        "#0b3dd5",
        "#4f8ebe",
        "#50725e",
        "#e0f7c4",
        "#f4dd06"
    ],
    "Prionace_glauca": [
        "#003c74",
        "#024F70",
        "#06A2BC",
        "#00D0F3",
        "#A0F5F7"
    ],
    "Prognathodes_brasiliensis": [
        "#EAF205",
        "#D9CB04",
        "#D9A404",
        "#C8BC66",
        "#DDEC7E"
    ],
    "Prognathodes_guyanensis": [
        "#E3F8EE",
        "#DEF2B3",
        "#D9C252",
        "#D9CE5B",
        "#1E1A1E"
    ],
    "Pronotogrammus_martinicensis": [
        "#66ADD9",
        "#D9B504",
        "#D96725",
        "#544691",
        "#D52220"
    ],
    "Pseudocheilinus_tetrataenia": [
        "#EE4F42",
        "#FBAD20",
        "#AF9D32",
        "#94C5EA",
        "#373142"
    ],
    "Pseudochromis_aldabraensis": [
        "#161613",
        "#4e74b4",
        "#10b4d7",
        "#e19b40",
        "#b24531"
    ],
    "Pseudupeneus_maculatus": [
        "#7C4333",
        "#D59F00",
        "#A6662E",
        "#F22222",
        "#36211A"
    ],
    "Pterois_volitans": [
        "#bfab82",
        "#eed17e",
        "#d15217",
        "#842d18",
        "#2f2723"
    ],
    "Rhinecanthus_aculeatus": [
        "#FFBF0F",
        "#FBE144",
        "#8FCDCA",
        "#0382E5",
        "#223052"
    ],
    "Rhinecanthus_assasi": [
        "#FA9108",
        "#F7DF7F",
        "#0258EC",
        "#CFAFCC",
        "#E4DFEA"
    ],
    "Salmo_salar": [
        "#fb6246",
        "#e59c1e",
        "#f5de31",
        "#ada01f",
        "#bbc0cd"
    ],
    "Salmo_trutta": [
        "#F7F7F7",
        "#e6452e",
        "#EED58C",
        "#4B5957",
        "#303030"
    ],
    "Salvelinus_fontinalis": [
        "#e6452e",
        "#e49a36",
        "#f9dd4c",
        "#5b4a4c",
        "#01040e"
    ],
    "Sander_lucioperca": [
        "#F1ECEB",
        "#B3B0AF",
        "#93745C",
        "#522F1D",
        "#3E2528"
    ],
    "Sardinella_brasiliensis": [
        "#798962",
        "#A9BDB5",
        "#8DA5BE",
        "#A1C7DC",
        "#D3EEFE"
    ],
    "Sargocentron_bullisi": [
        "#CB604C",
        "#E3A4A1",
        "#F2490C",
        "#D95436",
        "#D33A24"
    ],
    "Scarus_ghobban": [
        "#d6af13",
        "#EAEB2F",
        "#02d17a",
        "#7DE7CB",
        "#01B4DE"
    ],
    "Scarus_globiceps": [
        "#05bfcb",
        "#107c88",
        "#0293be",
        "#a192ce",
        "#d87caf"
    ],
    "Scarus_hoefleri": [
        "#d2372c",
        "#f3800a",
        "#dfc137",
        "#00d174",
        "#0499ea"
    ],
    "Scarus_quoyi": [
        "#D53288",
        "#DC8045",
        "#21B14B",
        "#008AC2",
        "#3F459B"
    ],
    "Scarus_tricolor": [
        "#e22618",
        "#eaaf38",
        "#01ad74",
        "#08b5d3",
        "#002e3b"
    ],
    "Scarus_zelindae": [
        "#009690",
        "#68A66D",
        "#725475",
        "#BF8C60",
        "#009AB8"
    ],
    "Semicossyphus_pulcher": [
        "#242427",
        "#794B3E",
        "#9D6359",
        "#CDAD9D",
        "#E8DDD7"
    ],
    "Serranus_baldwini": [
        "#048ABF",
        "#474F3E",
        "#F2B705",
        "#A64F03",
        "#BF3030"
    ],
    "Serranus_scriba": [
        "#F97E09",
        "#C8242B",
        "#2a2b3a",
        "#3054AF",
        "#84c7f4"
    ],
    "Sparisoma_frondosum_m": [
        "#0477BF",
        "#005F8E",
        "#8288B2",
        "#5C7CAB",
        "#00ADDE"
    ],
    "Sparisoma_tuyupiranga_f": [
        "#C55451",
        "#E97C5F",
        "#A56166",
        "#FF9A8E",
        "#F24535"
    ],
    "Sparisoma_tuyupiranga_m": [
        "#0089D0",
        "#4074A2",
        "#6F6F72",
        "#C48596",
        "#38695D"
    ],
    "Sparisoma_viride": [
        "#fe7562",
        "#fefe00",
        "#52ce9c",
        "#3ad8fe",
        "#7e8bd6"
    ],
    "Stegastes_nigricans": [
        "#E1A519",
        "#1E81C6",
        "#CAA6E8",
        "#696B61",
        "#2D2E2E"
    ],
    "Stegastes_partitus": [
        "#413C28",
        "#E09718",
        "#FCDA01",
        "#b0e1e8",
        "#013ae7"
    ],
    "Stegastes_variabilis": [
        "#4F22F2",
        "#173761",
        "#F8BB19",
        "#CAAF01",
        "#4A57AA"
    ],
    "Stethojulis_bandanensis": [
        "#00486d",
        "#00e5e5",
        "#58F37E",
        "#ffe74f",
        "#fc4902"
    ],
    "Synchiropus_splendidus": [
        "#fb771d",
        "#fefb0f",
        "#8beb83",
        "#04c4f8",
        "#1914ce"
    ],
    "Taeniura_lymma": [
        "#f5a507",
        "#af9241",
        "#41917b",
        "#0464f9",
        "#27b6fd"
    ],
    "Thalassoma_bifasciatum": [
        "#080214",
        "#16407b",
        "#2b7ff9",
        "#b1fcfc",
        "#6cbe50"
    ],
    "Thalassoma_hardwicke": [
        "#081114",
        "#00adde",
        "#8fd5e1",
        "#a1cd3a",
        "#f8b3bb"
    ],
    "Thalassoma_noronhanum": [
        "#84D4E9",
        "#04C4D9",
        "#04D9C4",
        "#A77848",
        "#AC5E91"
    ],
    "Thalassoma_pavo": [
        "#01040e",
        "#4581c5",
        "#63991d",
        "#bde653",
        "#bb7b3a"
    ],
    "Thunnus_obesus": [
        "#669ABF",
        "#D4D05B",
        "#FDF6E2",
        "#747798",
        "#534D56"
    ],
    "Trimma_lantana": [
        "#4ab2b8",
        "#edba36",
        "#f6871f",
        "#ed1c24",
        "#791214"
    ],
    "Valenciennea_strigata": [
        "#494947",
        "#B2CFD0",
        "#01c1e5",
        "#f9e44b",
        "#a07a0e"
    ],
    "Variola_louti": [
        "#220ffb",
        "#3f184d",
        "#991520",
        "#fa3f2a",
        "#f9d419"
    ],
    "Xyrichthys_novacula": [
        "#4399E3",
        "#A6ABD1",
        "#9E7772",
        "#C1AEA5",
        "#F2A20C"
    ],
    "Zanclus_cornutus": [
        "#000000",
        "#FB9406",
        "#FEFF45",
        "#BBEE00",
        "#8EEAF5"
    ],
    "Zapteryx_brevirostris": [
        "#F2DFBB",
        "#BF9969",
        "#734C29",
        "#402718",
        "#CCB48F"
    ],
    "Zebrasoma_velifer": [
        "#283f99",
        "#cfc9c8",
        "#f1eb58",
        "#aa812d",
        "#442316"
    ],
    "Zebrasoma_xanthurum": [
        "#FCE500",
        "#4F7BFF",
        "#1243E4",
        "#7763E8",
        "#252C50"
    ]
}


def fish_palettes() -> List[str]:
    """Return a sorted list of all 175 available fish species palette names."""
    return list(FISH_COLORS.keys())


def fish_cmap(
    option: str = "Scarus_quoyi",
    alpha: float = 1.0,
    begin: float = 0.0,
    end: float = 1.0,
    direction: int = 1,
    name: Optional[str] = None,
) -> LinearSegmentedColormap:
    """
    Create a continuous Matplotlib LinearSegmentedColormap for a given fish species.

    Parameters
    ----------
    option : str
        Species name (e.g., "Scarus_quoyi", "Zebrasoma_velifer"). See `fish_palettes()`.
    alpha : float
        Opacity between 0.0 and 1.0.
    begin : float
        Start position along the palette [0.0, 1.0].
    end : float
        End position along the palette [0.0, 1.0].
    direction : int
        1 for normal order, -1 for reversed order.
    name : str, optional
        Custom colormap name. Defaults to "fish_<option>".
    """
    if option not in FISH_COLORS:
        raise ValueError(
            f"Unknown species '{option}'. Run fish_palettes() to see all {len(FISH_COLORS)} options."
        )
    if not (0.0 <= begin <= end <= 1.0):
        raise ValueError("Require 0.0 <= begin <= end <= 1.0")
    if direction not in (1, -1):
        raise ValueError("direction must be 1 (normal) or -1 (reversed)")

    base_colors = [to_rgba(c, alpha=alpha) for c in FISH_COLORS[option]]
    if direction == -1:
        base_colors = list(reversed(base_colors))

    full_cmap = LinearSegmentedColormap.from_list(f"_full_{option}", base_colors, N=256)
    sub_samples = full_cmap(np.linspace(begin, end, 256))
    cmap_name = name or f"fish_{option}"
    return LinearSegmentedColormap.from_list(cmap_name, sub_samples, N=256)


def fish(
    n: int = 5,
    option: str = "Scarus_quoyi",
    alpha: float = 1.0,
    begin: float = 0.0,
    end: float = 1.0,
    direction: int = 1,
    as_hex: bool = True,
) -> Union[List[str], np.ndarray]:
    """
    Generate `n` interpolated colors from a fish species palette (equivalent to R's `fish()`).

    Parameters
    ----------
    n : int
        Number of colors to return.
    option : str
        Species name (e.g., "Scarus_quoyi").
    alpha : float
        Opacity between 0.0 and 1.0.
    begin : float
        Start position along the palette [0.0, 1.0].
    end : float
        End position along the palette [0.0, 1.0].
    direction : int
        1 for normal order, -1 for reversed order.
    as_hex : bool
        If True, returns a list of hex strings. If False, returns an (n, 4) RGBA numpy array.
    """
    cmap = fish_cmap(option=option, alpha=alpha, begin=begin, end=end, direction=direction)
    if n == 1:
        rgba = cmap(np.array([0.5]))
    else:
        rgba = cmap(np.linspace(0.0, 1.0, n))

    if as_hex:
        return [to_hex(c, keep_alpha=(alpha < 1.0)) for c in rgba]
    return rgba


def register_colormaps() -> None:
    """
    Register all 175 fish palettes (and their '_r' reversed versions) into Matplotlib
    so they can be referenced by string name, e.g. `cmap="fish.Scarus_quoyi"`.
    """
    for species in FISH_COLORS:
        for suffix, direction in [("", 1), ("_r", -1)]:
            cmap_name = f"fish.{species}{suffix}"
            if cmap_name not in mpl.colormaps:
                mpl.colormaps.register(
                    fish_cmap(option=species, direction=direction, name=cmap_name)
                )


def fishualize(
    n: int = 5,
    option: Optional[str] = None,
    alpha: float = 1.0,
    begin: float = 0.0,
    end: float = 1.0,
    direction: int = 1,
    ax: Optional[plt.Axes] = None,
) -> plt.Axes:
    """
    Visualize a single species palette or display an overview chart of all palettes.
    """
    species_list = [option] if option else fish_palettes()
    n_rows = len(species_list)

    if ax is None:
        _, ax = plt.subplots(figsize=(8, max(1.2, 0.35 * n_rows)))

    for row_idx, sp in enumerate(reversed(species_list)):
        colors = fish(
            n=n, option=sp, alpha=alpha, begin=begin, end=end, direction=direction, as_hex=False
        )
        for col_idx, color in enumerate(colors):
            rect = plt.Rectangle((col_idx, row_idx), 1, 0.82, facecolor=color, edgecolor="none")
            ax.add_patch(rect)

    ax.set_xlim(0, n)
    ax.set_ylim(-0.1, n_rows)
    ax.set_yticks(np.arange(n_rows) + 0.41)
    ax.set_yticklabels([sp.replace("_", " ") for sp in reversed(species_list)], fontsize=8)
    ax.set_xticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_title(
        f"fishualize: {option.replace('_', ' ')}" if option else f"fishualize Palettes ({n_rows} species)",
        loc="left",
        fontweight="bold",
    )
    return ax


# ---------------------------------------------------------------------------
# Fish Silhouettes (via simonjbrandl/fishape, matching R's fishapes/add_fishape)
# ---------------------------------------------------------------------------
import base64
import io
import json
import re
import urllib.request
from PIL import Image

FISHAPE_TREE_URL = "https://api.github.com/repos/simonjbrandl/fishape/git/trees/master?recursive=1"
FISHAPE_RAW_BASE = "https://raw.githubusercontent.com/simonjbrandl/fishape/master/shapes/"

# Fallback taxonomic family mapping for palettes in FISH_COLORS so every species
# resolves to either its exact silhouette or a confamilial silhouette in simonjbrandl/fishape.
SPECIES_TO_FAMILY: Dict[str, str] = {
    "Acanthisthius_brasilianus": "Serranidae",
    "Acanthostracion_polygonius": "Ostraciidae",
    "Acanthostracion_polygonius_y": "Ostraciidae",
    "Acanthurus_chirurgus": "Acanthuridae",
    "Acanthurus_coeruleus": "Acanthuridae",
    "Acanthurus_leucosternon": "Acanthuridae",
    "Acanthurus_olivaceus": "Acanthuridae",
    "Acanthurus_sohal": "Acanthuridae",
    "Acanthurus_triostegus": "Acanthuridae",
    "Alosa_fallax": "Clupeidae",
    "Aluterus_scriptus": "Monacanthidae",
    "Anchoviella_lepidentostole": "Engraulidae",
    "Anisotremus_virginicus": "Haemulidae",
    "Antennarius_commerson": "Antennariidae",
    "Antennarius_multiocellatus": "Antennariidae",
    "Atherinella_brasiliensis": "Atherinopsidae",
    "Aulostomus_chinensis": "Aulostomidae",
    "Balistapus_undulatus": "Balistidae",
    "Balistes_vetula": "Balistidae",
    "Balistoides_conspicillum": "Balistidae",
    "Barbus_barbus": "Cyprinidae",
    "Bodianus_pulchellus": "Labridae",
    "Bodianus_rufus": "Labridae",
    "Bryaninops_natans": "Gobiidae",
    "Callanthias_australis": "Callanthiidae",
    "Cantherhines_macrocerus": "Monacanthidae",
    "Centropyge_loricula": "Pomacanthidae",
    "Cephalopholis_argus": "Serranidae",
    "Cephalopholis_fulva": "Serranidae",
    "Cetengraulis_edentulus": "Engraulidae",
    "Chaetodon_ephippium": "Chaetodontidae",
    "Chaetodon_larvatus": "Chaetodontidae",
    "Chaetodon_pelewensis": "Chaetodontidae",
    "Chaetodon_sedentarius": "Chaetodontidae",
    "Chaetodontoplus_conspicillatus": "Pomacanthidae",
    "Chlorurus_microrhinos": "Scaridae",
    "Chlorurus_spilurus": "Scaridae",
    "Chormis_multilineata": "Pomacentridae",
    "Chromis_vanderbilti": "Pomacentridae",
    "Cirrhilabrus_solorensis": "Labridae",
    "Cirrhilabrus_tonozukai": "Labridae",
    "Clepticus_brasiliensis": "Labridae",
    "Clepticus_parrae": "Labridae",
    "Coris_gaimard": "Labridae",
    "Coryphaena_hippurus": "Coryphaenidae",
    "Ctenochaetus_strigosus": "Acanthuridae",
    "Dermatolepis_inermis": "Serranidae",
    "Elacatinus_figaro": "Gobiidae",
    "Elagatis_bipinnulata": "Carangidae",
    "Epibulus_insidiator": "Labridae",
    "Epinephelus_fasciatus": "Serranidae",
    "Epinephelus_lanceolatus": "Serranidae",
    "Epinephelus_marginatus": "Serranidae",
    "Epinephelus_striatus": "Serranidae",
    "Esox_lucius": "Esocidae",
    "Etheostoma_barrenense": "Percidae",
    "Etheostoma_spectabile": "Percidae",
    "Exallias_brevis": "Blenniidae",
    "Forcipiger_longirostris": "Chaetodontidae",
    "Gadus_morhua": "Gadidae",
    "Ginglymostoma_cirratum": "Ginglymostomatidae",
    "Gomphosus_varius": "Labridae",
    "Gramma_brasiliensis": "Grammatidae",
    "Gramma_loreto": "Grammatidae",
    "Gymnothorax_funebris": "Muraenidae",
    "Haemulon_squamipinna": "Haemulidae",
    "Halichoeres_bivittatus": "Labridae",
    "Halichoeres_brasiliensis": "Labridae",
    "Halichoeres_dimidiatus": "Labridae",
    "Halichoeres_garnoti": "Labridae",
    "Halichoeres_radiatus": "Labridae",
    "Hamulon_plumieri": "Haemulidae",
    "Harengula_jaguana": "Clupeidae",
    "Hemitaurichthys_polylepis": "Chaetodontidae",
    "Heretopriacanthus_cruentatus": "Priacanthidae",
    "Hexagrammos_lagocephalus": "Hexagrammidae",
    "Hippocampus_reidi": "Syngnathidae",
    "Histiophryne_psychedelica": "Antennariidae",
    "Holacanthus_ciliaris": "Pomacanthidae",
    "Holocentrus_adscensionis": "Holocentridae",
    "Hypleurochilus_fissicornis": "Blenniidae",
    "Hypoplectrus_puella": "Serranidae",
    "Hypsoblennius_invemar": "Blenniidae",
    "Hypsypops_rubicundus": "Pomacentridae",
    "Koumansetta_rainfordi": "Gobiidae",
    "Labrisomus_cricota": "Labrisomidae",
    "Labrisomus_nuchipinnis": "Labrisomidae",
    "Lampris_guttatus": "Lampridae",
    "Lepomis_megalotis": "Centrarchidae",
    "Lile_piquitinga": "Clupeidae",
    "Lutjanus_jocu": "Lutjanidae",
    "Lutjanus_sebae": "Lutjanidae",
    "Lycengraulis_grossidens": "Engraulidae",
    "Melichthys_vidua": "Balistidae",
    "Micropterus_punctulatus": "Centrarchidae",
    "Minilabrus_striatus": "Labridae",
    "Mugil_liza": "Mugilidae",
    "Mycteroperca_bonaci": "Serranidae",
    "Myrichthys_ocellatus": "Ophichthidae",
    "Naso_lituratus": "Acanthuridae",
    "Nemateleotris_magnifica": "Gobiidae",
    "Neogobius_melanostomus": "Gobiidae",
    "Odonus_niger": "Balistidae",
    "Oncorhynchus_gorbuscha": "Salmonidae",
    "Oncorhynchus_keta": "Salmonidae",
    "Oncorhynchus_kisutch": "Salmonidae",
    "Oncorhynchus_mykiss": "Salmonidae",
    "Oncorhynchus_nerka": "Salmonidae",
    "Oncorhynchus_tshawytscha": "Salmonidae",
    "Opisthonema_oglinum": "Clupeidae",
    "Ostorhinchus_angustatus": "Apogonidae",
    "Ostracion_cubicus": "Ostraciidae",
    "Ostracion_whitleyi": "Ostraciidae",
    "Oxymonacanthus_longirostris": "Monacanthidae",
    "Parablennius_marmoreus": "Blenniidae",
    "Parablennius_pilicornis": "Blenniidae",
    "Paracanthurus_hepatus": "Acanthuridae",
    "Paralabrax_clathratus": "Serranidae",
    "Paranthias_furcifer": "Serranidae",
    "Pareiorhaphis_garbei": "Loricariidae",
    "Parupeneus_insularis": "Mullidae",
    "Petromyzon_marinus": "Petromyzontidae",
    "Phractocephalus_hemioliopterus": "Pimelodidae",
    "Pleuronectes_platessa": "Pleuronectidae",
    "Pomacanthus_imperator": "Pomacanthidae",
    "Pomacanthus_paru": "Pomacanthidae",
    "Pomacanthus_xanthometopon": "Pomacanthidae",
    "Prionace_glauca": "Carcharhinidae",
    "Prognathodes_brasiliensis": "Chaetodontidae",
    "Prognathodes_guyanensis": "Chaetodontidae",
    "Pronotogrammus_martinicensis": "Serranidae",
    "Pseudocheilinus_tetrataenia": "Labridae",
    "Pseudochromis_aldabraensis": "Pseudochromidae",
    "Pseudupeneus_maculatus": "Mullidae",
    "Pterois_volitans": "Scorpaenidae",
    "Rhinecanthus_aculeatus": "Balistidae",
    "Rhinecanthus_assasi": "Balistidae",
    "Salmo_salar": "Salmonidae",
    "Salmo_trutta": "Salmonidae",
    "Salvelinus_fontinalis": "Salmonidae",
    "Sander_lucioperca": "Percidae",
    "Sardinella_brasiliensis": "Clupeidae",
    "Sargocentron_bullisi": "Holocentridae",
    "Scarus_ghobban": "Scaridae",
    "Scarus_globiceps": "Scaridae",
    "Scarus_hoefleri": "Scaridae",
    "Scarus_quoyi": "Scaridae",
    "Scarus_tricolor": "Scaridae",
    "Scarus_zelindae": "Scaridae",
    "Semicossyphus_pulcher": "Labridae",
    "Serranus_baldwini": "Serranidae",
    "Serranus_scriba": "Serranidae",
    "Sparisoma_frondosum_m": "Scaridae",
    "Sparisoma_tuyupiranga_f": "Scaridae",
    "Sparisoma_tuyupiranga_m": "Scaridae",
    "Sparisoma_viride": "Scaridae",
    "Stegastes_nigricans": "Pomacentridae",
    "Stegastes_partitus": "Pomacentridae",
    "Stegastes_variabilis": "Pomacentridae",
    "Stethojulis_bandanensis": "Labridae",
    "Synchiropus_splendidus": "Callionymidae",
    "Taeniura_lymma": "Dasyatidae",
    "Thalassoma_bifasciatum": "Labridae",
    "Thalassoma_hardwicke": "Labridae",
    "Thalassoma_noronhanum": "Labridae",
    "Thalassoma_pavo": "Labridae",
    "Thunnus_obesus": "Scombridae",
    "Trimma_lantana": "Gobiidae",
    "Valenciennea_strigata": "Gobiidae",
    "Variola_louti": "Serranidae",
    "Xyrichthys_novacula": "Labridae",
    "Zanclus_cornutus": "Zanclidae",
    "Zapteryx_brevirostris": "Trygonorrhinidae",
    "Zebrasoma_velifer": "Acanthuridae",
    "Zebrasoma_xanthurum": "Acanthuridae",
}

# Broad fallback families if a specific family has no shape in simonjbrandl/fishape
FAMILY_FALLBACKS: Dict[str, List[str]] = {
    "Ginglymostomatidae": ["Carcharhinidae", "Triakidae", "Sphyrnidae"],
    "Trygonorrhinidae": ["Dasyatidae", "Rhinobatidae", "Myliobatidae", "Rajidae"],
    "Dasyatidae": ["Myliobatidae", "Urolophidae", "Rajidae"],
    "Scaridae": ["Labridae"],
    "Monacanthidae": ["Balistidae"],
    "Callionymidae": ["Gobiidae", "Blenniidae"],
    "Labrisomidae": ["Blenniidae"],
}

_FISHAPE_CACHE: Optional[List[Dict[str, str]]] = None


def fishapes(timeout: float = 6.0) -> List[Dict[str, str]]:
    """
    Fetch available fish silhouettes from simonjbrandl/fishape on GitHub
    (equivalent to R's `fishapes()`).
    Returns a list of dicts: [{"family": ..., "option": ..., "filename": ...}, ...].
    """
    global _FISHAPE_CACHE
    if _FISHAPE_CACHE is not None:
        return _FISHAPE_CACHE

    try:
        req = urllib.request.Request(
            FISHAPE_TREE_URL,
            headers={"User-Agent": "fishualize-python"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))

        shapes = []
        for item in payload.get("tree", []):
            path = item.get("path", "")
            if path.startswith("shapes/") and path.endswith(".png"):
                fname = path.split("/", 1)[1]
                stem = fname[:-4]
                if "_" in stem:
                    family, sp_dot = stem.split("_", 1)
                    option = sp_dot.replace(".", "_")
                    shapes.append({
                        "family": family,
                        "option": option,
                        "filename": fname,
                    })
        if shapes:
            _FISHAPE_CACHE = shapes
            return shapes
    except Exception:
        pass

    return []


def resolve_fishape_filename(species_option: str) -> Optional[str]:
    """
    Find the best matching silhouette PNG filename in simonjbrandl/fishape for a
    given palette species name (exact species match -> same family -> related family).
    """
    shapes = fishapes()
    if not shapes:
        return None

    # Strip trailing sex/variant tags like _m, _f, _y
    clean_sp = re.sub(r"_(m|f|y)$", "", species_option)

    # 1. Exact species match
    for s in shapes:
        if s["option"].lower() == clean_sp.lower():
            return s["filename"]

    # 2. Same taxonomic family match
    fam = SPECIES_TO_FAMILY.get(species_option) or SPECIES_TO_FAMILY.get(clean_sp)
    if fam:
        for s in shapes:
            if s["family"].lower() == fam.lower():
                return s["filename"]
        # 3. Related family fallback
        for alt_fam in FAMILY_FALLBACKS.get(fam, []):
            for s in shapes:
                if s["family"].lower() == alt_fam.lower():
                    return s["filename"]

    return shapes[0]["filename"]


def get_fishape_data_uri(
    option: str = "Scarus_quoyi",
    fill: str = "#1e293b",
    alpha: float = 0.9,
    timeout: float = 6.0,
) -> Optional[str]:
    """
    Download the fish silhouette PNG for `option` from simonjbrandl/fishape,
    recolor its opaque pixels to `fill` with opacity `alpha`, and return a
    Base64 PNG data URI ready for HTML `<img>` tags in Streamlit.
    """
    fname = resolve_fishape_filename(option)
    if not fname:
        return None

    url = FISHAPE_RAW_BASE + fname
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "fishualize-python"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw_bytes = resp.read()

        img = Image.open(io.BytesIO(raw_bytes)).convert("RGBA")
        arr = np.array(img, dtype=np.uint8)

        # Preserve original alpha channel (anti-aliased edges) and tint RGB to `fill`
        r_f, g_f, b_f, _ = to_rgba(fill)
        mask = arr[:, :, 3] > 0
        arr[mask, 0] = int(round(r_f * 255))
        arr[mask, 1] = int(round(g_f * 255))
        arr[mask, 2] = int(round(b_f * 255))
        arr[:, :, 3] = (arr[:, :, 3].astype(np.float32) * float(alpha)).astype(np.uint8)

        # Crop transparent margins so the silhouette sits cleanly inline as an icon
        ys, xs = np.where(arr[:, :, 3] > 0)
        if len(xs) > 0 and len(ys) > 0:
            arr = arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

        out_img = Image.fromarray(arr, mode="RGBA")
        buf = io.BytesIO()
        out_img.save(buf, format="PNG")
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        return f"data:image/png;base64,{b64}"
    except Exception:
        return None
