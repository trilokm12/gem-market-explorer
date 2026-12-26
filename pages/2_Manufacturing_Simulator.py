import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(
    page_title="India Manufacturing & Export Simulator",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- REAL FY26 INDIAN SME PEER DATASET ---
PEERS_DATA = [
    {"Company": "Master Components", "Cluster": "Molded Plastics (3926/3923)", "Revenue_Cr": 74, "EBITDA_%": 16.6, "ROCE_%": 26.6, "Exports_%": 6, "WC_Days": 48, "Note": "Nashik SME; electrical/auto OEMs"},
    {"Company": "Premium Plast", "Cluster": "Molded Plastics (3926/3923)", "Revenue_Cr": 82, "EBITDA_%": 17.3, "ROCE_%": 17.0, "Exports_%": 5, "WC_Days": 60, "Note": "CV moulding; 85% utilization"},
    {"Company": "Mold-Tek Packaging", "Cluster": "Molded Plastics (3926/3923)", "Revenue_Cr": 887, "EBITDA_%": 19.6, "ROCE_%": 16.0, "Exports_%": 5, "WC_Days": 55, "Note": "Hyderabad HQ; ₹42.1/kg EBITDA; pharma +220%"},
    {"Company": "Shaily Engg. Plastics", "Cluster": "Molded Plastics (3926/3923)", "Revenue_Cr": 991, "EBITDA_%": 29.0, "ROCE_%": 35.8, "Exports_%": 69, "WC_Days": 65, "Note": "Export leader; 31+ countries; healthcare/precision"},
    {"Company": "National Fitting", "Cluster": "Valves & Fittings (8481/7307)", "Revenue_Cr": 91, "EBITDA_%": 17.0, "ROCE_%": 15.5, "Exports_%": 73, "WC_Days": 85, "Note": "Export-led ductile-iron pipe fittings"},
    {"Company": "Rappid Valves", "Cluster": "Valves & Fittings (8481/7307)", "Revenue_Cr": 60, "EBITDA_%": 19.4, "ROCE_%": 16.2, "Exports_%": 5, "WC_Days": 90, "Note": "Marine & industrial valves; 85% utilization"},
    {"Company": "Atam Valves", "Cluster": "Valves & Fittings (8481/7307)", "Revenue_Cr": 47, "EBITDA_%": 10.5, "ROCE_%": 8.5, "Exports_%": 3, "WC_Days": 105, "Note": "Domestic dealer-heavy; margin compression in FY26"},
    {"Company": "Simmonds Marshall", "Cluster": "Fasteners & Tools (7318/8207)", "Revenue_Cr": 223, "EBITDA_%": 13.7, "ROCE_%": 15.0, "Exports_%": 10, "WC_Days": 75, "Note": "Pune; self-locking nuts & cold-forged fasteners"},
    {"Company": "Sterling Tools", "Cluster": "Fasteners & Tools (7318/8207)", "Revenue_Cr": 726, "EBITDA_%": 15.3, "ROCE_%": 16.0, "Exports_%": 8, "WC_Days": 65, "Note": "Standalone high-tensile auto fasteners"},
    {"Company": "Forbes Precision Tools", "Cluster": "Fasteners & Tools (7318/8207)", "Revenue_Cr": 251, "EBITDA_%": 21.1, "ROCE_%": 20.0, "Exports_%": 15, "WC_Days": 95, "Note": "Cutting tools (drills/taps); 67.8% gross margin"},
    {"Company": "Om Galaxy", "Cluster": "Toolroom / Molds (8480)", "Revenue_Cr": 60, "EBITDA_%": 21.0, "ROCE_%": 22.2, "Exports_%": 10, "WC_Days": 80, "Note": "Auto moulds + Hot Runner Systems (BSE SME)"},
    {"Company": "Iykot Hitech Toolroom", "Cluster": "Toolroom / Molds (8480)", "Revenue_Cr": 12, "EBITDA_%": -5.0, "ROCE_%": -39.4, "Exports_%": 0, "WC_Days": 146, "Note": "Cautionary: standalone job-shop, stretched WC"},
]
peers_df = pd.DataFrame(PEERS_DATA)

# --- CLUSTER DEFAULT PRESETS (2026 INDIA BENCHMARKS) ---
PRESETS = {
    "Molded Plastics (3926/3923)": {
        "china_mach_usd": 95000, "aux_local_lakhs": 15.0, "tooling_lakhs": 20.0,
        "units_per_hr": 240, "rm_per_unit": 14.0, "sell_price": 30.0,
        "monthly_fixed_lakhs": 6.5, "power_per_hr": 380, "wc_days": 55,
        "shifts": 2, "util_pct": 65, "export_premium_pct": 15,
    },
    "Valves & Fittings (8481/7307)": {
        "china_mach_usd": 175000, "aux_local_lakhs": 35.0, "tooling_lakhs": 15.0,
        "units_per_hr": 18, "rm_per_unit": 420.0, "sell_price": 760.0,
        "monthly_fixed_lakhs": 11.0, "power_per_hr": 520, "wc_days": 95,
        "shifts": 2, "util_pct": 60, "export_premium_pct": 22,
    },
    "Fasteners & Tools (7318/8207)": {
        "china_mach_usd": 160000, "aux_local_lakhs": 30.0, "tooling_lakhs": 18.0,
        "units_per_hr": 600, "rm_per_unit": 7.5, "sell_price": 15.5,
        "monthly_fixed_lakhs": 9.5, "power_per_hr": 480, "wc_days": 80,
        "shifts": 2, "util_pct": 65, "export_premium_pct": 18,
    },
    "Toolroom / Molds (8480)": {
        "china_mach_usd": 210000, "aux_local_lakhs": 30.0, "tooling_lakhs": 10.0,
        "units_per_hr": 1.0, "rm_per_unit": 950.0, "sell_price": 2400.0,
        "monthly_fixed_lakhs": 12.0, "power_per_hr": 450, "wc_days": 85,
        "shifts": 2, "util_pct": 60, "export_premium_pct": 20,
    },
}

st.title("🏭 India Manufacturing & Export Unit Economics Simulator")
st.caption("Benchmark real FY26 Indian SME peers and stress-test China machinery CapEx, unit cost, working capital & payback before your April 2027 trip.")

# --- CUSTOM SIDEBAR NAVIGATION ---
st.sidebar.page_link("app.py", label="GeM Market Explorer", icon="📊")
st.sidebar.page_link("pages/2_Manufacturing_Simulator.py", label="Manufacturing Simulator", icon="🏭")
st.sidebar.divider()

# --- SIDEBAR CONTROLS ---
st.sidebar.header("🎛️ Plant Configuration")
cluster = st.sidebar.selectbox("1. Select Manufacturing Cluster", list(PRESETS.keys()))
p = PRESETS[cluster]

st.sidebar.subheader("2. China Machinery & CapEx")
usd_inr = st.sidebar.number_input("USD / INR Exchange Rate", 75.0, 105.0, 86.0, step=0.5)
china_usd = st.sidebar.number_input("China Machinery FOB Quote ($ USD)", 10000, 2000000, int(p["china_mach_usd"]), step=5000)
freight_bcd_pct = st.sidebar.slider("Sea Freight + Insurance + BCD (%)", 5.0, 25.0, 11.5, step=0.5,
                                    help="Typical capital goods: ~4% freight/insurance + 7.5% BCD (GST is recoverable ITC)")
aux_lakhs = st.sidebar.number_input("Local Auxiliaries, Setup & Utilities (₹ Lakhs)", 0.0, 500.0, float(p["aux_local_lakhs"]), step=2.5)
tooling_lakhs = st.sidebar.number_input("Initial Molds / Dies / Jigs (₹ Lakhs)", 0.0, 500.0, float(p["tooling_lakhs"]), step=2.5)
ts_subsidy = st.sidebar.checkbox("Apply Telangana TS-iPASS / T-IDEA Subsidy (15% CapEx Rebate)", value=False)

st.sidebar.subheader("3. Operations & Pricing")
unit_label = "Billable CNC Hrs / Hr" if "Toolroom" in cluster else "Output Units / Machine-Line Hr"
units_hr = st.sidebar.number_input(unit_label, 0.5, 5000.0, float(p["units_per_hr"]), step=1.0)
shifts = st.sidebar.radio("Shifts per Day (8 hrs each)", [1, 2, 3], index=p["shifts"] - 1, horizontal=True)
util_pct = st.sidebar.slider("Effective Capacity Utilization (%)", 25, 95, int(p["util_pct"]), step=5)
rm_unit = st.sidebar.number_input("Raw Material Cost per Unit (₹)", 0.5, 50000.0, float(p["rm_per_unit"]), step=0.5)
sell_price = st.sidebar.number_input("Domestic / GeM Selling Price per Unit (₹)", 1.0, 100000.0, float(p["sell_price"]), step=1.0)
export_share = st.sidebar.slider("Export Revenue Mix (%)", 0, 100, 25, step=5)
export_prem = st.sidebar.slider("FTA Export Realization Premium (%)", 0, 40, int(p["export_premium_pct"]), step=2)

st.sidebar.subheader("4. Overheads & Working Capital")
fixed_mo = st.sidebar.number_input("Monthly Fixed Costs: Rent, Staff, QA, Admin (₹ Lakhs)", 1.0, 100.0, float(p["monthly_fixed_lakhs"]), step=0.5)
power_hr = st.sidebar.number_input("Power & Consumables per Operating Hr (₹)", 50, 5000, int(p["power_per_hr"]), step=25)
wc_days = st.sidebar.slider("Net Working Capital Cycle (Days)", 20, 150, int(p["wc_days"]), step=5)

# --- CORE FINANCIAL ENGINE ---
mach_landed_lakhs = (china_usd * usd_inr / 1e5) * (1 + freight_bcd_pct / 100.0)
gross_capex_lakhs = mach_landed_lakhs + aux_lakhs + tooling_lakhs
subsidy_lakhs = gross_capex_lakhs * 0.15 if ts_subsidy else 0.0
net_capex_lakhs = gross_capex_lakhs - subsidy_lakhs

working_days_mo = 25
operating_hrs_mo = working_days_mo * shifts * 8 * (util_pct / 100.0)
monthly_units = operating_hrs_mo * units_hr
annual_units = monthly_units * 12

blended_price = sell_price * (1 - export_share / 100.0) + (sell_price * (1 + export_prem / 100.0)) * (export_share / 100.0)
annual_rev_lakhs = (annual_units * blended_price) / 1e5
annual_rm_lakhs = (annual_units * rm_unit) / 1e5
annual_power_lakhs = (operating_hrs_mo * 12 * power_hr) / 1e5
annual_fixed_lakhs = fixed_mo * 12

annual_ebitda_lakhs = annual_rev_lakhs - annual_rm_lakhs - annual_power_lakhs - annual_fixed_lakhs
ebitda_margin_pct = (annual_ebitda_lakhs / annual_rev_lakhs * 100.0) if annual_rev_lakhs > 0 else 0.0

depr_lakhs = net_capex_lakhs * 0.10
ebit_lakhs = annual_ebitda_lakhs - depr_lakhs
pat_lakhs = ebit_lakhs * 0.75 if ebit_lakhs > 0 else ebit_lakhs

wc_req_lakhs = (annual_rev_lakhs * wc_days) / 365.0
total_capital_lakhs = net_capex_lakhs + wc_req_lakhs
roce_pct = (ebit_lakhs / total_capital_lakhs * 100.0) if total_capital_lakhs > 0 else 0.0
payback_yrs = (net_capex_lakhs / (pat_lakhs + depr_lakhs)) if (pat_lakhs + depr_lakhs) > 0 else np.nan

unit_rm = rm_unit
unit_power = power_hr / units_hr
unit_fixed = (annual_fixed_lakhs * 1e5) / annual_units if annual_units > 0 else 0
unit_total_cost = unit_rm + unit_power + unit_fixed
unit_ebitda = blended_price - unit_total_cost

contrib_per_hr = (blended_price - rm_unit) * units_hr - power_hr
max_hrs_mo = working_days_mo * shifts * 8
be_hrs_mo = (fixed_mo * 1e5) / contrib_per_hr if contrib_per_hr > 0 else np.nan
be_util_pct = (be_hrs_mo / max_hrs_mo * 100.0) if pd.notna(be_hrs_mo) else np.nan

# --- KPI STRIP (COMPACT SUBTITLES — NO CLIPPING) ---
k1, k2, k3 = st.columns(3)
k1.metric("Net Plant CapEx", f"₹{net_capex_lakhs/100:.2f} Cr", f"WC: ₹{wc_req_lakhs:.0f} L", border=True)
k2.metric("Annual Revenue", f"₹{annual_rev_lakhs/100:.2f} Cr", f"Price: ₹{blended_price:,.1f}/u", border=True)
k3.metric("Annual EBITDA", f"₹{annual_ebitda_lakhs/100:.2f} Cr", f"Margin: {ebitda_margin_pct:.1f}%", border=True)

k4, k5, k6 = st.columns(3)
k4.metric("Simulated ROCE", f"{roce_pct:.1f}%", f"Cap: ₹{total_capital_lakhs/100:.2f} Cr", border=True)
k5.metric("Cash Payback Period", f"{payback_yrs:.1f} yrs" if pd.notna(payback_yrs) and payback_yrs < 30 else "Loss / >30y",
          f"PAT: ₹{pat_lakhs:.1f} L/yr", border=True)
k6.metric("Break-Even Utilization", f"{be_util_pct:.1f}%" if pd.notna(be_util_pct) else "N/A",
          f"Current: {util_pct}%", border=True)

# --- TABS ---
tab1, tab2, tab3 = st.tabs([
    "📊 Peer Benchmark Radar",
    "⚙️ Unit Economics & Cost Bridge",
    "📈 Sensitivity & 3-Year Ramp",
])

with tab1:
    st.subheader("Where Your Simulated Plant Sits vs. Real FY26 Indian SME Peers")
    sim_point = pd.DataFrame([{
        "Company": "⭐ YOUR SIMULATED PLANT",
        "Cluster": cluster,
        "Revenue_Cr": max(annual_rev_lakhs / 100.0, 5.0),
        "EBITDA_%": round(ebitda_margin_pct, 1),
        "ROCE_%": round(roce_pct, 1),
        "Exports_%": export_share,
        "WC_Days": wc_days,
        "Note": f"CapEx ₹{net_capex_lakhs/100:.2f} Cr | Payback {payback_yrs:.1f}y" if pd.notna(payback_yrs) else "Check assumptions"
    }])
    plot_peers = pd.concat([peers_df[peers_df["ROCE_%"] > 0], sim_point], ignore_index=True)

    fig_p = px.scatter(
        plot_peers, x="EBITDA_%", y="ROCE_%", size="Revenue_Cr", color="Cluster",
        text="Company", hover_data={"Exports_%": True, "WC_Days": True, "Note": True, "Revenue_Cr": ":.1f"},
        labels={"EBITDA_%": "EBITDA Margin (%)", "ROCE_%": "Return on Capital Employed — ROCE (%)"},
        title="FY26 Indian SME Peer Benchmarks vs. Your Simulated Plant"
    )
    fig_p.update_traces(textposition="top center", textfont_size=10)
    fig_p.update_layout(height=440, margin=dict(t=45, b=20))
    st.plotly_chart(fig_p, use_container_width=True)

    st.subheader("Full FY26 Indian SME Peer Table")
    st.dataframe(
        peers_df.sort_values(["Cluster", "ROCE_%"], ascending=[True, False]),
        use_container_width=True, hide_index=True,
        column_config={
            "Revenue_Cr": st.column_config.NumberColumn("FY26 Rev (₹ Cr)", format="₹%.0f"),
            "EBITDA_%": st.column_config.NumberColumn("EBITDA %", format="%.1f%%"),
            "ROCE_%": st.column_config.NumberColumn("ROCE %", format="%.1f%%"),
            "Exports_%": st.column_config.NumberColumn("Exports %", format="%d%%"),
            "WC_Days": st.column_config.NumberColumn("WC Days", format="%d d"),
        }
    )

with tab2:
    c1, c2 = st.columns(2)
    with c1:
        cost_df = pd.DataFrame({
            "Component": ["Raw Material", "Power & Consumables", "Fixed Overheads", "Unit EBITDA Margin"],
            "INR": [unit_rm, unit_power, unit_fixed, max(unit_ebitda, 0)],
        })
        fig_u = px.bar(cost_df, x="Component", y="INR", text_auto=".2f", color="Component",
                       color_discrete_sequence=["#0F766E", "#0369A1", "#64748B", "#D97706"],
                       labels={"INR": "₹ per Unit"},
                       title=f"Per-Unit Cost & Margin Build (Blended Price: ₹{blended_price:,.1f})")
        fig_u.update_layout(height=360, showlegend=False, margin=dict(t=45, b=20))
        st.plotly_chart(fig_u, use_container_width=True)

    with c2:
        capex_df = pd.DataFrame({
            "Item": ["China Machinery (Landed)", "Local Auxiliaries & Setup", "Initial Molds / Tooling", "Working Capital Pool"],
            "Lakhs": [mach_landed_lakhs, aux_lakhs, tooling_lakhs, wc_req_lakhs],
        })
        fig_cap = px.pie(capex_df, names="Item", values="Lakhs", hole=0.45,
                         color_discrete_sequence=["#0F766E", "#0369A1", "#D97706", "#475569"],
                         title=f"Total Capital Deployment (₹{total_capital_lakhs:.0f} Lakhs)")
        fig_cap.update_layout(height=360, margin=dict(t=45, b=20))
        st.plotly_chart(fig_cap, use_container_width=True)

    st.markdown("**Annual P&L Summary (₹ Lakhs)**")
    pnl = pd.DataFrame([
        {"Line Item": "Annual Revenue", "₹ Lakhs": round(annual_rev_lakhs, 1), "% of Rev": "100.0%"},
        {"Line Item": "(-) Raw Material Cost", "₹ Lakhs": round(-annual_rm_lakhs, 1), "% of Rev": f"{annual_rm_lakhs/annual_rev_lakhs*100:.1f}%"},
        {"Line Item": "(-) Power & Consumables", "₹ Lakhs": round(-annual_power_lakhs, 1), "% of Rev": f"{annual_power_lakhs/annual_rev_lakhs*100:.1f}%"},
        {"Line Item": "(-) Fixed Overheads (Rent, Staff, QA)", "₹ Lakhs": round(-annual_fixed_lakhs, 1), "% of Rev": f"{annual_fixed_lakhs/annual_rev_lakhs*100:.1f}%"},
        {"Line Item": "= EBITDA", "₹ Lakhs": round(annual_ebitda_lakhs, 1), "% of Rev": f"{ebitda_margin_pct:.1f}%"},
        {"Line Item": "(-) Depreciation (10% Blended)", "₹ Lakhs": round(-depr_lakhs, 1), "% of Rev": f"{depr_lakhs/annual_rev_lakhs*100:.1f}%"},
        {"Line Item": "= Profit After Tax (Est. 25% Tax)", "₹ Lakhs": round(pat_lakhs, 1), "% of Rev": f"{pat_lakhs/annual_rev_lakhs*100:.1f}%"},
    ])
    st.dataframe(pnl, use_container_width=True, hide_index=True)

with tab3:
    utils = list(range(30, 95, 5))
    sens_rows = []
    for u in utils:
        hrs = working_days_mo * shifts * 8 * (u / 100.0) * 12
        rev = (hrs * units_hr * blended_price) / 1e5
        eb = rev - (hrs * units_hr * rm_unit) / 1e5 - (hrs * power_hr) / 1e5 - annual_fixed_lakhs
        eb_m = (eb / rev * 100.0) if rev > 0 else 0
        sens_rows.append({"Utilization_%": u, "Annual_EBITDA_Lakhs": round(eb, 1), "EBITDA_Margin_%": round(eb_m, 1)})
    sens_df = pd.DataFrame(sens_rows)

    fig_s = go.Figure()
    fig_s.add_trace(go.Bar(x=sens_df["Utilization_%"], y=sens_df["Annual_EBITDA_Lakhs"], name="Annual EBITDA (₹ L)", marker_color="#0F766E"))
    fig_s.add_trace(go.Scatter(x=sens_df["Utilization_%"], y=sens_df["EBITDA_Margin_%"], name="EBITDA Margin (%)", yaxis="y2", mode="lines+markers", line=dict(color="#D97706", width=3)))
    fig_s.update_layout(
        title="Utilization Sensitivity: How Factory Ramp Drives Profit & Margin",
        xaxis_title="Capacity Utilization (%)",
        yaxis=dict(title="Annual EBITDA (₹ Lakhs)"),
        yaxis2=dict(title="EBITDA Margin (%)", overlaying="y", side="right", showgrid=False),
        legend=dict(orientation="h", y=1.12, x=0),
        height=380, margin=dict(t=60, b=20)
    )
    st.plotly_chart(fig_s, use_container_width=True)

    st.subheader("3-Year 'Triple-Engine' Ramp-Up Simulation")
    ramp = [
        ("Year 1 (GeM + Local B2B)", max(util_pct - 20, 35), 5),
        ("Year 2 (B2B + UK/UAE Exports)", util_pct, min(export_share, 35)),
        ("Year 3 (Scale + EU FTA Exports)", min(util_pct + 15, 85), min(export_share + 15, 65)),
    ]
    ramp_rows = []
    cum_cf = -net_capex_lakhs
    for yr_lbl, u_yr, exp_yr in ramp:
        hrs = working_days_mo * shifts * 8 * (u_yr / 100.0) * 12
        pr = sell_price * (1 - exp_yr / 100.0) + (sell_price * (1 + export_prem / 100.0)) * (exp_yr / 100.0)
        rev = (hrs * units_hr * pr) / 1e5
        eb = rev - (hrs * units_hr * rm_unit) / 1e5 - (hrs * power_hr) / 1e5 - annual_fixed_lakhs
        ebit_y = eb - depr_lakhs
        pat_y = ebit_y * 0.75 if ebit_y > 0 else ebit_y
        cash_gen = pat_y + depr_lakhs
        cum_cf += cash_gen
        ramp_rows.append({
            "Stage": yr_lbl, "Utilization": f"{u_yr}%", "Export Mix": f"{exp_yr}%",
            "Revenue (₹ Cr)": round(rev / 100.0, 2), "EBITDA (₹ L)": round(eb, 1),
            "Cash Generated (₹ L)": round(cash_gen, 1), "Cumulative Net Cash (₹ L)": round(cum_cf, 1)
        })
    st.dataframe(pd.DataFrame(ramp_rows), use_container_width=True, hide_index=True)
