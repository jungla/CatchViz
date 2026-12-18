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
standing_loans = int(f_users["Has Standing Loan"].sum())
avg_repayment = f_users["Repayment Rate_pct"].mean()

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Members", f"{total_members:,}", f"{female_pct:.1f}% Female")
c2.metric("Total Deposited", format_tzs(total_deposited))
c3.metric("Total Loaned", format_tzs(total_loaned))
c4.metric("Standing Loans", f"{standing_loans:,}", f"{(standing_loans / total_members * 100):.1f}% of members")
c5.metric(
    "Avg Repayment Rate",
    f"{avg_repayment:.1f}%" if pd.notna(avg_repayment) else "N/A",
)
st.markdown("---")

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------
tab_overview, tab_demo, tab_tx, tab_bank, tab_registry = st.tabs(
    [
        "📊 Overview & Groups",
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
            Standing_Loans=("Has Standing Loan", "sum"),
            Avg_Repayment=("Repayment Rate_pct", "mean"),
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

# ==================== TAB 2: MEMBER DEMOGRAPHICS ====================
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
        else:
            st.info("No primary livelihood data available for the selected filters.")

    col3, col4 = st.columns(2)

    with col3:
        repay_df = f_users.dropna(subset=["Repayment Rate_pct"])
        if not repay_df.empty:
            fig_rep = px.histogram(
                repay_df,
                x="Repayment Rate_pct",
                nbins=20,
                color="Gender",
                title="Distribution of Latest-Loan Repayment Rates (%)",
                labels={"Repayment Rate_pct": "Repayment Rate (%)"},
                color_discrete_map={"F": "#457B9D", "M": "#A8DADC"},
            )
            st.plotly_chart(fig_rep, use_container_width=True)
        else:
            st.info("No loan repayment rate records available for the selected filters.")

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

# ==================== TAB 3: DEPOSITS & LOANS ====================
with tab_tx:
    sub_col1, sub_col2 = st.columns(2)

    with sub_col1:
        st.subheader("Deposits Activity")
        st.metric(
            "Recorded Deposit Transactions",
            f"{len(f_deposits):,}",
            format_tzs(f_deposits["Deposit Amount_num"].sum()) if not f_deposits.empty else "TSh 0",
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
        else:
            st.info("No deposit transactions for the selected filters.")

    with sub_col2:
        st.subheader("Loans Activity")
        st.metric(
            "Recorded Loan Disbursements",
            f"{len(f_loans):,}",
            format_tzs(f_loans["Loan Received_num"].sum()) if not f_loans.empty else "TSh 0",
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

    with st.expander("View Deposit Transactions Table"):
        dep_cols = [c for c in ["Deposit ID", "Date", "Member ID", "Full Name", "Village", "Group", "Deposit Amount", "Deposit Type"] if c in f_deposits.columns]
        st.dataframe(f_deposits[dep_cols], use_container_width=True, hide_index=True)

    with st.expander("View Loan Transactions Table"):
        loan_cols = [c for c in ["Loan ID", "Date", "Member ID", "Full Name", "Village", "Group", "Loan Received", "Reason for Loan"] if c in f_loans.columns]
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
