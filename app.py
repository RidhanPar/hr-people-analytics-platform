"""
HR People Analytics Platform
Streamlit dashboard: employee lifecycle, attrition, headcount vs budget (BvA),
onboarding tracking, time-to-hire, and AI-generated workforce insights.
Run: streamlit run app.py
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import subprocess, io, os

st.set_page_config(page_title="HR People Analytics", page_icon="👥", layout="wide")

st.markdown("""
<style>
/* ── Global font & background ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* ── Hide Streamlit default decoration ── */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 1.5rem; padding-bottom: 2rem; }

/* ── KPI cards ── */
.kpi-card {
    background: #ffffff;
    border: 1px solid #e8ecf0;
    border-radius: 12px;
    padding: 20px 24px;
    box-shadow: 0 1px 4px rgba(0,0,0,0.06);
    text-align: left;
    height: 100%;
}
.kpi-label {
    font-size: 12px;
    font-weight: 600;
    color: #8a94a6;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-bottom: 8px;
}
.kpi-value {
    font-size: 28px;
    font-weight: 700;
    color: #1a1f36;
    margin-bottom: 4px;
    line-height: 1.1;
}
.kpi-delta-pos {
    font-size: 12px;
    font-weight: 500;
    color: #27AE60;
}
.kpi-delta-neg {
    font-size: 12px;
    font-weight: 500;
    color: #E05C4B;
}
.kpi-delta-neu {
    font-size: 12px;
    font-weight: 500;
    color: #8a94a6;
}
.kpi-icon {
    font-size: 20px;
    margin-bottom: 10px;
    display: block;
}

/* ── Section headers ── */
.section-header {
    font-size: 16px;
    font-weight: 700;
    color: #1a1f36;
    padding-bottom: 8px;
    border-bottom: 2px solid #2E5FA3;
    margin-bottom: 16px;
    margin-top: 8px;
}

/* ── Page header banner ── */
.page-header {
    background: linear-gradient(135deg, #1a2f5e 0%, #2E5FA3 100%);
    border-radius: 12px;
    padding: 24px 32px;
    margin-bottom: 24px;
    color: white;
}
.page-header h1 {
    font-size: 24px;
    font-weight: 700;
    margin: 0;
    color: white;
}
.page-header p {
    font-size: 13px;
    margin: 4px 0 0 0;
    color: rgba(255,255,255,0.75);
}

/* ── Sidebar styling ── */
section[data-testid="stSidebar"] {
    background: #1a1f36;
}
section[data-testid="stSidebar"] * {
    color: #e0e4f0 !important;
}
section[data-testid="stSidebar"] .stMultiSelect > div > div {
    background: #252d4a;
    border-color: #3a4468;
    color: #e0e4f0;
}

/* ── Tab styling ── */
button[data-baseweb="tab"] {
    font-size: 13px;
    font-weight: 600;
    padding: 8px 16px;
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: #2E5FA3;
    border-bottom: 2px solid #2E5FA3;
}

/* ── Dataframe ── */
.stDataFrame { border-radius: 8px; overflow: hidden; }

/* ── Alert/success boxes ── */
.stAlert { border-radius: 8px; }

/* ── Download button ── */
.stDownloadButton button {
    background: #2E5FA3;
    color: white;
    border: none;
    border-radius: 8px;
    font-weight: 600;
    padding: 10px 20px;
}
.stDownloadButton button:hover { background: #1a4080; }

/* ── Divider ── */
hr { border-color: #e8ecf0; margin: 24px 0; }
</style>
""", unsafe_allow_html=True)


def style_chart(fig, height=320):
    fig.update_layout(
        height=height,
        margin=dict(t=16, b=16, l=8, r=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", size=12, color="#4a5568"),
        xaxis=dict(showgrid=False, zeroline=False, tickfont=dict(size=11)),
        yaxis=dict(gridcolor="#f0f2f5", zeroline=False, tickfont=dict(size=11)),
        legend=dict(bgcolor="rgba(0,0,0,0)", borderwidth=0),
        hoverlabel=dict(bgcolor="white", bordercolor="#e8ecf0",
                        font=dict(family="Inter", size=12)),
    )
    return fig


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

@st.cache_data
def load_data():
    emp_path = os.path.join(BASE_DIR, "data", "employees.csv")
    if not os.path.exists(emp_path):
        subprocess.run(["python", "generate_data.py"], check=True, cwd=BASE_DIR)
    emp = pd.read_csv(emp_path,
                      parse_dates=["hire_date", "exit_date", "job_opening_date"])
    budget = pd.read_csv(os.path.join(BASE_DIR, "data", "budget.csv"))
    budget["month"] = pd.to_datetime(budget["month"])
    return emp, budget

emp_df, budget_df = load_data()

# ── Sidebar ──────────────────────────────────────────────────────────────────
st.sidebar.markdown("""
<div style="padding: 12px 0 20px 0; border-bottom: 1px solid #3a4468; margin-bottom: 20px;">
    <div style="font-size: 18px; font-weight: 700; color: white;">👥 People Analytics</div>
    <div style="font-size: 11px; color: #8a94a6; margin-top: 2px;">Baltic Region Dashboard</div>
</div>
<div style="font-size: 11px; font-weight: 600; color: #8a94a6; text-transform: uppercase;
     letter-spacing: 0.08em; margin-bottom: 8px;">Filters</div>
""", unsafe_allow_html=True)
all_depts = sorted(emp_df["department"].unique())
all_locs  = sorted(emp_df["location"].unique())
sel_depts = st.sidebar.multiselect("Department", all_depts, default=all_depts)
sel_locs  = st.sidebar.multiselect("Location",   all_locs,  default=all_locs)
report_dt = pd.Timestamp(st.sidebar.date_input("Report As-of Date", value=datetime(2026, 6, 1)))
st.sidebar.caption("HR People Analytics Platform | github.com/RidhanPar")

# ── Filtered data ────────────────────────────────────────────────────────────
df = emp_df[emp_df["department"].isin(sel_depts) & emp_df["location"].isin(sel_locs)].copy()

active = df[(df["hire_date"] <= report_dt) &
            (df["exit_date"].isna() | (df["exit_date"] > report_dt))]

exits_30d = df[(df["exit_date"] >= report_dt - timedelta(days=30)) & (df["exit_date"] <= report_dt)]
exits_90d = df[(df["exit_date"] >= report_dt - timedelta(days=90)) & (df["exit_date"] <= report_dt)]
exits_12m = df[(df["exit_date"] >= report_dt - timedelta(days=365)) &
               (df["exit_date"] <= report_dt) & (df["exit_reason"].notna())]
hc_90d_ago = df[(df["hire_date"] <= report_dt - timedelta(days=90)) &
                (df["exit_date"].isna() | (df["exit_date"] > report_dt - timedelta(days=90)))]
recent_hires = df[(df["hire_date"] >= report_dt - timedelta(days=365)) &
                  (df["hire_date"] <= report_dt)]

# ── KPIs ─────────────────────────────────────────────────────────────────────
total_hc      = len(active)
# Annualised attrition: (exits in period / avg headcount) × (12 / months)
hc_start = len(df[
    (df["hire_date"] <= report_dt - timedelta(days=90)) &
    (df["exit_date"].isna() | (df["exit_date"] > report_dt - timedelta(days=90)))
])
hc_end = len(active)
avg_hc_90d = max((hc_start + hc_end) / 2, 1)
attrition_pct = (len(exits_90d) / avg_hc_90d) * (12 / 3) * 100
avg_tth       = recent_hires["time_to_hire_days"].mean() if len(recent_hires) else 0
ob_pct        = active["onboarding_complete"].mean() * 100 if len(active) else 0
avg_sal       = active["gross_salary_eur"].mean() if len(active) else 0
new_30d       = len(df[(df["hire_date"] >= report_dt - timedelta(days=30)) &
                       (df["hire_date"] <= report_dt)])

st.markdown(f"""
<div class="page-header">
    <h1>👥 HR People Analytics Platform</h1>
    <p>People & Culture Dashboard &nbsp;·&nbsp; Baltic Region &nbsp;·&nbsp; As of <strong>{report_dt.strftime('%d %b %Y')}</strong></p>
</div>
""", unsafe_allow_html=True)

c1, c2, c3, c4, c5, c6 = st.columns(6)

def kpi_card(col, icon, label, value, delta=None, delta_type="neu"):
    col.markdown(f"""
    <div class="kpi-card">
        <span class="kpi-icon">{icon}</span>
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        {f'<div class="kpi-delta-{delta_type}">{delta}</div>' if delta else ''}
    </div>
    """, unsafe_allow_html=True)

kpi_card(c1, "👥", "Total Headcount",       total_hc,                  f"▲ {new_30d} new this month",     "pos")
kpi_card(c2, "📉", "Attrition Rate (Ann.)",  f"{attrition_pct:.1f}%",   "90-day rolling",                  "neu")
kpi_card(c3, "⏱",  "Avg Time to Hire",       f"{avg_tth:.0f} days",     "Target: 30 days",                 "neu" if avg_tth <= 30 else "neg")
kpi_card(c4, "🎯", "Onboarding Complete",    f"{ob_pct:.1f}%",          "Target: 90%",                     "pos" if ob_pct >= 90 else "neg")
kpi_card(c5, "💶", "Avg Gross Salary",       f"€{avg_sal:,.0f}",        "Active employees",                "neu")
kpi_card(c6, "🚪", "Exits (30 Days)",        len(exits_30d),            "Monitor for trend",               "neg" if len(exits_30d) > 3 else "neu")

st.markdown("<br>", unsafe_allow_html=True)

tab1, tab2, tab3, tab_risk, tab4, tab5 = st.tabs([
    "📈 Headcount & Attrition",
    "📊 Headcount vs Budget (BvA)",
    "🎯 Lifecycle Tracking",
    "⚠️ Flight Risk",
    "🌍 Location View",
    "📥 Export & AI Insights",
])

# ── TAB 1 ────────────────────────────────────────────────────────────────────
with tab1:
    l, r = st.columns(2)
    with l:
        st.markdown('<div class="section-header">Headcount Trend</div>', unsafe_allow_html=True)
        rows = []
        for m in pd.date_range("2022-01-01", report_dt, freq="MS"):
            me = m + pd.offsets.MonthEnd(0)
            rows.append({"Month": m, "Headcount": len(df[
                (df["hire_date"] <= me) & (df["exit_date"].isna() | (df["exit_date"] > me))
            ])})
        fig = px.area(pd.DataFrame(rows), x="Month", y="Headcount",
                      color_discrete_sequence=["#2E5FA3"])
        st.plotly_chart(style_chart(fig, 300), width="stretch")

    with r:
        st.markdown('<div class="section-header">Monthly Attrition Rate (%)</div>', unsafe_allow_html=True)
        rows = []
        for m in pd.date_range("2022-01-01", report_dt, freq="MS"):
            me = m + pd.offsets.MonthEnd(0)
            ex = len(df[(df["exit_date"] >= m) & (df["exit_date"] <= me)])
            hc = len(df[(df["hire_date"] < m) & (df["exit_date"].isna() | (df["exit_date"] >= m))])
            rows.append({"Month": m, "Rate": (ex / max(hc, 1)) * 100})
        att = pd.DataFrame(rows)
        fig2 = px.bar(att, x="Month", y="Rate", color_discrete_sequence=["#E05C4B"],
                      labels={"Rate": "Attrition %"})
        fig2.add_hline(y=att["Rate"].mean(), line_dash="dash", line_color="gray",
                       annotation_text=f"Avg {att['Rate'].mean():.1f}%")
        st.plotly_chart(style_chart(fig2, 300), width="stretch")

    l2, r2 = st.columns(2)
    with l2:
        st.markdown('<div class="section-header">Headcount by Department</div>', unsafe_allow_html=True)
        dh = active.groupby("department").size().reset_index(name="HC").sort_values("HC")
        fig3 = px.bar(dh, x="HC", y="department", orientation="h",
                      color_discrete_sequence=["#2E5FA3"], labels={"department": "", "HC": "Headcount"})
        st.plotly_chart(style_chart(fig3, 300), width="stretch")

    with r2:
        st.markdown('<div class="section-header">Exit Reasons — Last 12 Months</div>', unsafe_allow_html=True)
        if len(exits_12m):
            rc = exits_12m["exit_reason"].value_counts().reset_index()
            rc.columns = ["Reason", "Count"]
            fig4 = px.pie(rc, values="Count", names="Reason",
                          color_discrete_sequence=px.colors.qualitative.Set2)
            st.plotly_chart(style_chart(fig4, 300), width="stretch")

    st.markdown("---")
    st.markdown('<div class="section-header">📅 Tenure Distribution</div>', unsafe_allow_html=True)
    tenure = active.copy()
    tenure["tenure_months"] = ((report_dt - tenure["hire_date"]).dt.days / 30).round(0)
    tenure["Tenure Band"] = pd.cut(tenure["tenure_months"],
                                    bins=[0, 6, 12, 24, 48, float("inf")],
                                    labels=["0-6 months", "6-12 months", "1-2 years", "2-4 years", "4+ years"])
    tb = tenure.groupby("Tenure Band", observed=True).size().reset_index(name="Count")
    fig_tenure = px.bar(tb, x="Tenure Band", y="Count",
                        color_discrete_sequence=["#2E5FA3"],
                        labels={"Tenure Band": "", "Count": "Employees"})
    st.plotly_chart(style_chart(fig_tenure, 280), width="stretch")
    med_tenure = tenure["tenure_months"].median()
    st.caption(f"Median tenure: **{med_tenure:.0f} months**. Employees in the 6-18 month band carry the highest voluntary exit risk.")

# ── TAB 2 ────────────────────────────────────────────────────────────────────
with tab2:
    st.markdown('<div class="section-header">Headcount vs Budget — Current Month</div>', unsafe_allow_html=True)
    st.caption("Departments exceeding ±5% variance are flagged.")
    # Build BvA using vectorized pandas instead of nested loops
    bva_rows = []
    for m in pd.date_range("2024-07-01", report_dt, freq="MS"):
        me = m + pd.offsets.MonthEnd(0)
        # Count active per dept at month end in one groupby
        snapshot = df[
            (df["hire_date"] <= me) &
            (df["exit_date"].isna() | (df["exit_date"] > me))
        ].groupby("department").size().reset_index(name="Actual HC")
        snapshot["Month"] = m.strftime("%Y-%m")

        bmonth = budget_df[budget_df["month"] == m][["department", "headcount_budget"]]
        snapshot = snapshot.merge(bmonth, on="department", how="left").fillna(0)
        snapshot["Budget HC"] = snapshot["headcount_budget"].astype(int)
        snapshot["Variance"] = snapshot["Actual HC"] - snapshot["Budget HC"]
        snapshot["Variance %"] = (snapshot["Variance"] / snapshot["Budget HC"].replace(0, 1) * 100).round(1).apply(lambda x: f"{x:+.1f}%")
        snapshot["Status"] = snapshot["Variance"].abs().apply(
            lambda v: "🔴 FLAG" if (v / max(snapshot["Budget HC"].mean(), 1)) * 100 > 5 else "✅ OK"
        )
        bva_rows.append(snapshot[snapshot["department"].isin(sel_depts)])

    bva = pd.concat(bva_rows, ignore_index=True)
    latest = bva[bva["Month"] == bva["Month"].max()].copy()
    latest = latest[["Month", "department", "Actual HC", "Budget HC",
                     "Variance", "Variance %", "Status"]].rename(columns={"department": "Department"})

    def hl(row):
        return ["background-color: #fde8e8" if "🔴" in str(row["Status"]) else ""] * len(row)

    st.dataframe(latest.style.apply(hl, axis=1), width="stretch", hide_index=True)
    f = latest["Status"].str.contains("🔴").sum()
    if f:
        st.markdown(f"""
        <div style="background:#fff8f0;border-left:4px solid #F5A623;border-radius:6px;
        padding:12px 16px;font-size:14px;color:#7d4e00;font-weight:500;margin:12px 0;">
        ⚠️ &nbsp; {f} department(s) exceed the ±5% headcount variance threshold this month.
        Review staffing levels before next budget cycle.
        </div>""", unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="background:#f0faf4;border-left:4px solid #27AE60;border-radius:6px;
        padding:12px 16px;font-size:14px;color:#1a6b3a;font-weight:500;margin:12px 0;">
        ✅ &nbsp; All departments are within the ±5% headcount variance threshold.
        </div>""", unsafe_allow_html=True)

    st.markdown('<div class="section-header">BvA Trend</div>', unsafe_allow_html=True)
    dept_sel = st.selectbox("Department", sel_depts)
    td = bva[bva["department"] == dept_sel].copy()
    td["Month_dt"] = pd.to_datetime(td["Month"])
    figbva = go.Figure()
    figbva.add_trace(go.Scatter(x=td["Month_dt"], y=td["Actual HC"],
                                name="Actual", line=dict(color="#2E5FA3", width=2)))
    figbva.add_trace(go.Scatter(x=td["Month_dt"], y=td["Budget HC"],
                                name="Budget", line=dict(color="#E05C4B", width=2, dash="dash")))
    figbva.update_layout(yaxis_title="Headcount")
    st.plotly_chart(style_chart(figbva, 320), width="stretch")

# ── TAB 3 ────────────────────────────────────────────────────────────────────
with tab3:
    l, r = st.columns(2)
    with l:
        st.markdown('<div class="section-header">Onboarding Completion by Department</div>', unsafe_allow_html=True)
        ob = active.groupby("department").agg(
            done=("onboarding_complete", "sum"),
            total=("onboarding_complete", "count")).reset_index()
        ob["Rate"] = (ob["done"] / ob["total"] * 100).round(1)
        fig5 = px.bar(ob.sort_values("Rate"), x="Rate", y="department", orientation="h",
                      color="Rate", color_continuous_scale=["#E05C4B","#F5A623","#27AE60"],
                      range_x=[0, 100], labels={"department": "", "Rate": "Completion %"})
        fig5.add_vline(x=90, line_dash="dash", line_color="gray", annotation_text="Target 90%")
        fig5.update_layout(coloraxis_showscale=False)
        st.plotly_chart(style_chart(fig5, 300), width="stretch")

    with r:
        st.markdown('<div class="section-header">Avg Time to Hire (Last 12 Months)</div>', unsafe_allow_html=True)
        tth = recent_hires.groupby("department")["time_to_hire_days"].mean().reset_index()
        tth.columns = ["department", "Avg Days"]
        fig6 = px.bar(tth.sort_values("Avg Days"), x="Avg Days", y="department", orientation="h",
                      color_discrete_sequence=["#6C63FF"], labels={"department": ""})
        fig6.add_vline(x=30, line_dash="dash", line_color="green", annotation_text="Target: 30d")
        st.plotly_chart(style_chart(fig6, 300), width="stretch")

    st.markdown('<div class="section-header">New Hire Trend (Monthly)</div>', unsafe_allow_html=True)
    nh = []
    for m in pd.date_range("2022-01-01", report_dt, freq="MS"):
        me = m + pd.offsets.MonthEnd(0)
        nh.append({"Month": m, "New Hires": len(df[(df["hire_date"] >= m) & (df["hire_date"] <= me)])})
    fig7 = px.bar(pd.DataFrame(nh), x="Month", y="New Hires",
                  color_discrete_sequence=["#27AE60"])
    st.plotly_chart(style_chart(fig7, 260), width="stretch")

    st.markdown("---")
    st.markdown('<div class="section-header">💰 Compensation Distribution by Department</div>', unsafe_allow_html=True)
    col_sal1, col_sal2 = st.columns(2)

    with col_sal1:
        fig_sal = px.box(active, x="department", y="gross_salary_eur",
                         color_discrete_sequence=["#2E5FA3"],
                         labels={"department": "", "gross_salary_eur": "Gross Salary (EUR)"},
                         title="Salary Range by Department")
        st.plotly_chart(style_chart(fig_sal, 340).update_layout(margin=dict(t=40)), width="stretch")

    with col_sal2:
        fig_tenure_sal = px.scatter(active,
                                    x=(report_dt - active["hire_date"]).dt.days / 365,
                                    y="gross_salary_eur",
                                    color="department",
                                    color_discrete_sequence=px.colors.qualitative.Set2,
                                    labels={"x": "Tenure (years)", "gross_salary_eur": "Gross Salary (EUR)"},
                                    title="Salary vs Tenure",
                                    hover_data=["role", "location"])
        st.plotly_chart(style_chart(fig_tenure_sal, 340).update_layout(margin=dict(t=40)), width="stretch")

# ── FLIGHT RISK ──────────────────────────────────────────────────────────────
with tab_risk:
    st.markdown('<div class="section-header">⚠️ Employee Flight Risk Scoring</div>', unsafe_allow_html=True)
    st.caption("Rule-based risk model. Flags employees with combined indicators of early departure.")

    # Score each active employee
    risk = active.copy()
    risk["tenure_days"] = (report_dt - risk["hire_date"]).dt.days

    # Department attrition rate (12m) as context
    dept_att = {}
    for dept in risk["department"].unique():
        dept_exits = len(df[(df["department"] == dept) &
                            (df["exit_date"] >= report_dt - timedelta(days=365)) &
                            (df["exit_date"] <= report_dt)])
        dept_total = len(df[(df["department"] == dept) &
                            (df["hire_date"] <= report_dt - timedelta(days=365))])
        dept_att[dept] = (dept_exits / max(dept_total, 1)) * 100
    risk["dept_attrition_pct"] = risk["department"].map(dept_att)

    # Scoring rules (each adds to score out of 100)
    risk["score"] = 0
    # Short tenure risk (0-6 months = highest risk band)
    risk.loc[risk["tenure_days"] < 180, "score"] += 35
    risk.loc[(risk["tenure_days"] >= 180) & (risk["tenure_days"] < 540), "score"] += 20
    # Incomplete onboarding
    risk.loc[~risk["onboarding_complete"], "score"] += 25
    # In a high-attrition department (>10% annualised)
    risk.loc[risk["dept_attrition_pct"] > 10, "score"] += 25
    # Partial onboarding tasks (tasks done < 3 out of 5)
    risk.loc[risk["onboarding_tasks_done"] < 3, "score"] += 15

    risk["Risk Level"] = pd.cut(risk["score"],
                                 bins=[-1, 30, 60, 101],
                                 labels=["🟢 Low", "🟡 Medium", "🔴 High"])
    risk["Tenure (months)"] = (risk["tenure_days"] / 30).round(1)

    # Summary
    r1, r2, r3 = st.columns(3)
    r1.metric("🔴 High Risk",   (risk["Risk Level"] == "🔴 High").sum())
    r2.metric("🟡 Medium Risk", (risk["Risk Level"] == "🟡 Medium").sum())
    r3.metric("🟢 Low Risk",    (risk["Risk Level"] == "🟢 Low").sum())

    st.markdown("---")

    # Risk distribution by department
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown('<div class="section-header">Risk Distribution by Department</div>', unsafe_allow_html=True)
        risk_dept = risk.groupby(["department", "Risk Level"], observed=True).size().reset_index(name="Count")
        fig_risk = px.bar(risk_dept, x="department", y="Count", color="Risk Level",
                          barmode="stack",
                          color_discrete_map={"🔴 High": "#E05C4B", "🟡 Medium": "#F5A623", "🟢 Low": "#27AE60"},
                          labels={"department": ""})
        st.plotly_chart(style_chart(fig_risk, 320), width="stretch")

    with col_b:
        st.markdown('<div class="section-header">Risk Score vs Tenure</div>', unsafe_allow_html=True)
        fig_scatter = px.scatter(risk, x="Tenure (months)", y="score",
                                 color="Risk Level",
                                 color_discrete_map={"🔴 High": "#E05C4B", "🟡 Medium": "#F5A623", "🟢 Low": "#27AE60"},
                                 hover_data=["department", "role"],
                                 labels={"score": "Risk Score"})
        st.plotly_chart(style_chart(fig_scatter, 320), width="stretch")

    st.markdown('<div class="section-header">High Risk Employee List</div>', unsafe_allow_html=True)
    high_risk = risk[risk["Risk Level"] == "🔴 High"][[
        "employee_id", "department", "role", "location",
        "Tenure (months)", "onboarding_complete", "score", "Risk Level"
    ]].sort_values("score", ascending=False)
    st.dataframe(high_risk.rename(columns={"score": "Risk Score", "onboarding_complete": "Onboarding Done"}),
                 width="stretch", hide_index=True)

    st.caption("Risk factors: Tenure under 6 months (+35pts), incomplete onboarding (+25pts), high-attrition department (+25pts), fewer than 3 onboarding tasks done (+15pts).")

# ── TAB 4 ────────────────────────────────────────────────────────────────────
with tab4:
    l, r = st.columns(2)
    with l:
        st.markdown('<div class="section-header">Headcount by Location</div>', unsafe_allow_html=True)
        lh = active.groupby("location").size().reset_index(name="HC")
        fig8 = px.bar(lh.sort_values("HC", ascending=False), x="location", y="HC",
                      color_discrete_sequence=["#2E5FA3"], labels={"location": "", "HC": "Headcount"})
        st.plotly_chart(style_chart(fig8, 300), width="stretch")

    with r:
        st.markdown('<div class="section-header">Attrition Rate by Location (12m)</div>', unsafe_allow_html=True)
        la = []
        for loc in sel_locs:
            ex = len(df[(df["location"] == loc) &
                        (df["exit_date"] >= report_dt - timedelta(days=365)) &
                        (df["exit_date"] <= report_dt)])
            tot = len(df[(df["location"] == loc) &
                         (df["hire_date"] <= report_dt - timedelta(days=365))])
            la.append({"Location": loc, "Attrition %": (ex / max(tot, 1)) * 100})
        fig9 = px.bar(pd.DataFrame(la).sort_values("Attrition %", ascending=False),
                      x="Location", y="Attrition %", color_discrete_sequence=["#E05C4B"])
        st.plotly_chart(style_chart(fig9, 300), width="stretch")

    st.markdown('<div class="section-header">Department Breakdown by Location</div>', unsafe_allow_html=True)
    dl = active.groupby(["location", "department"]).size().reset_index(name="Count")
    fig10 = px.bar(dl, x="location", y="Count", color="department", barmode="stack",
                   color_discrete_sequence=px.colors.qualitative.Set2,
                   labels={"location": "", "Count": "Headcount"})
    st.plotly_chart(style_chart(fig10, 340), width="stretch")

# ── TAB 5 ────────────────────────────────────────────────────────────────────
with tab5:
    st.markdown('<div class="section-header">📊 Export Excel Report</div>', unsafe_allow_html=True)

    def build_excel():
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as w:
            pd.DataFrame({
                "Metric": ["Total Headcount","Attrition Rate (90d)","Avg Time to Hire",
                            "Onboarding Completion","Avg Gross Salary (EUR)","Exits Last 30 Days"],
                "Value":  [total_hc, f"{attrition_pct:.1f}%", f"{avg_tth:.0f} days",
                            f"{ob_pct:.1f}%", f"€{avg_sal:,.0f}", len(exits_30d)],
            }).to_excel(w, sheet_name="Summary", index=False)
            latest.to_excel(w, sheet_name="Headcount BvA", index=False)
            active[["employee_id","department","role","location","hire_date",
                    "gross_salary_eur","onboarding_complete",
                    "onboarding_tasks_done","onboarding_tasks_total"]].to_excel(
                w, sheet_name="Active Employees", index=False)
            exits_12m[["employee_id","department","role","location",
                        "hire_date","exit_date","exit_reason"]].to_excel(
                w, sheet_name="Exits (12m)", index=False)
            recent_hires[["employee_id","department","role","location",
                          "job_opening_date","hire_date","time_to_hire_days"]].to_excel(
                w, sheet_name="Time to Hire", index=False)
        buf.seek(0)
        return buf.getvalue()

    st.download_button("📥 Download People Analytics Report (.xlsx)", build_excel(),
                       f"people_analytics_{report_dt.strftime('%Y%m')}.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    st.divider()
    st.markdown('<div class="section-header">🤖 AI-Generated People Insights</div>', unsafe_allow_html=True)
    st.caption("Uses OpenAI API to generate 3 actionable insights from current workforce data.")
    api_key = st.text_input("OpenAI API Key", type="password", placeholder="sk-...")
    if st.button("Generate Insights", disabled=not api_key):
        try:
            from openai import OpenAI
            client = OpenAI(api_key=api_key)
            top_exit  = exits_12m["exit_reason"].mode()[0] if len(exits_12m) else "N/A"
            low_ob    = active.groupby("department")["onboarding_complete"].mean().idxmin() if len(active) else "N/A"
            slow_tth  = recent_hires.groupby("department")["time_to_hire_days"].mean().idxmax() if len(recent_hires) else "N/A"
            resp = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": (
                        "You are a People Analytics specialist at a Baltic logistics company. "
                        "Deliver exactly 3 concise, specific, actionable insights from the HR data. "
                        "Each insight: name the problem, quantify it, suggest one concrete action.")},
                    {"role": "user", "content": (
                        f"Headcount: {total_hc} | Attrition (90d): {attrition_pct:.1f}% | "
                        f"Avg time to hire: {avg_tth:.0f}d | Onboarding completion: {ob_pct:.1f}% | "
                        f"Avg salary: EUR {avg_sal:,.0f} | Exits (30d): {len(exits_30d)} | "
                        f"Top exit reason: {top_exit} | Lowest onboarding dept: {low_ob} | "
                        f"Slowest hiring dept: {slow_tth} | BvA flags: {f}")}
                ])
            st.markdown(resp.choices[0].message.content)
        except ImportError:
            st.error("Run: pip install openai")
        except Exception as e:
            st.error(str(e))

st.markdown("""
<div style="margin-top:48px;padding-top:20px;border-top:1px solid #e8ecf0;
text-align:center;font-size:12px;color:#a0aab4;">
    HR People Analytics Platform &nbsp;·&nbsp; Baltic Region &nbsp;·&nbsp;
    Built with Python, Streamlit, and Plotly &nbsp;·&nbsp;
    <a href="https://github.com/RidhanPar/hr-people-analytics-platform"
    style="color:#2E5FA3;text-decoration:none;">GitHub</a>
</div>
""", unsafe_allow_html=True)
