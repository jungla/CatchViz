import hmac
import os
import streamlit as st

st.set_page_config(
    page_title="WCS Tanzania Data Visualization Platform",
    page_icon="🎣",
    layout="wide" # Use wide layout for more space for charts
)

st.markdown("""
<style>
[data-testid="stSidebarNavItems"] ul {
    font-size: 40px !important; /* Adjust font size as needed */
    color: #ff4b4b !important; /* Adjust font color as needed */
}
</style>
""", unsafe_allow_html=True)

st.logo("img/WCS-logo_only.png", icon_image="img/WCS-logo_only.png", size="large")
#st.sidebar.markdown("WCS Tanzania")

bony_page= st.Page("bony_fishes.py", title="Bony Fishes", icon="🐠")
shark_page = st.Page("sharks_and_rays.py", title="Sharks and Rays Landings", icon="🦈")
fpm_page = st.Page("fishery_patterns.py", title="Fishery Patterns Mapping", icon="🗺️")
id_shark_page = st.Page("identify_sharks_and_rays.py", title="Identify Shark and Ray Species", icon="🔍")
protected_species_page = st.Page("protected_species.py", title="Protected Species List", icon="🐋")
restoration_page = st.Page("restoration.py", title="Coral Reef Restoration", icon="🪸")
program_geographies_page = st.Page("program_geographies.py", title="Program Geographies", icon="🌍")
poster_page = st.Page("export_poster_page.py", title="Generate Poster Report", icon="📜")


def unlock_private_section():
    st.title("🔒 Restricted Section")
    expected_password = os.environ.get("PRIVATE_SECTION_PASSWORD", "")
    if not expected_password:
        st.error("Restricted section password is not configured (missing `PRIVATE_SECTION_PASSWORD` environment variable).")
        return

    with st.form("private_section_login"):
        password = st.text_input("Enter password to unlock Restricted pages:", type="password")
        submitted = st.form_submit_button("Unlock")

    if submitted:
        if hmac.compare_digest(password, expected_password):
            st.session_state["private_unlocked"] = True
            st.rerun()
        else:
            st.error("Incorrect password.")


pages = {
    "Program Management": [program_geographies_page],
    "Field Activities": [restoration_page, bony_page, shark_page, fpm_page],
    "Tools": [protected_species_page, id_shark_page, poster_page],
}

if st.session_state.get("private_unlocked", False):
    csg_page = st.Page("credit_and_savings.py", title="Credit and Savings Groups", icon="💰")
    pages["Restricted"] = [csg_page]
    if st.sidebar.button("🔓 Lock Restricted Section"):
        st.session_state["private_unlocked"] = False
        st.rerun()
else:
    unlock_page = st.Page(unlock_private_section, title="Unlock Restricted", icon="🔒")
    pages["Restricted"] = [unlock_page]

pg = st.navigation(pages, position="sidebar", expanded=True)
pg.run()
