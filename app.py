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
st.sidebar.title("🔍 Filters")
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

st.title("👥 HR People Analytics Platform")
st.caption(f"People & Culture Dashboard  |  Baltic Region  |  As of **{report_dt.strftime('%d %b %Y')}**")
st.divider()

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Total Headcount",     total_hc,              delta=f"+{new_30d} new (30d)")
c2.metric("Attrition Rate (Ann.)", f"{attrition_pct:.1f}%")
c3.metric("Avg Time to Hire",    f"{avg_tth:.0f} days")
c4.metric("Onboarding Complete", f"{ob_pct:.1f}%")
c5.metric("Avg Gross Salary",    f"€{avg_sal:,.0f}")
c6.metric("Exits (30d)",         len(exits_30d))

st.divider()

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
        st.subheader("Headcount Trend")
        rows = []
        for m in pd.date_range("2022-01-01", report_dt, freq="MS"):
            me = m + pd.offsets.MonthEnd(0)
            rows.append({"Month": m, "Headcount": len(df[
                (df["hire_date"] <= me) & (df["exit_date"].isna() | (df["exit_date"] > me))
            ])})
        fig = px.area(pd.DataFrame(rows), x="Month", y="Headcount",
                      color_discrete_sequence=["#2E5FA3"])
        fig.update_layout(height=300, margin=dict(t=10, b=10))
        st.plotly_chart(fig, use_container_width=True)

    with r:
        st.subheader("Monthly Attrition Rate (%)")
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
        fig2.update_layout(height=300, margin=dict(t=10, b=10))
        st.plotly_chart(fig2, use_container_width=True)

    l2, r2 = st.columns(2)
    with l2:
        st.subheader("Headcount by Department")
        dh = active.groupby("department").size().reset_index(name="HC").sort_values("HC")
        fig3 = px.bar(dh, x="HC", y="department", orientation="h",
                      color_discrete_sequence=["#2E5FA3"], labels={"department": "", "HC": "Headcount"})
        fig3.update_layout(height=300, margin=dict(t=10, b=10))
        st.plotly_chart(fig3, use_container_width=True)

    with r2:
        st.subheader("Exit Reasons — Last 12 Months")
        if len(exits_12m):
            rc = exits_12m["exit_reason"].value_counts().reset_index()
            rc.columns = ["Reason", "Count"]
            fig4 = px.pie(rc, values="Count", names="Reason",
                          color_discrete_sequence=px.colors.qualitative.Set2)
            fig4.update_layout(height=300, margin=dict(t=10, b=10))
            st.plotly_chart(fig4, use_container_width=True)

    st.markdown("---")
    st.subheader("📅 Tenure Distribution")
    tenure = active.copy()
    tenure["tenure_months"] = ((report_dt - tenure["hire_date"]).dt.days / 30).round(0)
    tenure["Tenure Band"] = pd.cut(tenure["tenure_months"],
                                    bins=[0, 6, 12, 24, 48, float("inf")],
                                    labels=["0-6 months", "6-12 months", "1-2 years", "2-4 years", "4+ years"])
    tb = tenure.groupby("Tenure Band", observed=True).size().reset_index(name="Count")
    fig_tenure = px.bar(tb, x="Tenure Band", y="Count",
                        color_discrete_sequence=["#2E5FA3"],
                        labels={"Tenure Band": "", "Count": "Employees"})
    fig_tenure.update_layout(height=280, margin=dict(t=10, b=10))
    st.plotly_chart(fig_tenure, use_container_width=True)
    med_tenure = tenure["tenure_months"].median()
    st.caption(f"Median tenure: **{med_tenure:.0f} months**. Employees in the 6-18 month band carry the highest voluntary exit risk.")

# ── TAB 2 ────────────────────────────────────────────────────────────────────
with tab2:
    st.subheader("Headcount vs Budget — Current Month")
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

    st.dataframe(latest.style.apply(hl, axis=1), use_container_width=True, hide_index=True)
    f = latest["Status"].str.contains("🔴").sum()
    if f:
        st.warning(f"⚠️ {f} department(s) exceed 5% variance threshold.")
    else:
        st.success("✅ All departments within threshold.")

    st.subheader("BvA Trend")
    dept_sel = st.selectbox("Department", sel_depts)
    td = bva[bva["department"] == dept_sel].copy()
    td["Month_dt"] = pd.to_datetime(td["Month"])
    figbva = go.Figure()
    figbva.add_trace(go.Scatter(x=td["Month_dt"], y=td["Actual HC"],
                                name="Actual", line=dict(color="#2E5FA3", width=2)))
    figbva.add_trace(go.Scatter(x=td["Month_dt"], y=td["Budget HC"],
                                name="Budget", line=dict(color="#E05C4B", width=2, dash="dash")))
    figbva.update_layout(height=320, margin=dict(t=10, b=10), yaxis_title="Headcount")
    st.plotly_chart(figbva, use_container_width=True)

# ── TAB 3 ────────────────────────────────────────────────────────────────────
with tab3:
    l, r = st.columns(2)
    with l:
        st.subheader("Onboarding Completion by Department")
        ob = active.groupby("department").agg(
            done=("onboarding_complete", "sum"),
            total=("onboarding_complete", "count")).reset_index()
        ob["Rate"] = (ob["done"] / ob["total"] * 100).round(1)
        fig5 = px.bar(ob.sort_values("Rate"), x="Rate", y="department", orientation="h",
                      color="Rate", color_continuous_scale=["#E05C4B","#F5A623","#27AE60"],
                      range_x=[0, 100], labels={"department": "", "Rate": "Completion %"})
        fig5.add_vline(x=90, line_dash="dash", line_color="gray", annotation_text="Target 90%")
        fig5.update_layout(height=300, margin=dict(t=10, b=10), coloraxis_showscale=False)
        st.plotly_chart(fig5, use_container_width=True)

    with r:
        st.subheader("Avg Time to Hire (Last 12 Months)")
        tth = recent_hires.groupby("department")["time_to_hire_days"].mean().reset_index()
        tth.columns = ["department", "Avg Days"]
        fig6 = px.bar(tth.sort_values("Avg Days"), x="Avg Days", y="department", orientation="h",
                      color_discrete_sequence=["#6C63FF"], labels={"department": ""})
        fig6.add_vline(x=30, line_dash="dash", line_color="green", annotation_text="Target: 30d")
        fig6.update_layout(height=300, margin=dict(t=10, b=10))
        st.plotly_chart(fig6, use_container_width=True)

    st.subheader("New Hire Trend (Monthly)")
    nh = []
    for m in pd.date_range("2022-01-01", report_dt, freq="MS"):
        me = m + pd.offsets.MonthEnd(0)
        nh.append({"Month": m, "New Hires": len(df[(df["hire_date"] >= m) & (df["hire_date"] <= me)])})
    fig7 = px.bar(pd.DataFrame(nh), x="Month", y="New Hires",
                  color_discrete_sequence=["#27AE60"])
    fig7.update_layout(height=260, margin=dict(t=10, b=10))
    st.plotly_chart(fig7, use_container_width=True)

    st.markdown("---")
    st.subheader("💰 Compensation Distribution by Department")
    col_sal1, col_sal2 = st.columns(2)

    with col_sal1:
        fig_sal = px.box(active, x="department", y="gross_salary_eur",
                         color_discrete_sequence=["#2E5FA3"],
                         labels={"department": "", "gross_salary_eur": "Gross Salary (EUR)"},
                         title="Salary Range by Department")
        fig_sal.update_layout(height=340, margin=dict(t=40, b=10))
        st.plotly_chart(fig_sal, use_container_width=True)

    with col_sal2:
        fig_tenure_sal = px.scatter(active,
                                    x=(report_dt - active["hire_date"]).dt.days / 365,
                                    y="gross_salary_eur",
                                    color="department",
                                    color_discrete_sequence=px.colors.qualitative.Set2,
                                    labels={"x": "Tenure (years)", "gross_salary_eur": "Gross Salary (EUR)"},
                                    title="Salary vs Tenure",
                                    hover_data=["role", "location"])
        fig_tenure_sal.update_layout(height=340, margin=dict(t=40, b=10))
        st.plotly_chart(fig_tenure_sal, use_container_width=True)

# ── FLIGHT RISK ──────────────────────────────────────────────────────────────
with tab_risk:
    st.subheader("⚠️ Employee Flight Risk Scoring")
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
        st.subheader("Risk Distribution by Department")
        risk_dept = risk.groupby(["department", "Risk Level"], observed=True).size().reset_index(name="Count")
        fig_risk = px.bar(risk_dept, x="department", y="Count", color="Risk Level",
                          barmode="stack",
                          color_discrete_map={"🔴 High": "#E05C4B", "🟡 Medium": "#F5A623", "🟢 Low": "#27AE60"},
                          labels={"department": ""})
        fig_risk.update_layout(height=320, margin=dict(t=10, b=10))
        st.plotly_chart(fig_risk, use_container_width=True)

    with col_b:
        st.subheader("Risk Score vs Tenure")
        fig_scatter = px.scatter(risk, x="Tenure (months)", y="score",
                                 color="Risk Level",
                                 color_discrete_map={"🔴 High": "#E05C4B", "🟡 Medium": "#F5A623", "🟢 Low": "#27AE60"},
                                 hover_data=["department", "role"],
                                 labels={"score": "Risk Score"})
        fig_scatter.update_layout(height=320, margin=dict(t=10, b=10))
        st.plotly_chart(fig_scatter, use_container_width=True)

    st.subheader("High Risk Employee List")
    high_risk = risk[risk["Risk Level"] == "🔴 High"][[
        "employee_id", "department", "role", "location",
        "Tenure (months)", "onboarding_complete", "score", "Risk Level"
    ]].sort_values("score", ascending=False)
    st.dataframe(high_risk.rename(columns={"score": "Risk Score", "onboarding_complete": "Onboarding Done"}),
                 use_container_width=True, hide_index=True)

    st.caption("Risk factors: Tenure under 6 months (+35pts), incomplete onboarding (+25pts), high-attrition department (+25pts), fewer than 3 onboarding tasks done (+15pts).")

# ── TAB 4 ────────────────────────────────────────────────────────────────────
with tab4:
    l, r = st.columns(2)
    with l:
        st.subheader("Headcount by Location")
        lh = active.groupby("location").size().reset_index(name="HC")
        fig8 = px.bar(lh.sort_values("HC", ascending=False), x="location", y="HC",
                      color_discrete_sequence=["#2E5FA3"], labels={"location": "", "HC": "Headcount"})
        fig8.update_layout(height=300, margin=dict(t=10, b=10))
        st.plotly_chart(fig8, use_container_width=True)

    with r:
        st.subheader("Attrition Rate by Location (12m)")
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
        fig9.update_layout(height=300, margin=dict(t=10, b=10))
        st.plotly_chart(fig9, use_container_width=True)

    st.subheader("Department Breakdown by Location")
    dl = active.groupby(["location", "department"]).size().reset_index(name="Count")
    fig10 = px.bar(dl, x="location", y="Count", color="department", barmode="stack",
                   color_discrete_sequence=px.colors.qualitative.Set2,
                   labels={"location": "", "Count": "Headcount"})
    fig10.update_layout(height=340, margin=dict(t=10, b=10))
    st.plotly_chart(fig10, use_container_width=True)

# ── TAB 5 ────────────────────────────────────────────────────────────────────
with tab5:
    st.subheader("📊 Export Excel Report")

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
    st.subheader("🤖 AI-Generated People Insights")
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
