import json
import os
import re
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DEFAULT_SHEET_ID = "1tPyZvvG0IKK22gtop7986Wxcz5-StNqxySg2VrkcVao"

SHEET_TABS = {
    "Users": 1949749601,
    "Deposits": 1086984371,
    "Loans": 51346791,
    "Bank Accounts": 1871321083,
    "Bank Transactions": 921540857,
}


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------
def parse_tzs(series: pd.Series) -> pd.Series:
    """Parse currency strings like 'Tsh54,000.00' or '-TSh134,000.00' into floats."""
    cleaned = (
        series.astype(str)
        .str.strip()
        .replace({"": np.nan, "nan": np.nan, "None": np.nan, "#N/A": np.nan, "#REF!": np.nan, "#VALUE!": np.nan})
    )
    cleaned = cleaned.str.replace(r"(?i)tsh", "", regex=True)
    cleaned = cleaned.str.replace(",", "", regex=False).str.replace(" ", "", regex=False)
    return pd.to_numeric(cleaned, errors="coerce")


def parse_pct(series: pd.Series) -> pd.Series:
    """Parse percentage strings like '50.00%' into floats (0-100); non-numeric -> NaN."""
    cleaned = (
        series.astype(str)
        .str.strip()
        .str.replace("%", "", regex=False)
    )
    return pd.to_numeric(cleaned, errors="coerce")


def parse_mixed_date(val) -> pd.Timestamp:
    """Parse dates that mix M/D/YYYY (e.g. 6/30/2026) and D/M/YYYY (e.g. 14/11/2026)."""
    if pd.isna(val):
        return pd.NaT
    s = str(val).strip()
    if not s or s in ("#N/A", "nan", "None"):
        return pd.NaT
    m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})$", s)
    if m:
        p1, p2, yr = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if p1 > 12:
            return pd.Timestamp(year=yr, month=p2, day=p1)
        if p2 > 12:
            return pd.Timestamp(year=yr, month=p1, day=p2)
        return pd.Timestamp(year=yr, month=p1, day=p2)
    return pd.to_datetime(s, errors="coerce")


def format_tzs(value: float) -> str:
    if pd.isna(value):
        return "TSh 0"
    sign = "-" if value < 0 else ""
    return f"{sign}TSh {abs(value):,.0f}"


def format_tzs_compact(value: float) -> str:
    """Compact TZS formatting for KPI cards (e.g. TSh 28.5M, TSh 450K)."""
    if pd.isna(value):
        return "TSh 0"
    sign = "-" if value < 0 else ""
    v = abs(value)
    if v >= 1_000_000_000:
        return f"{sign}TSh {v / 1_000_000_000:.2f}B"
    if v >= 1_000_000:
        return f"{sign}TSh {v / 1_000_000:.2f}M"
    if v >= 10_000:
        return f"{sign}TSh {v / 1_000:.0f}K"
    return f"{sign}TSh {v:,.0f}"


def is_fishery_livelihood(val: str) -> bool:
    """Return True if a member's Primary Livelihood is fishery/marine dependent."""
    s = str(val).strip().lower()
    return any(k in s for k in ("fisher", "marine"))


def classify_loan_purpose(reason: str) -> str:
    """Classify a loan reason into Alternative / Non-Fishing vs Fishing-Related.

    Seaweed farming/products and fish processing/trading are explicitly treated
    as alternative livelihoods to extractive fishing.
    """
    s = str(reason).strip().lower()
    if not s or s in ("nan", "none"):
        return "Unspecified"
    # Seaweed farming/processing and fish processing/trading count as alternatives to fishing
    if any(k in s for k in ("seaweed", "processing", "drying", "smoking", "trading", "value add")):
        return "Alternative / Non-Fishing"
    # Direct extractive fishing activities
    if any(k in s for k in ("fishing", "fisher", "fishery", "boat", "vessel", "net", "gear", "hook", "trap")):
        return "Fishing-Related"
    return "Alternative / Non-Fishing"


# ---------------------------------------------------------------------------
# Data loading (Service Account env var OR public CSV export URL)
# ---------------------------------------------------------------------------
def _load_via_service_account(sheet_id: str, sa_env: str) -> dict[str, pd.DataFrame]:
    import gspread
    from google.oauth2.service_account import Credentials

    scopes = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
    if os.path.isfile(sa_env):
        creds = Credentials.from_service_account_file(sa_env, scopes=scopes)
    else:
        creds = Credentials.from_service_account_info(json.loads(sa_env), scopes=scopes)

    client = gspread.authorize(creds)
    spreadsheet = client.open_by_key(sheet_id)
    dfs = {}
    for tab_name in SHEET_TABS:
        ws = spreadsheet.worksheet(tab_name)
        rows = ws.get_all_values()
        if rows:
            dfs[tab_name] = pd.DataFrame(rows[1:], columns=rows[0])
        else:
            dfs[tab_name] = pd.DataFrame()
    return dfs


def _load_via_public_csv(sheet_id: str) -> dict[str, pd.DataFrame]:
    dfs = {}
    for tab_name, gid in SHEET_TABS.items():
        url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"
        dfs[tab_name] = pd.read_csv(url, dtype=str)
    return dfs


@st.cache_data(ttl=300, show_spinner="Loading Credit & Savings data from Google Sheets...")
def load_csg_data(sheet_id: str) -> dict[str, pd.DataFrame]:
    sa_env = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip()
    if sa_env:
        raw = _load_via_service_account(sheet_id, sa_env)
    else:
        raw = _load_via_public_csv(sheet_id)

    # --- Clean Users ---
    users = raw["Users"].copy()
    users.columns = [str(c).strip() for c in users.columns]
    if "Member ID" in users.columns:
        users["Member ID"] = users["Member ID"].astype(str).str.strip()
        users = users[users["Member ID"].notna() & ~users["Member ID"].isin(["", "nan", "None"])].copy()

    for col in ["Full Name", "Gender", "Education Level", "Primary Livelihood", "Geography", "Village Name", "Group Name", "Loan Available"]:
        if col in users.columns:
            users[col] = users[col].astype(str).str.strip().replace({"nan": "", "None": "", "#N/A": ""})

    for col in ["Initial Deposit", "Amount Deposited", "Latest Deposit", "Initial Loan", "Amount Loaned", "Latest Loan", "Balance"]:
        if col in users.columns:
            users[f"{col}_num"] = parse_tzs(users[col])

    for col in ["Number of Deposits", "Number of Loans"]:
        if col in users.columns:
            users[col] = pd.to_numeric(users[col], errors="coerce").fillna(0).astype(int)

    if "Repayment Rate LL" in users.columns:
        users["Repayment Rate_pct"] = parse_pct(users["Repayment Rate LL"])
    if "Date LD" in users.columns:
        users["Date LD_dt"] = users["Date LD"].apply(parse_mixed_date)
    if "Date LL" in users.columns:
        users["Date LL_dt"] = users["Date LL"].apply(parse_mixed_date)

    users["Has Standing Loan"] = users.get("Loan Available", pd.Series(dtype=str)).str.lower().eq("standing loan")
    users["Loan Available_num"] = parse_tzs(users["Loan Available"]) if "Loan Available" in users.columns else np.nan

    # --- Clean Deposits ---
    deposits = raw["Deposits"].copy()
    deposits.columns = [str(c).strip() for c in deposits.columns]
    if "Deposit ID" in deposits.columns:
        deposits["Deposit ID"] = deposits["Deposit ID"].astype(str).str.strip()
        deposits = deposits[deposits["Deposit ID"].notna() & ~deposits["Deposit ID"].isin(["", "nan", "None"])].copy()
    for col in ["Member ID", "Full Name", "Geography", "Village", "Group", "Deposit Type"]:
        if col in deposits.columns:
            deposits[col] = deposits[col].astype(str).str.strip().replace({"nan": "", "None": ""})
    if "Deposit Amount" in deposits.columns:
        deposits["Deposit Amount_num"] = parse_tzs(deposits["Deposit Amount"])
    if "Date" in deposits.columns:
        deposits["Date_dt"] = deposits["Date"].apply(parse_mixed_date)

    # --- Allocate all post-loan deposits to repaying each member's latest loan ---
    if (
        not deposits.empty
        and "Member ID" in deposits.columns
        and "Date_dt" in deposits.columns
        and "Deposit Amount_num" in deposits.columns
        and "Date LL_dt" in users.columns
    ):
        dep_for_repay = deposits[["Member ID", "Date_dt", "Deposit Amount_num"]].merge(
            users[["Member ID", "Date LL_dt"]].drop_duplicates(subset=["Member ID"]),
            on="Member ID",
            how="inner",
        )
        post_loan_sum = (
            dep_for_repay[dep_for_repay["Date LL_dt"].notna() & (dep_for_repay["Date_dt"] > dep_for_repay["Date LL_dt"])]
            .groupby("Member ID", as_index=False)["Deposit Amount_num"]
            .sum()
            .rename(columns={"Deposit Amount_num": "Post_Loan_Repaid"})
        )
        users = users.merge(post_loan_sum, on="Member ID", how="left")
    else:
        users["Post_Loan_Repaid"] = 0.0

    users["Post_Loan_Repaid"] = users["Post_Loan_Repaid"].fillna(0.0)
    has_dated_loan = (users.get("Latest Loan_num", pd.Series(0.0, index=users.index)).fillna(0) > 0) & users["Date LL_dt"].notna()
    users["Loan_Repaid_num"] = np.where(
        has_dated_loan,
        np.minimum(users["Latest Loan_num"].fillna(0.0), users["Post_Loan_Repaid"]),
        0.0,
    )
    users["Unpaid_Loan_num"] = np.where(
        has_dated_loan,
        np.maximum(0.0, users["Latest Loan_num"].fillna(0.0) - users["Post_Loan_Repaid"]),
        np.where(users["Balance_num"].fillna(0.0) < 0, -users["Balance_num"].fillna(0.0), 0.0),
    )
    users["True_Repayment_Pct"] = np.where(
        has_dated_loan & (users["Latest Loan_num"].fillna(0) > 0),
        (users["Loan_Repaid_num"] / users["Latest Loan_num"] * 100.0).clip(0.0, 100.0),
        np.nan,
    )
    users["Has_Unpaid_Loan"] = users["Unpaid_Loan_num"] > 0

    # --- Clean Loans ---
    loans = raw["Loans"].copy()
    loans.columns = [str(c).strip() for c in loans.columns]
    if "Loan ID" in loans.columns:
        loans["Loan ID"] = loans["Loan ID"].astype(str).str.strip()
        loans = loans[loans["Loan ID"].notna() & ~loans["Loan ID"].isin(["", "nan", "None"])].copy()
    for col in ["Member ID", "Full Name", "Geography", "Village", "Group", "Reason for Loan"]:
        if col in loans.columns:
            loans[col] = loans[col].astype(str).str.strip().replace({"nan": "", "None": ""})
    if "Loan Received" in loans.columns:
        loans["Loan Received_num"] = parse_tzs(loans["Loan Received"])
    if "Date" in loans.columns:
        loans["Date_dt"] = loans["Date"].apply(parse_mixed_date)
    if "Expiration" in loans.columns:
        loans["Expiration"] = loans["Expiration"].astype(str).str.strip().replace({"nan": "", "None": "", "#N/A": ""})
        exp_dt = loans["Expiration"].apply(parse_mixed_date)
        # Filter out spreadsheet sentinel dates (e.g. 6/30/1900 from EDATE on an empty cell)
        loans["Expiration_dt"] = exp_dt.where(exp_dt.dt.year >= 2000, pd.NaT)
    else:
        loans["Expiration"] = ""
        loans["Expiration_dt"] = pd.NaT

    # Attach latest loan's Expiration date to each member in Users (matches XLOOKUP(..., -1))
    if not loans.empty and "Member ID" in loans.columns:
        latest_exp = (
            loans.groupby("Member ID", as_index=False)
            .last()[["Member ID", "Expiration", "Expiration_dt"]]
            .rename(columns={"Expiration": "Latest_Loan_Expiration", "Expiration_dt": "Latest_Loan_Expiration_dt"})
        )
        users = users.merge(latest_exp, on="Member ID", how="left")
    else:
        users["Latest_Loan_Expiration"] = ""
        users["Latest_Loan_Expiration_dt"] = pd.NaT

    # Fallback: if a dated loan has no valid Expiration_dt, default to 6 months after Date LL
    fallback_exp = users["Date LL_dt"].apply(lambda d: d + pd.DateOffset(months=6) if pd.notna(d) else pd.NaT)
    users["Latest_Loan_Expiration_dt"] = users["Latest_Loan_Expiration_dt"].fillna(fallback_exp)
    users["Latest_Loan_Expiration"] = np.where(
        users["Latest_Loan_Expiration_dt"].notna(),
        users["Latest_Loan_Expiration_dt"].dt.strftime("%Y-%m-%d"),
        "",
    )

    # --- Clean Bank Accounts ---
    bank_accounts = raw["Bank Accounts"].copy()
    bank_accounts.columns = [str(c).strip() for c in bank_accounts.columns]
    if "Group Name" in bank_accounts.columns:
        bank_accounts["Group Name"] = bank_accounts["Group Name"].astype(str).str.strip()
        bank_accounts = bank_accounts[
            bank_accounts["Group Name"].notna() & ~bank_accounts["Group Name"].isin(["", "nan", "None"])
        ].copy()
    if "Account Number" in bank_accounts.columns:
        bank_accounts["Account Number"] = bank_accounts["Account Number"].astype(str).str.strip().str.replace(r"\.0$", "", regex=True)

    # --- Clean Bank Transactions ---
    bank_tx = raw["Bank Transactions"].copy()
    bank_tx.columns = [str(c).strip() for c in bank_tx.columns]
    if "Date" in bank_tx.columns and "Amount (TZS)" in bank_tx.columns:
        bank_tx["Date"] = bank_tx["Date"].astype(str).str.strip()
        bank_tx = bank_tx[bank_tx["Date"].notna() & ~bank_tx["Date"].isin(["", "nan", "None", "#N/A"])].copy()
        bank_tx["Amount_num"] = parse_tzs(bank_tx["Amount (TZS)"])
        bank_tx["Date_dt"] = bank_tx["Date"].apply(parse_mixed_date)
    if "Account Number" in bank_tx.columns:
        bank_tx["Account Number"] = bank_tx["Account Number"].astype(str).str.strip().str.replace(r"\.0$", "", regex=True)
        if not bank_accounts.empty and "Account Number" in bank_accounts.columns:
            acct_map = bank_accounts[["Account Number", "Group Name"]].drop_duplicates()
            bank_tx = bank_tx.merge(acct_map, on="Account Number", how="left")

    return {
        "Users": users,
        "Deposits": deposits,
        "Loans": loans,
        "Bank Accounts": bank_accounts,
        "Bank Transactions": bank_tx,
    }


# ---------------------------------------------------------------------------
# Page Header (matches CatchViz styling)
# ---------------------------------------------------------------------------
st.markdown(
    """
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
    <h1 class="h1-custom">Restricted</h1>
    <h2 class="h2-custom">Credit and Savings Groups</h2>
    """,
    unsafe_allow_html=True,
)

sheet_id = os.environ.get("CSG_SHEET_ID", DEFAULT_SHEET_ID).strip()

# Sidebar refresh
st.sidebar.header("Filters ⚙️")
if st.sidebar.button("🔄 Refresh Sheet Data"):
    st.cache_data.clear()
    st.rerun()

try:
    data = load_csg_data(sheet_id)
except Exception as e:
    st.error(
        "Unable to load the Credit & Savings Google Sheet. "
        "If the spreadsheet is private, either set the `GOOGLE_SERVICE_ACCOUNT_JSON` environment variable "
        "(with `gspread` and `google-auth` installed) or enable link-sharing (Viewer) on the sheet."
    )
    st.exception(e)
    st.stop()

users_df = data["Users"]
deposits_df = data["Deposits"]
loans_df = data["Loans"]
bank_accounts_df = data["Bank Accounts"]
bank_tx_df = data["Bank Transactions"]

if users_df.empty:
    st.warning("No member records were found in the Users sheet.")
    st.stop()

# ---------------------------------------------------------------------------
# Sidebar Filters
# ---------------------------------------------------------------------------
all_geos = sorted([g for g in users_df["Geography"].unique() if g])
selected_geos = st.sidebar.multiselect("Geography:", options=all_geos, default=all_geos, key="csg_geo")

geo_filtered = users_df[users_df["Geography"].isin(selected_geos)] if selected_geos else users_df.iloc[0:0]
all_villages = sorted([v for v in geo_filtered["Village Name"].unique() if v])
selected_villages = st.sidebar.multiselect("Village:", options=all_villages, default=all_villages, key="csg_village")

village_filtered = geo_filtered[geo_filtered["Village Name"].isin(selected_villages)] if selected_villages else geo_filtered.iloc[0:0]
all_groups = sorted([g for g in village_filtered["Group Name"].unique() if g])
selected_groups = st.sidebar.multiselect("Group:", options=all_groups, default=all_groups, key="csg_group")

all_genders = sorted([g for g in users_df["Gender"].unique() if g])
selected_genders = st.sidebar.multiselect("Gender:", options=all_genders, default=all_genders, key="csg_gender")

# Apply filters
f_users = users_df[
    users_df["Geography"].isin(selected_geos)
    & users_df["Village Name"].isin(selected_villages)
    & users_df["Group Name"].isin(selected_groups)
    & users_df["Gender"].isin(selected_genders)
].copy()

valid_member_ids = set(f_users["Member ID"])
f_deposits = deposits_df[
    deposits_df["Group"].isin(selected_groups)
    & (deposits_df["Member ID"].isin(valid_member_ids) if len(selected_genders) < len(all_genders) else True)
].copy()

f_loans = loans_df[
    loans_df["Group"].isin(selected_groups)
    & (loans_df["Member ID"].isin(valid_member_ids) if len(selected_genders) < len(all_genders) else True)
].copy()

f_bank_accounts = bank_accounts_df[bank_accounts_df["Group Name"].isin(selected_groups)].copy()
f_bank_tx = (
    bank_tx_df[bank_tx_df["Group Name"].isin(selected_groups)].copy()
    if "Group Name" in bank_tx_df.columns
    else bank_tx_df.copy()
)

st.markdown(
    f"Showing **{len(f_users):,}** members across **{f_users['Group Name'].nunique()}** group(s) "
    f"in **{f_users['Village Name'].nunique()}** village(s)."
)
st.markdown("---")

if f_users.empty:
    st.warning("No records match the selected filters.")
    st.stop()

# ---------------------------------------------------------------------------
# KPI Metrics
# ---------------------------------------------------------------------------
total_members = len(f_users)
female_count = int((f_users["Gender"] == "F").sum())
female_pct = (female_count / total_members * 100) if total_members else 0.0
total_deposited = f_users["Amount Deposited_num"].sum(min_count=1)
total_loaned = f_users["Amount Loaned_num"].sum(min_count=1)
standing_loans = int(f_users["Has_Unpaid_Loan"].sum())

c1, c2, c3 = st.columns(3)
c1.metric(
    "Total Members",
    f"{total_members:,}",
    f"{female_pct:.1f}% Female",
    delta_color="off",
)
c2.metric(
    "Total Deposited",
    format_tzs_compact(total_deposited),
    help=f"Exact total: {format_tzs(total_deposited)}",
)
c3.metric(
    "Total Loaned",
    format_tzs_compact(total_loaned),
    f"{standing_loans:,} standing loans ({(standing_loans / total_members * 100):.1f}% of members)",
    delta_color="off",
    help=f"Exact total: {format_tzs(total_loaned)}",
)
st.markdown("---")

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------
tab_overview, tab_risk, tab_purpose, tab_demo, tab_tx, tab_bank, tab_registry = st.tabs(
    [
        "📊 Overview & Groups",
        "⚠️ Default & PAR",
        "🌱 Loan Purpose & Diversification",
        "👥 Member Demographics",
        "💰 Deposits & Loans",
        "🏦 Bank Accounts",
        "📋 Member Registry",
    ]
)

# ==================== TAB 1: OVERVIEW & GROUPS ====================
with tab_overview:
    st.subheader("Group Financial Performance")

    group_summary = (
        f_users.groupby(["Village Name", "Group Name"], as_index=False)
        .agg(
            Members=("Member ID", "count"),
            Female=("Gender", lambda s: (s == "F").sum()),
            Male=("Gender", lambda s: (s == "M").sum()),
            Total_Deposited=("Amount Deposited_num", "sum"),
            Total_Loaned=("Amount Loaned_num", "sum"),
            Net_Balance=("Balance_num", "sum"),
            Standing_Loans=("Has_Unpaid_Loan", "sum"),
            Avg_Repayment=("True_Repayment_Pct", "mean"),
        )
        .sort_values("Total_Deposited", ascending=False)
    )
    group_summary["% Female"] = (group_summary["Female"] / group_summary["Members"] * 100).round(1)

    col_a, col_b = st.columns(2)

    with col_a:
        fin_long = group_summary.melt(
            id_vars="Group Name",
            value_vars=["Total_Deposited", "Total_Loaned"],
            var_name="Metric",
            value_name="Amount (TZS)",
        )
        fin_long["Metric"] = fin_long["Metric"].replace(
            {"Total_Deposited": "Total Deposited", "Total_Loaned": "Total Loaned"}
        )
        fig_fin = px.bar(
            fin_long,
            x="Group Name",
            y="Amount (TZS)",
            color="Metric",
            barmode="group",
            title="Total Deposits vs. Total Loans by Group (TZS)",
            color_discrete_map={"Total Deposited": "#2A9D8F", "Total Loaned": "#E76F51"},
        )
        fig_fin.update_layout(xaxis_tickangle=-35, legend_title_text="")
        st.plotly_chart(fig_fin, use_container_width=True)
        st.caption(
            "Compares cumulative member deposits (teal) against total loans issued (coral) for each group. "
            "Groups where loans exceed deposits are actively lending from pooled seed capital or revolving funds."
        )

    with col_b:
        gender_long = group_summary[["Group Name", "Female", "Male"]].melt(
            id_vars="Group Name",
            value_vars=["Female", "Male"],
            var_name="Gender",
            value_name="Member Count",
        )
        fig_gen = px.bar(
            gender_long,
            x="Group Name",
            y="Member Count",
            color="Gender",
            barmode="stack",
            title="Group Membership by Gender",
            labels={"Member Count": "Members"},
            color_discrete_map={"Female": "#457B9D", "Male": "#A8DADC"},
        )
        fig_gen.update_layout(xaxis_tickangle=-35, legend_title_text="")
        st.plotly_chart(fig_gen, use_container_width=True)
        st.caption(
            "Shows total membership size per group split by female and male participants, "
            "highlighting group scale and women's participation across villages."
        )

    st.subheader("Group Summary Table")
    display_group = group_summary.copy()
    for col in ["Total_Deposited", "Total_Loaned", "Net_Balance"]:
        display_group[col] = display_group[col].apply(format_tzs)
    display_group["Avg_Repayment"] = display_group["Avg_Repayment"].apply(
        lambda v: f"{v:.1f}%" if pd.notna(v) else "No Loans"
    )
    display_group = display_group.rename(
        columns={
            "Total_Deposited": "Total Deposited",
            "Total_Loaned": "Total Loaned",
            "Net_Balance": "Net Balance",
            "Standing_Loans": "Standing Loans",
            "Avg_Repayment": "Avg Repayment Rate",
        }
    )
    st.dataframe(display_group, use_container_width=True, hide_index=True)

# ==================== TAB 2: DEFAULT & PORTFOLIO RISK (PAR) ====================
with tab_risk:
    st.subheader("Loan Default & Portfolio at Risk (PAR) by Group")
    st.caption(
        "Every deposit made **after** a member's latest loan date (`Date LL`) is allocated to repaying that loan. "
        "A loan is classified as **Default (Overdue)** once it passes its **Expiration** date (from the `Loans` tab, "
        "normally 6 months from request; plus any optional grace period) with unpaid principal "
        "(`Latest Loan − Post-Loan Payments`) remaining above zero. "
        "**PAR** is the overdue unpaid principal divided by total active unpaid loan principal."
    )

    ctrl1, ctrl2, ctrl3 = st.columns(3)
    with ctrl1:
        par_grace_days = st.slider(
            "Days Past Expiration (PAR threshold):",
            min_value=0,
            max_value=180,
            value=0,
            step=15,
            key="csg_par_grace_days",
            help="0 = any loan past its Expiration date; 30 = PAR-30 (30+ days past expiration); 90 = PAR-90.",
        )
    with ctrl2:
        inactivity_days = st.slider(
            "Inactivity Alert Threshold (days):",
            min_value=15,
            max_value=180,
            value=60,
            step=15,
            key="csg_inactivity_days",
            help="Flags non-expired unpaid loans with no repayment deposit recorded in this many days.",
        )
    with ctrl3:
        ref_date_input = st.date_input(
            "Reference Date:",
            value=pd.Timestamp.today().date(),
            key="csg_ref_date",
        )
    ref_ts = pd.Timestamp(ref_date_input)
    par_label = "PAR (Overdue)" if par_grace_days == 0 else f"PAR-{par_grace_days}"
    default_status_label = "Default (Expired)" if par_grace_days == 0 else f"Default (>{par_grace_days}d past exp)"

    # Allocate all deposits strictly after Date LL and up to Reference Date toward repaying the latest loan
    risk_df = f_users.drop(columns=["Post_Loan_Repaid"], errors="ignore").copy()
    if not deposits_df.empty and "Date_dt" in deposits_df.columns and "Deposit Amount_num" in deposits_df.columns:
        dep_joined = deposits_df[["Member ID", "Date_dt", "Deposit Amount_num"]].merge(
            risk_df[["Member ID", "Date LL_dt"]].drop_duplicates(subset=["Member ID"]),
            on="Member ID",
            how="inner",
        )
        post_dep = (
            dep_joined[
                dep_joined["Date LL_dt"].notna()
                & (dep_joined["Date_dt"] > dep_joined["Date LL_dt"])
                & (dep_joined["Date_dt"] <= ref_ts)
            ]
            .groupby("Member ID", as_index=False)
            .agg(
                Post_Loan_Repaid=("Deposit Amount_num", "sum"),
                Last_Repayment_dt=("Date_dt", "max"),
            )
        )
        risk_df = risk_df.merge(post_dep, on="Member ID", how="left")
    else:
        risk_df["Post_Loan_Repaid"] = 0.0
        risk_df["Last_Repayment_dt"] = pd.NaT

    risk_df["Post_Loan_Repaid"] = risk_df["Post_Loan_Repaid"].fillna(0.0)
    risk_df["Days_Since_Loan"] = (ref_ts - risk_df["Date LL_dt"]).dt.days
    risk_df["Days_Since_Repayment"] = (ref_ts - risk_df["Last_Repayment_dt"]).dt.days
    risk_df["Days_Past_Expiration"] = (ref_ts - risk_df["Latest_Loan_Expiration_dt"]).dt.days

    # Only consider loans already disbursed on or before ref_ts
    has_dated_loan = (
        (risk_df["Latest Loan_num"].fillna(0) > 0)
        & risk_df["Date LL_dt"].notna()
        & (risk_df["Date LL_dt"] <= ref_ts)
    )
    risk_df["Loan_Repaid_Capped"] = np.where(
        has_dated_loan,
        np.minimum(risk_df["Latest Loan_num"].fillna(0.0), risk_df["Post_Loan_Repaid"]),
        0.0,
    )
    risk_df["Unpaid_Balance"] = np.where(
        has_dated_loan,
        np.maximum(0.0, risk_df["Latest Loan_num"].fillna(0.0) - risk_df["Post_Loan_Repaid"]),
        np.where(
            risk_df["Date LL_dt"].isna() & (risk_df["Balance_num"].fillna(0.0) < 0),
            -risk_df["Balance_num"].fillna(0.0),
            0.0,
        ),
    )
    risk_df["Has_Active_Unpaid_Loan"] = risk_df["Unpaid_Balance"] > 0
    if par_grace_days == 0:
        past_threshold = risk_df["Days_Past_Expiration"] > 0
    else:
        past_threshold = risk_df["Days_Past_Expiration"] >= par_grace_days

    risk_df["Is_Matured"] = has_dated_loan & risk_df["Latest_Loan_Expiration_dt"].notna() & past_threshold
    risk_df["Is_Default"] = risk_df["Is_Matured"] & risk_df["Has_Active_Unpaid_Loan"]
    risk_df["Days_Overdue"] = np.where(
        risk_df["Is_Default"],
        risk_df["Days_Past_Expiration"].clip(lower=0),
        np.nan,
    )
    risk_df["Is_Legacy_Loan"] = (
        risk_df["Has_Active_Unpaid_Loan"]
        & risk_df["Date LL_dt"].isna()
        & (risk_df["Initial Loan_num"].fillna(0) > 0)
    )
    no_repayment_yet = risk_df["Last_Repayment_dt"].isna()
    risk_df["Is_Inactive_At_Risk"] = (
        risk_df["Has_Active_Unpaid_Loan"]
        & (~risk_df["Is_Default"])
        & (~risk_df["Is_Legacy_Loan"])
        & (
            (no_repayment_yet & (risk_df["Days_Since_Loan"] >= inactivity_days))
            | (risk_df["Days_Since_Repayment"] >= inactivity_days)
        )
    )
    risk_df["Post_Loan_Repay_Pct"] = np.where(
        has_dated_loan & (risk_df["Latest Loan_num"] > 0),
        (risk_df["Loan_Repaid_Capped"] / risk_df["Latest Loan_num"] * 100.0).clip(0.0, 100.0),
        np.nan,
    )

    risk_df["Risk Status"] = np.select(
        [
            risk_df["Is_Default"],
            risk_df["Is_Legacy_Loan"],
            risk_df["Is_Inactive_At_Risk"],
            risk_df["Has_Active_Unpaid_Loan"],
        ],
        [
            default_status_label,
            "Legacy Loan (No Date)",
            f"At Risk (Inactive ≥{inactivity_days}d)",
            "Current Unpaid Loan",
        ],
        default="Cleared / No Loan",
    )

    # --- Portfolio-level KPIs ---
    matured_count = int(risk_df["Is_Matured"].sum())
    default_count = int(risk_df["Is_Default"].sum())
    borrower_default_rate = (default_count / matured_count * 100) if matured_count > 0 else np.nan

    total_outstanding = risk_df.loc[risk_df["Has_Active_Unpaid_Loan"], "Unpaid_Balance"].sum()
    overdue_balance = risk_df.loc[risk_df["Is_Default"], "Unpaid_Balance"].sum()
    matured_principal = risk_df.loc[risk_df["Is_Matured"], "Latest Loan_num"].sum()

    par_pct = (overdue_balance / total_outstanding * 100) if total_outstanding > 0 else np.nan
    matured_val_default_pct = (overdue_balance / matured_principal * 100) if matured_principal > 0 else np.nan
    inactive_count = int(risk_df["Is_Inactive_At_Risk"].sum())

    rk1, rk2, rk3 = st.columns(3)
    rk1.metric(
        par_label,
        f"{par_pct:.1f}%" if pd.notna(par_pct) else "N/A",
        f"{format_tzs_compact(overdue_balance)} of {format_tzs_compact(total_outstanding)} overdue",
        delta_color="off",
        help=(
            f"Overdue unpaid principal ({format_tzs(overdue_balance)}) divided by "
            f"total active unpaid loan principal ({format_tzs(total_outstanding)})."
        ),
    )
    rk2.metric(
        "Borrower Default Rate",
        f"{borrower_default_rate:.1f}%" if pd.notna(borrower_default_rate) else "N/A",
        f"{default_count:,} of {matured_count:,} expired loans",
        delta_color="off",
        help="Share of expired loans whose post-loan payments have not yet covered the latest loan.",
    )
    rk3.metric(
        f"At Risk (Inactive ≥{inactivity_days}d)",
        f"{inactive_count:,}",
        "non-expired unpaid loans",
        delta_color="off",
        help="Non-expired unpaid loans with no post-loan repayment deposit recorded for at least the inactivity threshold.",
    )

    st.markdown("---")

    # --- Per-Group Risk Summary ---
    risk_df["_standing_outstanding"] = np.where(risk_df["Has_Active_Unpaid_Loan"], risk_df["Unpaid_Balance"], 0.0)
    risk_df["_overdue_balance"] = np.where(risk_df["Is_Default"], risk_df["Unpaid_Balance"], 0.0)
    risk_df["_matured_principal"] = np.where(risk_df["Is_Matured"], risk_df["Latest Loan_num"].fillna(0.0), 0.0)
    risk_df["_matured_repay_pct"] = np.where(risk_df["Is_Matured"], risk_df["Post_Loan_Repay_Pct"], np.nan)

    grp_risk = risk_df.groupby(["Village Name", "Group Name"], as_index=False).agg(
        Standing_Loans=("Has_Active_Unpaid_Loan", "sum"),
        Matured_Borrowers=("Is_Matured", "sum"),
        Defaulted_Borrowers=("Is_Default", "sum"),
        Total_Outstanding=("_standing_outstanding", "sum"),
        Overdue_Balance=("_overdue_balance", "sum"),
        Matured_Principal=("_matured_principal", "sum"),
        At_Risk_Inactive=("Is_Inactive_At_Risk", "sum"),
        Avg_Days_Overdue=("Days_Overdue", "mean"),
        Avg_Post_Loan_Repaid_Pct=("_matured_repay_pct", "mean"),
    )
    grp_risk["Borrower_Default_Rate_Pct"] = np.where(
        grp_risk["Matured_Borrowers"] > 0,
        grp_risk["Defaulted_Borrowers"] / grp_risk["Matured_Borrowers"] * 100,
        np.nan,
    )
    grp_risk["PAR_Pct"] = np.where(
        grp_risk["Total_Outstanding"] > 0,
        grp_risk["Overdue_Balance"] / grp_risk["Total_Outstanding"] * 100,
        np.nan,
    )
    grp_risk["Matured_Value_Default_Pct"] = np.where(
        grp_risk["Matured_Principal"] > 0,
        grp_risk["Overdue_Balance"] / grp_risk["Matured_Principal"] * 100,
        np.nan,
    )
    grp_risk = grp_risk.sort_values(["PAR_Pct", "Overdue_Balance"], ascending=[False, False], na_position="last")

    rc1, rc2 = st.columns(2)

    with rc1:
        rate_plot_df = grp_risk[["Group Name", "PAR_Pct", "Borrower_Default_Rate_Pct"]].melt(
            id_vars="Group Name",
            value_vars=["PAR_Pct", "Borrower_Default_Rate_Pct"],
            var_name="Metric",
            value_name="Rate (%)",
        )
        rate_plot_df["Metric"] = rate_plot_df["Metric"].replace(
            {
                "PAR_Pct": f"{par_label} (%)",
                "Borrower_Default_Rate_Pct": "Borrower Default Rate (%)",
            }
        )
        fig_par = px.bar(
            rate_plot_df.dropna(subset=["Rate (%)"]),
            x="Group Name",
            y="Rate (%)",
            color="Metric",
            barmode="group",
            title=f"{par_label} & Borrower Default Rate by Group (%)",
            color_discrete_map={
                f"{par_label} (%)": "#D62828",
                "Borrower Default Rate (%)": "#F77F00",
            },
        )
        fig_par.update_layout(xaxis_tickangle=-35, yaxis_range=[0, 105], legend_title_text="")
        st.plotly_chart(fig_par, use_container_width=True)
        st.caption(
            f"**{par_label}** (red) measures the share of active unpaid loan *value* past its Expiration date "
            f"(+{par_grace_days}d grace), while **Borrower Default Rate** (orange) measures the share of expired *borrowers* "
            "still carrying unpaid principal. When PAR exceeds the borrower rate, larger loans are disproportionately overdue."
        )

    with rc2:
        active_risk = risk_df[risk_df["Has_Active_Unpaid_Loan"]].copy()
        if not active_risk.empty:
            port_by_grp = (
                active_risk.groupby(["Group Name", "Risk Status"], as_index=False)["Unpaid_Balance"]
                .sum()
            )
            fig_port = px.bar(
                port_by_grp,
                x="Group Name",
                y="Unpaid_Balance",
                color="Risk Status",
                barmode="stack",
                title="Outstanding Loan Portfolio by Risk Status & Group (TZS)",
                labels={"Unpaid_Balance": "Unpaid Loan Principal (TZS)"},
                color_discrete_map={
                    default_status_label: "#D62828",
                    "Legacy Loan (No Date)": "#6D597A",
                    f"At Risk (Inactive ≥{inactivity_days}d)": "#F77F00",
                    "Current Unpaid Loan": "#2A9D8F",
                },
            )
            fig_port.update_layout(xaxis_tickangle=-35, legend_title_text="")
            st.plotly_chart(fig_port, use_container_width=True)
            st.caption(
                "Breaks down each group's total unpaid loan balance (TZS) by risk tier. "
                "This shows where the largest monetary exposure is concentrated—even if a group has a low default percentage."
            )
        else:
            st.info("No standing loans for the selected filters.")

    st.subheader("Per-Group Default & PAR Summary")
    disp_risk = grp_risk[
        [
            "Village Name",
            "Group Name",
            "Standing_Loans",
            "Matured_Borrowers",
            "Defaulted_Borrowers",
            "Borrower_Default_Rate_Pct",
            "Total_Outstanding",
            "Overdue_Balance",
            "PAR_Pct",
            "Matured_Value_Default_Pct",
            "Avg_Days_Overdue",
            "Avg_Post_Loan_Repaid_Pct",
        ]
    ].copy()
    disp_risk["Borrower_Default_Rate_Pct"] = disp_risk["Borrower_Default_Rate_Pct"].apply(
        lambda v: f"{v:.1f}%" if pd.notna(v) else "No Matured"
    )
    disp_risk["PAR_Pct"] = disp_risk["PAR_Pct"].apply(lambda v: f"{v:.1f}%" if pd.notna(v) else "0.0%")
    disp_risk["Matured_Value_Default_Pct"] = disp_risk["Matured_Value_Default_Pct"].apply(
        lambda v: f"{v:.1f}%" if pd.notna(v) else "No Matured"
    )
    disp_risk["Total_Outstanding"] = disp_risk["Total_Outstanding"].apply(format_tzs)
    disp_risk["Overdue_Balance"] = disp_risk["Overdue_Balance"].apply(format_tzs)
    disp_risk["Avg_Days_Overdue"] = disp_risk["Avg_Days_Overdue"].apply(
        lambda v: f"{v:.0f} d" if pd.notna(v) else "—"
    )
    disp_risk["Avg_Post_Loan_Repaid_Pct"] = disp_risk["Avg_Post_Loan_Repaid_Pct"].apply(
        lambda v: f"{v:.1f}%" if pd.notna(v) else "—"
    )
    disp_risk = disp_risk.rename(
        columns={
            "Standing_Loans": "Unpaid Loans",
            "Matured_Borrowers": "Expired",
            "Defaulted_Borrowers": "Defaulted",
            "Borrower_Default_Rate_Pct": "Borrower Default %",
            "Total_Outstanding": "Outstanding (TZS)",
            "Overdue_Balance": "Overdue (TZS)",
            "PAR_Pct": par_label,
            "Matured_Value_Default_Pct": "Expired Val Default %",
            "Avg_Days_Overdue": "Avg Days Overdue",
            "Avg_Post_Loan_Repaid_Pct": "Post-Loan Repaid %",
        }
    )
    st.dataframe(disp_risk, use_container_width=True, hide_index=True)

    # --- Overdue & At-Risk Borrowers Watchlist ---
    st.subheader("Overdue & At-Risk Borrowers Watchlist")
    watchlist = risk_df[risk_df["Is_Default"] | risk_df["Is_Inactive_At_Risk"] | risk_df["Is_Legacy_Loan"]].copy()
    if not watchlist.empty:
        watchlist = watchlist.sort_values(
            ["Is_Default", "Days_Overdue", "Unpaid_Balance"],
            ascending=[False, False, False],
            na_position="last",
        )
        watch_disp = watchlist[
            [
                "Member ID",
                "Full Name",
                "Village Name",
                "Group Name",
                "Risk Status",
                "Date LL",
                "Latest_Loan_Expiration",
                "Days_Overdue",
                "Latest Loan",
                "Post_Loan_Repaid",
                "Unpaid_Balance",
                "Date LD",
            ]
        ].copy()
        watch_disp["Post_Loan_Repaid"] = watch_disp["Post_Loan_Repaid"].apply(format_tzs)
        watch_disp["Unpaid_Balance"] = watch_disp["Unpaid_Balance"].apply(format_tzs)
        watch_disp = watch_disp.rename(
            columns={
                "Date LL": "Last Loan Date",
                "Latest_Loan_Expiration": "Expiration Date",
                "Days_Overdue": "Days Overdue",
                "Post_Loan_Repaid": "Post-Loan Repaid",
                "Unpaid_Balance": "Unpaid Principal",
                "Date LD": "Last Deposit Date",
            }
        )
        st.dataframe(watch_disp, use_container_width=True, hide_index=True)

        watch_csv = watch_disp.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇️ Download Overdue Watchlist (CSV)",
            data=watch_csv,
            file_name=f"csg_overdue_watchlist_par{par_grace_days}.csv",
            mime="text/csv",
        )
    else:
        st.success("No overdue or at-risk borrowers under the current filters and thresholds.")

# ==================== TAB 3: LOAN PURPOSE & LIVELIHOOD DIVERSIFICATION ====================
with tab_purpose:
    st.subheader("Loan Purposes & Livelihood Diversification")
    st.caption(
        "Tracks which activities members prefer to borrow for, and whether members with a "
        "**fishery-dependent primary livelihood** (`FISHERIES AND MARINE RESOURCES`) borrow for "
        "alternative livelihoods rather than extractive fishing. **Seaweed farming/products** and "
        "**fish processing** are classified as **Alternative / Non-Fishing** livelihoods."
    )

    if f_loans.empty:
        st.info("No loan records available for the selected filters.")
    else:
        # Join loans with member livelihood & gender from Users
        member_meta = users_df[["Member ID", "Gender", "Primary Livelihood", "Education Level"]].drop_duplicates(
            subset=["Member ID"]
        )
        lp_df = f_loans.merge(member_meta, on="Member ID", how="left")
        lp_df["Primary Livelihood"] = (
            lp_df["Primary Livelihood"].fillna("").astype(str).str.strip().replace({"": "Unspecified"})
        )
        lp_df["Reason for Loan"] = (
            lp_df["Reason for Loan"].fillna("").astype(str).str.strip().replace({"": "Unspecified"})
        )
        lp_df["Livelihood Group"] = lp_df["Primary Livelihood"].apply(
            lambda v: "Unspecified"
            if v == "Unspecified"
            else ("Fishery-Dependent" if is_fishery_livelihood(v) else "Non-Fishery Livelihood")
        )
        lp_df["Loan Category"] = lp_df["Reason for Loan"].apply(classify_loan_purpose)

        # --- KPIs ---
        total_loan_n = len(lp_df)
        total_loan_tzs = lp_df["Loan Received_num"].sum()
        top_reason_series = lp_df[lp_df["Reason for Loan"] != "Unspecified"]["Reason for Loan"].value_counts()
        top_reason = top_reason_series.index[0] if not top_reason_series.empty else "N/A"
        top_reason_pct = (top_reason_series.iloc[0] / total_loan_n * 100) if not top_reason_series.empty else 0.0

        fisher_loans = lp_df[lp_df["Livelihood Group"] == "Fishery-Dependent"]
        fisher_n = len(fisher_loans)
        fisher_tzs = fisher_loans["Loan Received_num"].sum()
        fisher_alt_n = int((fisher_loans["Loan Category"] == "Alternative / Non-Fishing").sum())
        fisher_alt_tzs = fisher_loans.loc[
            fisher_loans["Loan Category"] == "Alternative / Non-Fishing", "Loan Received_num"
        ].sum()
        fisher_div_pct = (fisher_alt_n / fisher_n * 100) if fisher_n > 0 else np.nan
        fisher_div_tzs_pct = (fisher_alt_tzs / fisher_tzs * 100) if fisher_tzs > 0 else np.nan

        pk1, pk2, pk3 = st.columns(3)
        pk1.metric(
            "Most Preferred Activity",
            top_reason,
            f"{top_reason_pct:.1f}% of {total_loan_n:,} loans ({format_tzs_compact(total_loan_tzs)})",
            delta_color="off",
        )
        pk2.metric(
            "Loans to Fishers",
            f"{fisher_n:,}",
            format_tzs_compact(fisher_tzs),
            delta_color="off",
            help=f"Loans taken by members with a fishery-dependent primary livelihood ({format_tzs(fisher_tzs)}).",
        )
        pk3.metric(
            "Fisher Diversification Rate",
            f"{fisher_div_pct:.1f}%" if pd.notna(fisher_div_pct) else "N/A",
            f"{fisher_div_tzs_pct:.1f}% by TZS" if pd.notna(fisher_div_tzs_pct) else "No fisher loans",
            delta_color="off",
            help="Share of loans to fishery-dependent members used for Alternative / Non-Fishing activities (including seaweed farming and fish processing).",
        )

        st.markdown("---")

        # --- What people prefer to borrow for ---
        st.subheader("What Activities Do Members Borrow For?")
        reason_summary = (
            lp_df.groupby(["Reason for Loan", "Loan Category"], as_index=False)
            .agg(
                Loans=("Loan ID", "count"),
                Borrowers=("Member ID", "nunique"),
                Total_TZS=("Loan Received_num", "sum"),
                Avg_TZS=("Loan Received_num", "mean"),
            )
            .sort_values("Loans", ascending=True)
        )

        pcol1, pcol2 = st.columns(2)
        with pcol1:
            fig_r_cnt = px.bar(
                reason_summary,
                x="Loans",
                y="Reason for Loan",
                color="Loan Category",
                orientation="h",
                text="Loans",
                title="Preferred Loan Activities (by Number of Loans)",
                labels={"Loans": "Number of Loans", "Reason for Loan": ""},
                color_discrete_map={
                    "Alternative / Non-Fishing": "#2A9D8F",
                    "Fishing-Related": "#E76F51",
                    "Unspecified": "#999999",
                },
            )
            fig_r_cnt.update_traces(textposition="outside")
            fig_r_cnt.update_layout(legend_title_text="")
            st.plotly_chart(fig_r_cnt, use_container_width=True)
            st.caption(
                "Ranks stated loan purposes by how frequently members borrow for them. "
                "Teal bars indicate alternative livelihoods (including seaweed and fish processing); coral bars indicate direct fishing."
            )

        with pcol2:
            fig_r_val = px.bar(
                reason_summary.sort_values("Total_TZS", ascending=True),
                x="Total_TZS",
                y="Reason for Loan",
                color="Loan Category",
                orientation="h",
                title="Preferred Loan Activities (by Total Amount Loaned, TZS)",
                labels={"Total_TZS": "Total Loaned (TZS)", "Reason for Loan": ""},
                hover_data={"Avg_TZS": ":,.0f", "Borrowers": True},
                color_discrete_map={
                    "Alternative / Non-Fishing": "#2A9D8F",
                    "Fishing-Related": "#E76F51",
                    "Unspecified": "#999999",
                },
            )
            fig_r_val.update_layout(legend_title_text="")
            st.plotly_chart(fig_r_val, use_container_width=True)
            st.caption(
                "Shows total capital (TZS) disbursed per activity. Hover over any bar to inspect the average loan size "
                "and number of unique borrowers behind each category."
            )

        # --- Livelihood -> Loan Purpose Flow (Sankey) ---
        st.subheader("Primary Livelihood → Loan Activity Flow")
        weight_mode = st.radio(
            "Weight flow by:",
            options=["Number of Loans", "Total Loan Amount (TZS)"],
            horizontal=True,
            key="csg_sankey_weight",
        )
        weight_col = "Loan ID" if weight_mode == "Number of Loans" else "Loan Received_num"
        weight_agg = "count" if weight_mode == "Number of Loans" else "sum"

        left_nodes = sorted(lp_df["Primary Livelihood"].unique().tolist())
        mid_nodes = sorted(lp_df["Reason for Loan"].unique().tolist())
        right_nodes = sorted(lp_df["Loan Category"].unique().tolist())

        # Prefix internally so identical names across stages don't merge nodes
        node_keys = (
            [f"L::{n}" for n in left_nodes]
            + [f"M::{n}" for n in mid_nodes]
            + [f"R::{n}" for n in right_nodes]
        )
        node_labels = left_nodes + mid_nodes + right_nodes
        node_colors = (
            ["#E76F51" if is_fishery_livelihood(n) else "#457B9D" for n in left_nodes]
            + ["#F4A261" for _ in mid_nodes]
            + [
                "#2A9D8F" if n == "Alternative / Non-Fishing" else ("#D62828" if n == "Fishing-Related" else "#999999")
                for n in right_nodes
            ]
        )
        idx_map = {k: i for i, k in enumerate(node_keys)}

        link1 = lp_df.groupby(["Primary Livelihood", "Reason for Loan"], as_index=False).agg(val=(weight_col, weight_agg))
        link2 = lp_df.groupby(["Reason for Loan", "Loan Category"], as_index=False).agg(val=(weight_col, weight_agg))

        sources = (
            [idx_map[f"L::{r}"] for r in link1["Primary Livelihood"]]
            + [idx_map[f"M::{r}"] for r in link2["Reason for Loan"]]
        )
        targets = (
            [idx_map[f"M::{r}"] for r in link1["Reason for Loan"]]
            + [idx_map[f"R::{r}"] for r in link2["Loan Category"]]
        )
        values = link1["val"].tolist() + link2["val"].tolist()

        fig_sankey = go.Figure(
            data=[
                go.Sankey(
                    node=dict(
                        pad=18,
                        thickness=20,
                        line=dict(color="white", width=0.5),
                        label=node_labels,
                        color=node_colors,
                    ),
                    link=dict(source=sources, target=targets, value=values),
                )
            ]
        )
        fig_sankey.update_layout(
            title_text=f"Primary Livelihood → Loan Purpose → Diversification ({weight_mode})",
            height=420,
        )
        st.plotly_chart(fig_sankey, use_container_width=True)
        st.caption(
            "Read left to right: a member's **Primary Livelihood** (left, with fishery-dependent members in coral) "
            "flows into the **activity they borrowed for** (middle) and whether that loan supports an "
            "**Alternative / Non-Fishing** livelihood (right). Toggle above to weight flows by loan count or TZS."
        )

        # --- Cross-tab by Primary Livelihood ---
        st.subheader("Loan Purposes by Primary Livelihood")
        livelihood_xtab = (
            lp_df.groupby(["Primary Livelihood", "Reason for Loan", "Loan Category"], as_index=False)
            .agg(Loans=("Loan ID", "count"), Total_TZS=("Loan Received_num", "sum"))
        )
        fig_xtab = px.bar(
            livelihood_xtab,
            x="Primary Livelihood",
            y="Loans",
            color="Reason for Loan",
            barmode="stack",
            title="Number of Loans by Member Primary Livelihood & Loan Reason",
            labels={"Loans": "Number of Loans", "Primary Livelihood": ""},
        )
        fig_xtab.update_layout(xaxis_tickangle=-20, legend_title_text="Reason for Loan")
        st.plotly_chart(fig_xtab, use_container_width=True)
        st.caption(
            "Compares loan purposes across each member livelihood group, making it easy to see whether "
            "fishery-dependent members choose different activities than retail, handcraft, or agricultural members."
        )

        # --- Fishery-Dependent Borrowers Spotlight ---
        st.subheader("Fishery-Dependent Borrowers Spotlight")
        unspec_n = int((lp_df["Livelihood Group"] == "Unspecified").sum())
        if unspec_n > 0:
            st.caption(
                f"Note: {unspec_n:,} of {total_loan_n:,} loans belong to members with a blank `Primary Livelihood` "
                "in the `Users` tab and are shown under **Unspecified** above."
            )

        if not fisher_loans.empty:
            fisher_disp = fisher_loans[
                [
                    "Loan ID",
                    "Date",
                    "Member ID",
                    "Full Name",
                    "Gender",
                    "Village",
                    "Group",
                    "Loan Received",
                    "Reason for Loan",
                    "Loan Category",
                ]
            ].copy()
            st.dataframe(fisher_disp, use_container_width=True, hide_index=True)

            fisher_csv = fisher_disp.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="⬇️ Download Fishery-Dependent Loans (CSV)",
                data=fisher_csv,
                file_name="csg_fishery_dependent_loans.csv",
                mime="text/csv",
            )
        else:
            st.info("No loans recorded for members with a fishery-dependent primary livelihood under the current filters.")

# ==================== TAB 4: MEMBER DEMOGRAPHICS ====================
with tab_demo:
    col1, col2 = st.columns(2)

    with col1:
        edu_df = f_users[f_users["Education Level"] != ""].copy()
        if not edu_df.empty:
            edu_counts = edu_df.groupby(["Education Level", "Gender"], as_index=False).size()
            fig_edu = px.bar(
                edu_counts,
                x="Education Level",
                y="size",
                color="Gender",
                barmode="stack",
                title="Members by Education Level & Gender",
                labels={"size": "Members"},
                color_discrete_map={"F": "#457B9D", "M": "#A8DADC"},
            )
            st.plotly_chart(fig_edu, use_container_width=True)
            st.caption(
                "Shows the formal education background of group members by gender, "
                "helping tailor financial literacy and bookkeeping support."
            )
        else:
            st.info("No education level data available for the selected filters.")

    with col2:
        liv_df = f_users[f_users["Primary Livelihood"] != ""].copy()
        if not liv_df.empty:
            liv_counts = (
                liv_df.groupby("Primary Livelihood", as_index=False)
                .size()
                .sort_values("size", ascending=True)
            )
            fig_liv = px.bar(
                liv_counts,
                x="size",
                y="Primary Livelihood",
                orientation="h",
                title="Members by Primary Livelihood",
                labels={"size": "Members", "Primary Livelihood": ""},
                color_discrete_sequence=["#2A9D8F"],
            )
            st.plotly_chart(fig_liv, use_container_width=True)
            st.caption(
                "Displays the primary economic activities members rely on before or alongside group loans, "
                "indicating the share of fishery-dependent vs. non-fishery livelihoods."
            )
        else:
            st.info("No primary livelihood data available for the selected filters.")

    col3, col4 = st.columns(2)

    with col3:
        repay_df = f_users.dropna(subset=["True_Repayment_Pct"])
        if not repay_df.empty:
            fig_rep = px.histogram(
                repay_df,
                x="True_Repayment_Pct",
                nbins=20,
                color="Gender",
                title="Distribution of Latest-Loan Repayment Progress (%)",
                labels={"True_Repayment_Pct": "Post-Loan Repayment Progress (%)"},
                color_discrete_map={"F": "#457B9D", "M": "#A8DADC"},
            )
            st.plotly_chart(fig_rep, use_container_width=True)
            st.caption(
                "Shows how much of each borrower's latest loan has been repaid by payments made *after* the loan date "
                "(`min(100%, Post-Loan Payments / Latest Loan)`), independent of prior savings."
            )
        else:
            st.info("No loan repayment records available for the selected filters.")

    with col4:
        loan_status = pd.DataFrame(
            {
                "Status": ["Standing Loan", "No Standing Loan"],
                "Members": [standing_loans, total_members - standing_loans],
            }
        )
        fig_status = px.pie(
            loan_status,
            names="Status",
            values="Members",
            hole=0.45,
            title="Current Loan Status",
            color="Status",
            color_discrete_map={"Standing Loan": "#E76F51", "No Standing Loan": "#2A9D8F"},
        )
        st.plotly_chart(fig_status, use_container_width=True)
        st.caption(
            "Proportion of members currently carrying a negative balance (`Standing Loan`) versus those "
            "who are debt-free or eligible for a new loan."
        )

# ==================== TAB 3: DEPOSITS & LOANS ====================
with tab_tx:
    sub_col1, sub_col2 = st.columns(2)

    with sub_col1:
        st.subheader("Deposits Activity")
        st.metric(
            "Recorded Deposit Transactions",
            f"{len(f_deposits):,}",
            format_tzs_compact(f_deposits["Deposit Amount_num"].sum()) if not f_deposits.empty else "TSh 0",
            delta_color="off",
        )
        dep_valid = f_deposits.dropna(subset=["Date_dt", "Deposit Amount_num"])
        if not dep_valid.empty:
            dep_ts = (
                dep_valid.groupby(["Date_dt", "Group"], as_index=False)["Deposit Amount_num"]
                .sum()
                .sort_values("Date_dt")
            )
            fig_dep_ts = px.bar(
                dep_ts,
                x="Date_dt",
                y="Deposit Amount_num",
                color="Group",
                title="Deposits Over Time by Group (TZS)",
                labels={"Date_dt": "Date", "Deposit Amount_num": "Deposit Amount (TZS)"},
            )
            st.plotly_chart(fig_dep_ts, use_container_width=True)
            st.caption(
                "Tracks when cash deposits (both savings and loan repayments) were recorded, "
                "colored by group to highlight collection dates and contribution volume."
            )
        else:
            st.info("No deposit transactions for the selected filters.")

    with sub_col2:
        st.subheader("Loans Activity")
        st.metric(
            "Recorded Loan Disbursements",
            f"{len(f_loans):,}",
            format_tzs_compact(f_loans["Loan Received_num"].sum()) if not f_loans.empty else "TSh 0",
            delta_color="off",
        )
        loan_valid = f_loans.dropna(subset=["Date_dt", "Loan Received_num"])
        if not loan_valid.empty:
            loan_ts = (
                loan_valid.groupby(["Date_dt", "Group"], as_index=False)["Loan Received_num"]
                .sum()
                .sort_values("Date_dt")
            )
            fig_loan_ts = px.bar(
                loan_ts,
                x="Date_dt",
                y="Loan Received_num",
                color="Group",
                title="Loans Disbursed Over Time by Group (TZS)",
                labels={"Date_dt": "Date", "Loan Received_num": "Loan Amount (TZS)"},
            )
            st.plotly_chart(fig_loan_ts, use_container_width=True)
            st.caption(
                "Shows the timing and total value of loan disbursements across groups, "
                "making lending cycles and peak credit demand easy to spot."
            )
        else:
            st.info("No loan records for the selected filters.")

    if not f_loans.empty and "Reason for Loan" in f_loans.columns:
        reason_df = (
            f_loans[f_loans["Reason for Loan"] != ""]
            .groupby("Reason for Loan", as_index=False)
            .agg(Loans=("Loan ID", "count"), Total_Amount=("Loan Received_num", "sum"))
            .sort_values("Total_Amount", ascending=True)
        )
        if not reason_df.empty:
            fig_reason = px.bar(
                reason_df,
                x="Total_Amount",
                y="Reason for Loan",
                orientation="h",
                text="Loans",
                title="Loan Volume by Purpose (TZS, labeled with loan count)",
                labels={"Total_Amount": "Total Loaned (TZS)", "Reason for Loan": ""},
                color_discrete_sequence=["#E76F51"],
            )
            fig_reason.update_traces(texttemplate="%{text} loans", textposition="outside")
            st.plotly_chart(fig_reason, use_container_width=True)
            st.caption(
                "Summarizes total TZS lent by stated purpose, with the number of individual loans labeled at the end of each bar."
            )

    with st.expander("View Deposit Transactions Table"):
        dep_cols = [c for c in ["Deposit ID", "Date", "Member ID", "Full Name", "Village", "Group", "Deposit Amount", "Deposit Type"] if c in f_deposits.columns]
        st.dataframe(f_deposits[dep_cols], use_container_width=True, hide_index=True)

    with st.expander("View Loan Transactions Table"):
        loan_cols = [c for c in ["Loan ID", "Date", "Expiration", "Member ID", "Full Name", "Village", "Group", "Loan Received", "Reason for Loan"] if c in f_loans.columns]
        st.dataframe(f_loans[loan_cols], use_container_width=True, hide_index=True)

# ==================== TAB 4: BANK ACCOUNTS ====================
with tab_bank:
    st.subheader("Registered Group Bank Accounts")
    if not f_bank_accounts.empty:
        st.dataframe(f_bank_accounts, use_container_width=True, hide_index=True)
    else:
        st.info("No bank accounts registered for the selected group(s).")

    st.subheader("Bank Transactions")
    if not f_bank_tx.empty:
        tx_dep = f_bank_tx.loc[f_bank_tx["Transaction Type"].str.lower() == "deposit", "Amount_num"].sum()
        tx_wd = f_bank_tx.loc[f_bank_tx["Transaction Type"].str.lower() == "withdraw", "Amount_num"].sum()
        bc1, bc2, bc3 = st.columns(3)
        bc1.metric("Bank Deposits", format_tzs(tx_dep))
        bc2.metric("Bank Withdrawals", format_tzs(tx_wd))
        bc3.metric("Net Bank Flow", format_tzs(tx_dep - tx_wd))

        tx_cols = [
            c
            for c in [
                "Date",
                "Group Name",
                "Bank Name",
                "Account Number",
                "Transaction Type",
                "Amount (TZS)",
                "Name of Person Conducting Transaction",
            ]
            if c in f_bank_tx.columns
        ]
        st.dataframe(f_bank_tx[tx_cols], use_container_width=True, hide_index=True)
    else:
        st.info("No bank transactions recorded for the selected group(s).")

# ==================== TAB 5: MEMBER REGISTRY ====================
with tab_registry:
    st.subheader("Member Registry")
    search_query = st.text_input("Search by Member ID or Full Name:", key="csg_member_search").strip().lower()
    reg_df = f_users.copy()
    if search_query:
        reg_df = reg_df[
            reg_df["Member ID"].str.lower().str.contains(search_query, na=False)
            | reg_df["Full Name"].str.lower().str.contains(search_query, na=False)
        ]

    display_cols = [
        c
        for c in [
            "Member ID",
            "Full Name",
            "Gender",
            "Village Name",
            "Group Name",
            "Education Level",
            "Primary Livelihood",
            "Amount Deposited",
            "Number of Deposits",
            "Amount Loaned",
            "Number of Loans",
            "Balance",
            "Loan Available",
            "Repayment Rate LL",
        ]
        if c in reg_df.columns
    ]
    st.dataframe(reg_df[display_cols], use_container_width=True, hide_index=True)

    csv_bytes = reg_df[display_cols].to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Download Filtered Registry (CSV)",
        data=csv_bytes,
        file_name="credit_and_savings_registry.csv",
        mime="text/csv",
    )
