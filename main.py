"""
main.py
=======
KYC Customer Verification & Data Validation System
Main Streamlit application entry point.

Run with:  streamlit run main.py

Author: KYC System
Version: 1.0.0
"""

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import io
import os
from datetime import datetime

# ── Local modules ──────────────────────────────────────
from validation import validate_customer_record
from risk_analysis import analyze_all_customers, get_portfolio_stats
from report_generator import generate_excel_report


# ─────────────────────────────────────────────
#  PAGE CONFIG & GLOBAL STYLES
# ─────────────────────────────────────────────

st.set_page_config(
    page_title="KYC Verification System",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Inject custom CSS ──────────────────────────────────
st.markdown("""
<style>
/* ── Google Font ── */
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@300;400;600;700&display=swap');

/* ── Base ── */
html, body, [class*="css"] {
    font-family: 'IBM Plex Sans', sans-serif;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: #0D1117;
    border-right: 1px solid #21262D;
}
[data-testid="stSidebar"] * { color: #C9D1D9 !important; }
[data-testid="stSidebar"] .stRadio label { color: #8B949E !important; font-size: 0.85rem; }

/* ── Metric cards ── */
[data-testid="stMetricValue"] {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 2rem !important;
    font-weight: 600;
}

/* ── Buttons ── */
.stButton > button {
    background: #1F6FEB;
    color: #FFFFFF;
    border: none;
    border-radius: 6px;
    font-weight: 600;
    letter-spacing: 0.03em;
    transition: background 0.2s;
}
.stButton > button:hover { background: #388BFD; }

/* ── DataFrames ── */
[data-testid="stDataFrame"] { border: 1px solid #21262D !important; border-radius: 8px; }

/* ── Tabs ── */
.stTabs [data-baseweb="tab"] { font-weight: 600; font-size: 0.9rem; }
.stTabs [aria-selected="true"] { color: #1F6FEB; border-bottom-color: #1F6FEB; }

/* ── Cards ── */
.kyc-card {
    background: #161B22;
    border: 1px solid #21262D;
    border-radius: 10px;
    padding: 1.2rem 1.4rem;
    margin-bottom: 1rem;
}
.kyc-card h4 { margin: 0 0 0.4rem; color: #F0F6FC; font-size: 1rem; }
.kyc-card p  { margin: 0; color: #8B949E; font-size: 0.85rem; }

/* ── Risk badges ── */
.badge-high   { background:#FF4444; color:#fff; padding:2px 10px; border-radius:20px; font-size:0.8rem; font-weight:700; }
.badge-medium { background:#FF8C00; color:#fff; padding:2px 10px; border-radius:20px; font-size:0.8rem; font-weight:700; }
.badge-low    { background:#00C851; color:#fff; padding:2px 10px; border-radius:20px; font-size:0.8rem; font-weight:700; }

/* ── Header strip ── */
.page-header {
    background: linear-gradient(135deg, #0D1117 0%, #161B22 100%);
    border: 1px solid #21262D;
    border-radius: 12px;
    padding: 1.5rem 2rem;
    margin-bottom: 1.5rem;
}
.page-header h1 { color: #F0F6FC; margin: 0; font-size: 1.6rem; }
.page-header p  { color: #8B949E; margin: 0.3rem 0 0; font-size: 0.9rem; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
#  SESSION STATE INIT
# ─────────────────────────────────────────────

if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False
if "analyst_name" not in st.session_state:
    st.session_state["analyst_name"] = ""
if "df" not in st.session_state:
    st.session_state["df"] = None
if "validation_results" not in st.session_state:
    st.session_state["validation_results"] = []
if "risk_df" not in st.session_state:
    st.session_state["risk_df"] = None
if "stats" not in st.session_state:
    st.session_state["stats"] = None


# ─────────────────────────────────────────────
#  LOGIN PAGE
# ─────────────────────────────────────────────

DEMO_USERS = {
    "analyst": "kyc2024",
    "admin":   "admin123",
    "demo":    "demo",
}

def login_page():
    st.markdown("""
    <div style="max-width:420px; margin:4rem auto;">
        <div style="text-align:center; margin-bottom:2rem;">
            <div style="font-size:3.5rem;">🛡️</div>
            <h1 style="color:#F0F6FC; margin:0.5rem 0 0; font-size:1.8rem; font-family:'IBM Plex Sans',sans-serif;">
                KYC Verification System
            </h1>
            <p style="color:#8B949E; font-size:0.9rem; margin-top:0.3rem;">
                Compliance & AML Analytics Portal
            </p>
        </div>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("login_form"):
            st.markdown("### Analyst Login")
            username = st.text_input("👤  Username", placeholder="analyst")
            password = st.text_input("🔑  Password", type="password", placeholder="••••••••")
            submitted = st.form_submit_button("Sign In →", use_container_width=True)

            if submitted:
                if username in DEMO_USERS and DEMO_USERS[username] == password:
                    st.session_state["authenticated"] = True
                    st.session_state["analyst_name"] = username.title()
                    st.rerun()
                else:
                    st.error("Invalid credentials. Try demo / demo")

        st.caption("💡 Demo credentials: `demo` / `demo`  |  `analyst` / `kyc2024`")


# ─────────────────────────────────────────────
#  CHART HELPERS
# ─────────────────────────────────────────────

DARK_BG   = "#0D1117"
CARD_BG   = "#161B22"
BORDER    = "#21262D"
TEXT_MAIN = "#F0F6FC"
TEXT_MUTED= "#8B949E"

def _fig_style(fig, ax):
    fig.patch.set_facecolor(CARD_BG)
    ax.set_facecolor(CARD_BG)
    ax.tick_params(colors=TEXT_MUTED, labelsize=9)
    for spine in ax.spines.values():
        spine.set_edgecolor(BORDER)


def chart_risk_donut(stats: dict):
    labels = ["Low Risk", "Medium Risk", "High Risk"]
    sizes  = [stats["low_risk"], stats["medium_risk"], stats["high_risk"]]
    colors = ["#00C851", "#FF8C00", "#FF4444"]

    fig, ax = plt.subplots(figsize=(4.5, 4.5))
    _fig_style(fig, ax)

    wedges, _ = ax.pie(
        sizes, colors=colors, startangle=90,
        wedgeprops=dict(width=0.55, edgecolor=CARD_BG, linewidth=3),
        pctdistance=0.75,
    )
    ax.text(0, 0, f"{sum(sizes)}\nCustomers",
            ha="center", va="center",
            fontsize=12, fontweight="bold", color=TEXT_MAIN,
            fontfamily="monospace")

    legend_patches = [mpatches.Patch(color=c, label=l) for c, l in zip(colors, labels)]
    ax.legend(handles=legend_patches, loc="lower center", ncol=3,
              frameon=False, fontsize=8,
              labelcolor=TEXT_MUTED, bbox_to_anchor=(0.5, -0.05))
    ax.set_title("Risk Distribution", color=TEXT_MAIN, fontsize=11, pad=8)
    plt.tight_layout()
    return fig


def chart_validation_bar(validation_results: list):
    fields = ["name", "dob", "pan", "aadhaar", "email", "mobile"]
    labels = ["Name", "DOB", "PAN", "Aadhaar", "Email", "Mobile"]
    invalid_counts = []

    for field in fields:
        count = sum(1 for v in validation_results if field in v.get("errors", {}))
        invalid_counts.append(count)

    fig, ax = plt.subplots(figsize=(6, 3.5))
    _fig_style(fig, ax)

    bars = ax.barh(labels, invalid_counts, color="#1F6FEB", edgecolor=CARD_BG, height=0.55)
    for bar, val in zip(bars, invalid_counts):
        if val > 0:
            ax.text(bar.get_width() + 0.1, bar.get_y() + bar.get_height()/2,
                    str(val), va="center", color=TEXT_MAIN, fontsize=9)

    ax.set_xlabel("Invalid Records", color=TEXT_MUTED, fontsize=9)
    ax.set_title("Field-Level Error Count", color=TEXT_MAIN, fontsize=11)
    ax.xaxis.label.set_color(TEXT_MUTED)
    ax.tick_params(axis="x", colors=TEXT_MUTED)
    ax.tick_params(axis="y", colors=TEXT_MAIN)
    plt.tight_layout()
    return fig


def chart_risk_score_hist(risk_df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(6, 3.5))
    _fig_style(fig, ax)

    scores = risk_df["risk_score"].values
    n, bins, patches = ax.hist(scores, bins=10, edgecolor=CARD_BG, linewidth=1.5)

    # Color-code by risk level
    for patch, left in zip(patches, bins):
        if left >= 60:
            patch.set_facecolor("#FF4444")
        elif left >= 30:
            patch.set_facecolor("#FF8C00")
        else:
            patch.set_facecolor("#00C851")

    ax.set_xlabel("Risk Score", color=TEXT_MUTED, fontsize=9)
    ax.set_ylabel("Customers", color=TEXT_MUTED, fontsize=9)
    ax.set_title("Risk Score Distribution", color=TEXT_MAIN, fontsize=11)
    plt.tight_layout()
    return fig


# ─────────────────────────────────────────────
#  DATA PROCESSING
# ─────────────────────────────────────────────

def process_dataframe(df: pd.DataFrame):
    """Run validation + risk analysis on entire DataFrame."""
    # Standardise columns
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    validation_results = []
    for _, row in df.iterrows():
        result = validate_customer_record(row.to_dict())
        validation_results.append(result)

    risk_df = analyze_all_customers(df, validation_results)
    stats   = get_portfolio_stats(risk_df, validation_results)

    return validation_results, risk_df, stats


# ─────────────────────────────────────────────
#  SIDEBAR
# ─────────────────────────────────────────────

def render_sidebar():
    with st.sidebar:
        st.markdown(f"""
        <div style="padding:1rem 0 1.5rem;">
            <div style="font-size:1.6rem; text-align:center;">🛡️</div>
            <div style="text-align:center; color:#F0F6FC; font-weight:700; font-size:1rem; margin-top:0.3rem;">
                KYC System
            </div>
            <div style="text-align:center; color:#8B949E; font-size:0.75rem;">
                Compliance Analytics
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")
        st.markdown(f"**Analyst:** {st.session_state['analyst_name']}")
        st.markdown(f"**Session:** {datetime.now().strftime('%d %b %Y')}")
        st.markdown("---")

        page = st.radio(
            "Navigation",
            ["📊 Dashboard", "📁 Data Upload", "🔍 Customer Search",
             "⚠️  Risk Monitor", "📝 Manual Entry", "📥 Reports"],
            label_visibility="collapsed"
        )

        st.markdown("---")
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state["authenticated"] = False
            st.rerun()

        return page


# ─────────────────────────────────────────────
#  PAGE: DASHBOARD
# ─────────────────────────────────────────────

def page_dashboard():
    st.markdown("""
    <div class="page-header">
        <h1>📊 Analytics Dashboard</h1>
        <p>Real-time KYC portfolio overview and compliance metrics</p>
    </div>
    """, unsafe_allow_html=True)

    if st.session_state["stats"] is None:
        st.info("📁 Upload a customer data file from **Data Upload** to populate the dashboard.")
        st.markdown("""
        <div class="kyc-card">
            <h4>Quick Start</h4>
            <p>1. Go to <strong>Data Upload</strong> → load <code>sample_data.csv</code><br>
               2. The dashboard will auto-populate with charts and metrics.<br>
               3. Use <strong>Customer Search</strong> to lookup by PAN number.<br>
               4. Export formatted reports from the <strong>Reports</strong> tab.</p>
        </div>
        """, unsafe_allow_html=True)
        return

    stats = st.session_state["stats"]
    risk_df = st.session_state["risk_df"]
    val_results = st.session_state["validation_results"]

    # ── KPI Metrics ─────────────────────────────────
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Customers",    stats["total_customers"])
    c2.metric("✅ Verified",         stats["verified_customers"],
              f"{stats['verification_rate']}%")
    c3.metric("❌ Invalid Records",  stats["invalid_records"])
    c4.metric("🔴 High Risk",        stats["high_risk"])
    c5.metric("⚠️ Suspicious",       stats["suspicious_count"])

    st.markdown("---")

    # ── Charts ─────────────────────────────────────
    col_a, col_b, col_c = st.columns([1.2, 1.5, 1.5])

    with col_a:
        st.pyplot(chart_risk_donut(stats))

    with col_b:
        st.pyplot(chart_validation_bar(val_results))

    with col_c:
        st.pyplot(chart_risk_score_hist(risk_df))

    st.markdown("---")

    # ── Recent high-risk table ──────────────────────
    st.subheader("🔴 High Risk Customers")
    df = st.session_state["df"]
    high_mask = risk_df["risk_tier"] == "High Risk"

    if high_mask.any():
        hr = df[high_mask.values].copy()
        hr["Risk Score"] = risk_df[high_mask]["risk_score"].values
        hr["Flags"]      = risk_df[high_mask]["flags"].apply(
            lambda f: " | ".join(f[:2]) + ("…" if len(f) > 2 else "") if f else "None"
        ).values

        display_cols = [c for c in ["customer_id","full_name","pan_number","Risk Score","Flags"] if c in hr.columns]
        st.dataframe(hr[display_cols].reset_index(drop=True), use_container_width=True)
    else:
        st.success("✅ No high-risk customers detected.")


# ─────────────────────────────────────────────
#  PAGE: DATA UPLOAD
# ─────────────────────────────────────────────

def page_data_upload():
    st.markdown("""
    <div class="page-header">
        <h1>📁 Data Upload & Processing</h1>
        <p>Import customer records from CSV or Excel files for batch KYC verification</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns([2, 1])

    with col1:
        uploaded = st.file_uploader(
            "Upload Customer Data",
            type=["csv", "xlsx", "xls"],
            help="Supported formats: CSV, Excel (.xlsx, .xls)"
        )

    with col2:
        st.markdown("#### Load Sample Data")
        sample_path = os.path.join(os.path.dirname(__file__), "sample_data.csv")
        if os.path.exists(sample_path):
            if st.button("📂 Load sample_data.csv", use_container_width=True):
                df = pd.read_csv(sample_path, dtype=str)
                df = df.fillna("")
                with st.spinner("Running KYC validation..."):
                    val_results, risk_df, stats = process_dataframe(df)
                st.session_state["df"] = df
                st.session_state["validation_results"] = val_results
                st.session_state["risk_df"] = risk_df
                st.session_state["stats"] = stats
                st.success(f"✅ Loaded {len(df)} records from sample_data.csv")
                st.rerun()

    if uploaded:
        try:
            if uploaded.name.endswith(".csv"):
                df = pd.read_csv(uploaded, dtype=str).fillna("")
            else:
                df = pd.read_excel(uploaded, dtype=str).fillna("")

            with st.spinner("Running KYC validation engine..."):
                val_results, risk_df, stats = process_dataframe(df)

            st.session_state["df"] = df
            st.session_state["validation_results"] = val_results
            st.session_state["risk_df"] = risk_df
            st.session_state["stats"] = stats
            st.success(f"✅ Successfully processed **{len(df)} records** from `{uploaded.name}`")

        except Exception as e:
            st.error(f"Error processing file: {e}")

    if st.session_state["df"] is not None:
        df = st.session_state["df"]
        risk_df = st.session_state["risk_df"]
        val_results = st.session_state["validation_results"]

        st.markdown("---")
        st.subheader("📋 Loaded Data Preview")

        # Add status columns
        preview = df.copy()
        preview.insert(0, "Valid", ["✅" if v["is_valid"] else "❌" for v in val_results])
        preview.insert(1, "Risk", risk_df["risk_tier"].values)
        preview.insert(2, "Score", risk_df["risk_score"].values)

        # Filter controls
        fcol1, fcol2, fcol3 = st.columns(3)
        with fcol1:
            filter_risk = st.selectbox("Filter by Risk", ["All","High Risk","Medium Risk","Low Risk"])
        with fcol2:
            filter_valid = st.selectbox("Filter by Validity", ["All","Valid","Invalid"])
        with fcol3:
            search_name = st.text_input("🔎 Search by Name", placeholder="e.g. Rajesh")

        mask = pd.Series([True] * len(preview))
        if filter_risk != "All":
            mask &= preview["Risk"] == filter_risk
        if filter_valid == "Valid":
            mask &= preview["Valid"] == "✅"
        elif filter_valid == "Invalid":
            mask &= preview["Valid"] == "❌"
        if search_name:
            mask &= preview.get("full_name", pd.Series([""] * len(preview))).str.contains(
                search_name, case=False, na=False
            )

        st.dataframe(preview[mask].reset_index(drop=True), use_container_width=True, height=400)
        st.caption(f"Showing {mask.sum()} of {len(preview)} records")


# ─────────────────────────────────────────────
#  PAGE: CUSTOMER SEARCH
# ─────────────────────────────────────────────

def page_customer_search():
    st.markdown("""
    <div class="page-header">
        <h1>🔍 Customer Search</h1>
        <p>Look up individual customers by PAN number, name, or Customer ID</p>
    </div>
    """, unsafe_allow_html=True)

    if st.session_state["df"] is None:
        st.warning("No data loaded. Please upload a file first.")
        return

    df = st.session_state["df"]
    risk_df = st.session_state["risk_df"]
    val_results = st.session_state["validation_results"]

    col1, col2 = st.columns([3, 1])
    with col1:
        query = st.text_input("🔎 Search (PAN / Customer ID / Name)", placeholder="e.g. ABCPK1234F")
    with col2:
        search_type = st.selectbox("Field", ["PAN Number","Customer ID","Name"])

    if query:
        field_map = {
            "PAN Number":  "pan_number",
            "Customer ID": "customer_id",
            "Name":        "full_name",
        }
        field = field_map[search_type]
        if field in df.columns:
            mask = df[field].str.upper().str.contains(query.upper(), na=False)
        else:
            mask = pd.Series([False] * len(df))

        results = df[mask].reset_index()
        orig_indices = results["index"].tolist()
        results = results.drop(columns=["index"])

        if results.empty:
            st.warning(f"No customer found matching '{query}'")
        else:
            for i, (_, row) in enumerate(results.iterrows()):
                orig_idx = orig_indices[i]
                risk = risk_df.iloc[orig_idx]
                val  = val_results[orig_idx]

                risk_color = {"High Risk":"🔴","Medium Risk":"🟠","Low Risk":"🟢"}.get(risk["risk_tier"],"⚪")

                with st.expander(
                    f"{risk_color} {row.get('full_name','N/A')}  |  "
                    f"{row.get('customer_id','N/A')}  |  "
                    f"Score: {risk['risk_score']}  |  {risk['risk_tier']}",
                    expanded=True
                ):
                    c1, c2, c3 = st.columns(3)
                    c1.markdown(f"**Customer ID:** `{row.get('customer_id','N/A')}`")
                    c1.markdown(f"**Full Name:** {row.get('full_name','N/A')}")
                    c1.markdown(f"**Date of Birth:** {row.get('dob','N/A')}")
                    c1.markdown(f"**Account Type:** {row.get('account_type','N/A')}")

                    c2.markdown(f"**PAN:** `{row.get('pan_number','N/A')}`")
                    c2.markdown(f"**Aadhaar:** `{row.get('aadhaar_number','N/A')}`")
                    c2.markdown(f"**Email:** {row.get('email','N/A')}")
                    c2.markdown(f"**Mobile:** {row.get('mobile','N/A')}")

                    c3.markdown(f"**Risk Tier:** `{risk['risk_tier']}`")
                    c3.markdown(f"**Risk Score:** `{risk['risk_score']} / 100`")
                    c3.markdown(f"**Valid Record:** {'✅ Yes' if val['is_valid'] else '❌ No'}")
                    c3.markdown(f"**Suspicious:** {'⚠️ Yes' if risk['is_suspicious'] else '✅ No'}")

                    if val.get("errors"):
                        st.markdown("**Validation Errors:**")
                        for field, err in val["errors"].items():
                            st.error(f"❌ {field.upper()}: {err}")

                    if risk["flags"]:
                        st.markdown("**Risk Flags:**")
                        for flag in risk["flags"]:
                            st.warning(f"⚠️ {flag}")


# ─────────────────────────────────────────────
#  PAGE: RISK MONITOR
# ─────────────────────────────────────────────

def page_risk_monitor():
    st.markdown("""
    <div class="page-header">
        <h1>⚠️ Risk Monitor</h1>
        <p>Monitor flagged accounts and suspicious activity alerts</p>
    </div>
    """, unsafe_allow_html=True)

    if st.session_state["risk_df"] is None:
        st.warning("No data loaded.")
        return

    df = st.session_state["df"]
    risk_df = st.session_state["risk_df"]

    tab1, tab2, tab3 = st.tabs(["🔴 High Risk", "🟠 Medium Risk", "⚠️ Suspicious Activity"])

    for tab, tier in zip([tab1, tab2], ["High Risk", "Medium Risk"]):
        with tab:
            mask = risk_df["risk_tier"] == tier
            if mask.any():
                combined = df[mask.values].copy()
                combined["Risk Score"] = risk_df[mask]["risk_score"].values
                combined["Flag Count"] = risk_df[mask]["flag_count"].values
                combined["Flags"] = risk_df[mask]["flags"].apply(
                    lambda f: "\n".join(f) if f else "None"
                ).values
                show_cols = [c for c in ["customer_id","full_name","pan_number","email","Risk Score","Flag Count"] if c in combined.columns]
                st.dataframe(combined[show_cols].reset_index(drop=True), use_container_width=True)
                st.caption(f"{mask.sum()} {tier} customers")
            else:
                st.success(f"✅ No {tier} customers detected.")

    with tab3:
        suspicious_mask = risk_df["is_suspicious"]
        if suspicious_mask.any():
            sus = df[suspicious_mask.values].copy()
            sus["Risk Score"] = risk_df[suspicious_mask]["risk_score"].values
            sus["Flags"] = risk_df[suspicious_mask]["flags"].apply(
                lambda f: " | ".join(f) if f else "None"
            ).values
            show_cols = [c for c in ["customer_id","full_name","transaction_amount","Risk Score","Flags"] if c in sus.columns]
            st.dataframe(sus[show_cols].reset_index(drop=True), use_container_width=True)
        else:
            st.success("✅ No suspicious activity detected.")


# ─────────────────────────────────────────────
#  PAGE: MANUAL ENTRY
# ─────────────────────────────────────────────

def page_manual_entry():
    st.markdown("""
    <div class="page-header">
        <h1>📝 Manual Customer Entry</h1>
        <p>Verify a single customer record by entering details manually</p>
    </div>
    """, unsafe_allow_html=True)

    from validation import (validate_name, validate_dob, validate_pan,
                             validate_aadhaar, validate_email, validate_mobile)
    from risk_analysis import analyze_customer_risk

    with st.form("manual_kyc_form"):
        col1, col2 = st.columns(2)
        with col1:
            cid    = st.text_input("Customer ID *", placeholder="CUST001")
            name   = st.text_input("Full Name *", placeholder="Rajesh Kumar Sharma")
            dob    = st.date_input("Date of Birth *")
            pan    = st.text_input("PAN Number *", placeholder="ABCPK1234F")
            aadhaar= st.text_input("Aadhaar Number *", placeholder="234567890123")
        with col2:
            email  = st.text_input("Email Address *", placeholder="name@email.com")
            mobile = st.text_input("Mobile Number *", placeholder="9876543210")
            income = st.number_input("Annual Income (₹)", min_value=0, value=500000, step=10000)
            txn_amt= st.number_input("Transaction Amount (₹)", min_value=0, value=50000, step=1000)
            docs   = st.multiselect("Documents Submitted", ["PAN","Aadhaar","Passport","DrivingLicense","VoterID"])

        submitted = st.form_submit_button("🔍 Run KYC Verification", use_container_width=True)

    if submitted:
        record = {
            "customer_id":        cid,
            "full_name":          name,
            "dob":                str(dob),
            "pan_number":         pan,
            "aadhaar_number":     aadhaar,
            "email":              email,
            "mobile":             mobile,
            "annual_income":      income,
            "transaction_amount": txn_amt,
            "documents_submitted":";".join(docs),
        }

        from validation import validate_customer_record
        from risk_analysis import analyze_customer_risk
        import pandas as pd

        val_result  = validate_customer_record(record)
        dummy_df    = pd.DataFrame([record])
        dummy_df.columns = [c.strip().lower() for c in dummy_df.columns]
        risk_result = analyze_customer_risk(record, val_result, dummy_df)

        st.markdown("---")
        st.subheader("Verification Results")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Valid Record", "✅ YES" if val_result["is_valid"] else "❌ NO")
        m2.metric("Risk Tier",    risk_result["risk_tier"])
        m3.metric("Risk Score",   f"{risk_result['risk_score']} / 100")
        m4.metric("Flags Raised", risk_result["flag_count"])

        col_v, col_r = st.columns(2)
        with col_v:
            st.markdown("**Field Validation**")
            for field, v in val_result["validations"].items():
                if v["valid"]:
                    st.success(f"✅ {field.upper()}")
                else:
                    st.error(f"❌ {field.upper()}: {v['error']}")

        with col_r:
            st.markdown("**Risk Flags**")
            if risk_result["flags"]:
                for flag in risk_result["flags"]:
                    st.warning(f"⚠️ {flag}")
            else:
                st.success("✅ No risk flags detected")


# ─────────────────────────────────────────────
#  PAGE: REPORTS
# ─────────────────────────────────────────────

def page_reports():
    st.markdown("""
    <div class="page-header">
        <h1>📥 Reports & Export</h1>
        <p>Download formatted KYC verification reports for compliance records</p>
    </div>
    """, unsafe_allow_html=True)

    if st.session_state["df"] is None:
        st.warning("No data loaded. Please upload customer data first.")
        return

    df  = st.session_state["df"]
    risk_df = st.session_state["risk_df"]
    val_results = st.session_state["validation_results"]
    stats = st.session_state["stats"]

    st.markdown("### 📊 Report Summary")
    c1, c2, c3 = st.columns(3)
    c1.info(f"**{stats['total_customers']}** total records")
    c2.info(f"**{stats['verified_customers']}** verified ({stats['verification_rate']}%)")
    c3.info(f"**{stats['high_risk']}** high risk flagged")

    st.markdown("---")
    st.markdown("### 📥 Download Reports")

    col_excel, col_csv = st.columns(2)

    with col_excel:
        st.markdown("""
        <div class="kyc-card">
            <h4>📊 Excel Report (.xlsx)</h4>
            <p>Formatted workbook with Summary, Customer Details, and High Risk Alerts sheets. Color-coded and production-ready.</p>
        </div>
        """, unsafe_allow_html=True)

        try:
            excel_bytes = generate_excel_report(df, val_results, risk_df, stats)
            fname = f"KYC_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
            st.download_button(
                "📥 Download Excel Report",
                data=excel_bytes,
                file_name=fname,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
        except Exception as e:
            st.error(f"Error generating Excel: {e}")

    with col_csv:
        st.markdown("""
        <div class="kyc-card">
            <h4>📄 CSV Export</h4>
            <p>Raw enriched CSV with validation results, risk scores, and flags appended. Compatible with any analytics tool.</p>
        </div>
        """, unsafe_allow_html=True)

        export_df = df.copy()
        export_df["is_valid"]   = [v["is_valid"] for v in val_results]
        export_df["errors"]     = ["; ".join(v.get("errors",{}).values()) for v in val_results]
        export_df["risk_tier"]  = risk_df["risk_tier"].values
        export_df["risk_score"] = risk_df["risk_score"].values
        export_df["flags"]      = risk_df["flags"].apply(lambda f: " | ".join(f) if f else "None").values

        csv_bytes = export_df.to_csv(index=False).encode()
        fname_csv = f"KYC_Export_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
        st.download_button(
            "📥 Download CSV Export",
            data=csv_bytes,
            file_name=fname_csv,
            mime="text/csv",
            use_container_width=True,
        )


# ─────────────────────────────────────────────
#  MAIN ROUTER
# ─────────────────────────────────────────────

def main():
    if not st.session_state["authenticated"]:
        login_page()
        return

    page = render_sidebar()

    if   "Dashboard"       in page: page_dashboard()
    elif "Upload"          in page: page_data_upload()
    elif "Search"          in page: page_customer_search()
    elif "Risk Monitor"    in page: page_risk_monitor()
    elif "Manual"          in page: page_manual_entry()
    elif "Reports"         in page: page_reports()


if __name__ == "__main__":
    main()
