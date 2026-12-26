import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(
    page_title="GeM 2026 Market Explorer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- STATE / REGION MAP FROM 2-DIGIT PIN ---
PIN2_STATE = {
    "11": "Delhi NCR", "12": "Haryana", "13": "Haryana",
    "14": "Punjab & CHD", "15": "Punjab & CHD", "16": "Punjab & CHD",
    "17": "Himachal Pradesh", "18": "J&K / Ladakh", "19": "J&K / Ladakh",
    **{str(p): "Uttar Pradesh & UK" for p in range(20, 29)},
    **{str(p): "Rajasthan" for p in range(30, 35)},
    **{str(p): "Gujarat" for p in range(36, 40)},
    **{str(p): "Maharashtra & Goa" for p in range(40, 45)},
    **{str(p): "Madhya Pradesh" for p in range(45, 49)},
    "49": "Chhattisgarh",
    "50": "Telangana",
    "51": "Andhra Pradesh", "52": "Andhra Pradesh", "53": "Andhra Pradesh",
    **{str(p): "Karnataka" for p in range(56, 60)},
    **{str(p): "Tamil Nadu & PY" for p in range(60, 65)},
    **{str(p): "Kerala" for p in range(67, 70)},
    **{str(p): "West Bengal" for p in range(70, 75)},
    **{str(p): "Odisha" for p in range(75, 78)},
    "78": "Assam", "79": "North-East",
    **{str(p): "Bihar & Jharkhand" for p in range(80, 86)},
}
MONTH_NAMES = {
    1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun",
    7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec"
}

SERVICE_PATTERN = (
    r"SERVICE|AMC|CMC|HIRING|MANPOWER|OUTSOURC|SECURITY|CLEANING|HOUSEKEEP|"
    r"CATERING|CANTEEN|LAUNDRY|TRANSPORT|HANDLING|MAINTENANCE|REPAIR|CALIBRATION|"
    r"CONSULTANCY|AUDIT|TRAINING|FACILITY|GUARD|DRIVER|TAXI|CAB|FLEET|LOGISTIC|"
    r"DRILLING|SURVEY|INSPECTION|TESTING|LEASE|RENTAL|SUBSCRIPTION|ANNUAL CONTRACT|"
    r"OPERATION|HOSTING|CLOUD|SANITATION|HORTICULTURE|PEST CONTROL"
)

SECTOR_RULES = [
    ("IT, Computers & Telecom",
     r"COMPUTER|LAPTOP|DESKTOP|PRINTER|TONER|CARTRIDGE|SERVER|NETWORK|SWITCH|ROUTER|"
     r"MONITOR|SCANNER|SOFTWARE|PROJECTOR|CCTV|BIOMETRIC|TABLET|MOBILE|TELECOM|FIBER|"
     r"OPTICAL|WORKSTATION|MFP|PHOTOCOPIER|KEYBOARD|MOUSE|SSD|HARD DISK|UPS"),
    ("Electrical, Power & Solar",
     r"CABLE|WIRE|BATTERY|BATTERIES|SOLAR|TRANSFORMER|GENERATOR|DG SET|INVERTER|LED|"
     r"LIGHT|LUMINAIRE|SWITCHGEAR|BREAKER|PANEL|MOTOR|PUMP|FAN|AIR CONDITION|COOLER|"
     r"STABILIZER|ELECTRICAL|POWER|METER|SUBSTATION|EARTHING|VOLT"),
    ("Vehicles, Fleet & Transport",
     r"CAB|TAXI|VEHICLE|BUS |TRUCK|TRANSPORT|FLEET|TYRE|TIRE|AUTOMOBILE|TRACTOR|"
     r"AMBULANCE|FORKLIFT|LOGISTIC|FREIGHT|HANDLING|DRIVER|FUEL|LUBRICANT|DIESEL"),
    ("AMC, Repair & Technical Services",
     r"AMC|CMC|MAINTENANCE|REPAIR|OVERHAUL|CALIBRATION|SERVICING|INSTALLATION|"
     r"COMMISSIONING|FABRICATION|DRILLING|TESTING|INSPECTION|SURVEY"),
    ("Manpower, Security & Facility",
     r"MANPOWER|SECURITY|HOUSEKEEP|CLEANING|SANITATION|FACILITY|GUARD|HORTICULTURE|"
     r"GARDEN|PEST|WASTE|CATERING|CANTEEN|FOOD|LAUNDRY|OUTSOURC|STAFF"),
    ("Furniture, Office & Stationery",
     r"CHAIR|TABLE|DESK|ALMIRAH|CABINET|FURNITURE|SOFA|BENCH|RACK|LOCKER|SAFE|VAULT|"
     r"PAPER|STATIONERY|FILE|FOLDER|PRINTING|BOARD|CURTAIN|CARPET|MATTRESS|BED"),
    ("Medical, Pharma & Lab",
     r"MEDICAL|HOSPITAL|SURGICAL|PHARMA|DRUG|MEDICINE|DIAGNOSTIC|LAB |LABORATORY|"
     r"MICROSCOPE|ANALYZER|REAGENT|CHEMICAL|SYRINGE|GLOVE|MASK|OXYGEN|ECG|X-RAY|"
     r"ULTRASOUND|DENTAL|HEALTH|CLINIC"),
    ("Fire, Safety & PPE",
     r"FIRE|EXTINGUISHER|SAFETY|HELMET|PPE|BOOT|SHOE|JACKET|UNIFORM|VEST|ALARM|HYDRANT|RESCUE"),
    ("Industrial, Civil & Hardware",
     r"PIPE|VALVE|STEEL|IRON|CEMENT|CONCRETE|PAINT|BOLT|NUT|FASTENER|BEARING|TOOL|"
     r"WELDING|COMPRESSOR|CRANE|HOIST|TANK|SHEET|PLATE|TUBE|CONSTRUCTION|CIVIL|"
     r"HARDWARE|SPARE|MACHINE|PLUMBING|WATER"),
]

@st.cache_data
def load_data():
    t = pd.read_parquet("data/explorer_tenders.parquet")
    s = pd.read_parquet("data/explorer_sellers.parquet")
    t["l1_price"] = t["l1_price"].astype("float64")
    t["spread"] = t["spread"].astype("float64")
    t["tech_pass"] = t["tech_pass"].astype("float64")
    t["state"] = t["pin2"].map(PIN2_STATE).fillna("Other / Unknown")

    cat_u = t["category"].fillna("UNKNOWN").astype(str).str.upper()
    t["offer_type"] = np.where(cat_u.str.contains(SERVICE_PATTERN, regex=True), "Services", "Goods")

    conds = [cat_u.str.contains(pat, regex=True) for _, pat in SECTOR_RULES]
    choices = [name for name, _ in SECTOR_RULES]
    t["sector"] = np.select(conds, choices, default="Other Goods & Services")

    t["ticket_bucket"] = pd.cut(
        t["l1_price"] / 1e5,
        bins=[0, 1, 5, 10, 25, 100, 10000],
        labels=["< ₹1L", "₹1–5L", "₹5–10L (0% Fee)", "₹10–25L", "₹25L–1Cr", "₹1–5Cr"]
    )
    return t, s

tenders, sellers = load_data()

# --- HEADER & QUICK DISCUSSION PRESETS ---
st.title("📊 GeM 2026 Market Intelligence Explorer")
st.caption("Interactive screening across 155k+ clean 2026 competitive tenders — pick a preset below or browse by Sector, Category & State in the left sidebar.")

preset = st.segmented_control(
    "Quick Discussion Presets",
    options=[
        "All Market",
        "🌱 Easy Entry (≤₹10L)",
        "💰 High Margin (≥10% Spread)",
        "⚡ Low Competition (1–3 Bidders)",
        "🏢 MSE Wedge (Non-MSE Wins)",
    ],
    default="All Market",
)
if preset is None:
    preset = "All Market"

# --- CASCADING SIDEBAR FILTERS ---
st.sidebar.page_link("app.py", label="GeM Market Explorer", icon="📊")
st.sidebar.page_link("pages/2_Manufacturing_Simulator.py", label="Manufacturing Simulator", icon="🏭")
st.sidebar.divider()
st.sidebar.header("🎛️ Market Filters")

# 1. Geography
geo_mode = st.sidebar.radio(
    "Geography",
    ["All India", "Telangana & AP", "Pick States", "Exact PIN-2"],
)
sel_states, sel_pins = [], []
if geo_mode == "Telangana & AP":
    sel_pins = ["50", "51", "52", "53"]
elif geo_mode == "Pick States":
    state_opts = sorted([x for x in tenders["state"].unique() if x != "Other / Unknown"])
    sel_states = st.sidebar.multiselect("Select States", state_opts, default=["Telangana", "Andhra Pradesh"])
elif geo_mode == "Exact PIN-2":
    pin_opts = sorted([p for p in tenders["pin2"].dropna().unique() if p != "Unknown"])
    sel_pins = st.sidebar.multiselect("Select 2-Digit PINs", pin_opts, default=["50", "53"])

# Apply geography first so downstream dropdowns reflect the chosen region
df = tenders.copy()
if sel_pins:
    df = df[df["pin2"].isin(sel_pins)]
if sel_states:
    df = df[df["state"].isin(sel_states)]

# 2. Cascading Offer Type -> Sector -> Category Dropdowns
st.sidebar.divider()
offer_type = st.sidebar.segmented_control(
    "Offer Type",
    options=["All", "Goods", "Services"],
    default="All",
)
if offer_type in ("Goods", "Services"):
    df = df[df["offer_type"] == offer_type]

sector_opts = df.groupby("sector")["l1_price"].sum().sort_values(ascending=False).index.tolist()
sel_sectors = st.sidebar.multiselect(
    "Sector / Domain",
    sector_opts,
    placeholder="All sectors (pick one or more)",
)
if sel_sectors:
    df = df[df["sector"].isin(sel_sectors)]

cat_opts = df.groupby("category")["l1_price"].sum().sort_values(ascending=False).head(250).index.tolist()
sel_cats = st.sidebar.multiselect(
    "Specific Category (Top 250 in slice)",
    cat_opts,
    placeholder="All categories (scroll or type)",
)
if sel_cats:
    df = df[df["category"].isin(sel_cats)]

# 3. Buyer Ministry & Organisation Dropdowns
st.sidebar.divider()
min_opts = df.groupby("ministry")["l1_price"].sum().sort_values(ascending=False).head(50).index.tolist()
sel_ministries = st.sidebar.multiselect(
    "Buyer Ministry / Dept",
    min_opts,
    placeholder="All ministries",
)
if sel_ministries:
    df = df[df["ministry"].isin(sel_ministries)]

org_opts = df.groupby("buyer_org")["l1_price"].sum().sort_values(ascending=False).head(200).index.tolist()
sel_orgs = st.sidebar.multiselect(
    "Buyer Organisation (Top 200 in slice)",
    org_opts,
    placeholder="All buyers (e.g. Railway, SBI, HPCL)",
)
if sel_orgs:
    df = df[df["buyer_org"].isin(sel_orgs)]

# 4. Ticket, Competition & Margin
st.sidebar.divider()
zero_fee = st.sidebar.checkbox("Zero-Fee Bracket Only (≤ ₹10L)", value=(preset == "🌱 Easy Entry (≤₹10L)"))
max_cap = 10.0 if zero_fee else 500.0
ticket_range = st.sidebar.slider("Winning L1 Ticket (₹ Lakhs)", 0.25, max_cap, (0.25, max_cap), step=0.25)

default_bidders = (1, 3) if preset == "⚡ Low Competition (1–3 Bidders)" else ((1, 5) if preset == "🌱 Easy Entry (≤₹10L)" else (1, 25))
bidder_range = st.sidebar.slider("Bidders per Tender", 1, 25, default_bidders)

default_spread = 10 if preset == "💰 High Margin (≥10% Spread)" else 0
min_spread = st.sidebar.slider("Min L2–L1 Price Spread (%)", 0, 50, default_spread, step=1)

# 5. Eligibility, Mode & Time
st.sidebar.divider()
low_to_only = st.sidebar.checkbox("Low Turnover Only (≤ ₹10L)", value=(preset == "🌱 Easy Entry (≤₹10L)"))
ra_filter = st.sidebar.selectbox("Tender Mode", ["All", "Sealed Bid Only", "Reverse Auction Only"])
default_mse_idx = 2 if preset == "🏢 MSE Wedge (Non-MSE Wins)" else 0
mse_filter = st.sidebar.selectbox("Winner Tag", ["All", "MSE / MII Winners", "Non-MSE Winners"], index=default_mse_idx)
month_range = st.sidebar.slider("2026 Month Range", 1, 12, (1, 12))

# 6. Optional Advanced Keyword Filter (Collapsed)
with st.sidebar.expander("🔎 Advanced Keyword Filter", expanded=False):
    kw_inc = st.text_input("Include Keywords (comma-separated)", placeholder="e.g. solar, lithium")
    kw_exc = st.text_input("Exclude Keywords (comma-separated)", placeholder="e.g. toner, printer")

# --- APPLY REMAINING FILTERS ---
if kw_inc.strip():
    terms = [t.strip() for t in kw_inc.split(",") if t.strip()]
    df = df[df["category"].str.contains("|".join(terms), case=False, na=False)]
if kw_exc.strip():
    terms = [t.strip() for t in kw_exc.split(",") if t.strip()]
    df = df[~df["category"].str.contains("|".join(terms), case=False, na=False)]

df = df[df["l1_price"].between(ticket_range[0] * 1e5, ticket_range[1] * 1e5)]
if bidder_range[1] == 25:
    df = df[df["n_bidders"] >= bidder_range[0]]
else:
    df = df[df["n_bidders"].between(bidder_range[0], bidder_range[1])]
if min_spread > 0:
    df = df[df["spread"].fillna(0) >= min_spread / 100.0]
if low_to_only:
    df = df[df["low_turnover"] == 1]
if ra_filter == "Sealed Bid Only":
    df = df[df["has_ra"] == 0]
elif ra_filter == "Reverse Auction Only":
    df = df[df["has_ra"] == 1]
if mse_filter == "MSE / MII Winners":
    df = df[df["winner_mse_mii"] == 1]
elif mse_filter == "Non-MSE Winners":
    df = df[df["winner_mse_mii"] == 0]
if month_range != (1, 12):
    df = df[df["month"].between(month_range[0], month_range[1])]

if len(df) == 0:
    st.warning("No tenders match this filter combination. Try loosening the spread, bidder count, or dropdown selections.")
    st.stop()

# --- KPI STRIP (3x2 CARD GRID — NEVER TRUNCATES) ---
spend_cr = df["l1_price"].sum() / 1e7
spend_str = f"₹{spend_cr:,.0f} Cr" if spend_cr >= 100 else f"₹{spend_cr:,.2f} Cr"
med_spread = f"{df['spread'].median()*100:.1f}%" if df["spread"].notna().any() else "N/A"

r1c1, r1c2, r1c3 = st.columns(3)
r1c1.metric("Clean Tenders", f"{len(df):,}", border=True)
r1c2.metric("Total L1 Spend", spend_str, border=True)
r1c3.metric("Median Order", f"₹{df['l1_price'].median()/1e5:,.2f} L", border=True)

r2c1, r2c2, r2c3 = st.columns(3)
r2c1.metric("Avg Bidders", f"{df['n_bidders'].mean():.2f}", border=True)
r2c2.metric("Median L2–L1 Spread", med_spread, border=True)
r2c3.metric("Tech Pass Rate", f"{df['tech_pass'].mean()*100:.1f}%", border=True)

# --- DYNAMIC CATEGORY SUMMARY ---
has_narrow_filter = bool(
    sel_pins or sel_states or sel_sectors or sel_cats or sel_ministries or sel_orgs
    or kw_inc.strip() or min_spread > 0 or offer_type in ("Goods", "Services")
)
min_t = 3 if has_narrow_filter else 15

cat = df.groupby("category").agg(
    Sector=("sector", "first"),
    Type=("offer_type", "first"),
    Tenders=("l1_price", "count"),
    Spend_Cr=("l1_price", lambda x: x.sum() / 1e7),
    Med_L1_L=("l1_price", lambda x: x.median() / 1e5),
    Avg_Bidders=("n_bidders", "mean"),
    Low_Turnover=("low_turnover", "mean"),
    Tech_Pass=("tech_pass", "mean"),
    Med_Spread=("spread", "median"),
    Non_MSE_Win=("winner_mse_mii", lambda x: 1.0 - x.mean()),
    Pct_RA=("has_ra", "mean"),
).reset_index()

cs = df.groupby(["category", "winner"])["l1_price"].sum().reset_index()
top5 = cs.sort_values(["category", "l1_price"], ascending=[True, False]).groupby("category").head(5).groupby("category")["l1_price"].sum()
tot = cs.groupby("category")["l1_price"].sum()
conc = (top5 / tot).clip(0, 1).rename("Top5_Share").reset_index()

cat = cat.merge(conc, on="category", how="left")
cat = cat[cat["Tenders"] >= min_t].copy()
if len(cat) > 0:
    comp_s = 1.0 - ((cat["Avg_Bidders"].clip(1, 15) - 3.5).abs() / 11.5)
    spr_s = cat["Med_Spread"].fillna(0.05).clip(0, 0.40) / 0.40
    cat["Entry_Ease"] = (25 * cat["Low_Turnover"] + 25 * cat["Tech_Pass"] + 20 * (1 - cat["Top5_Share"]) + 15 * comp_s + 15 * spr_s).round(1)

# --- 5 CLEAN, COMPACT TABS ---
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🧭 Pulse",
    "🎯 Opportunities",
    "📈 Trends & MSE",
    "🏢 Companies",
    "🏛️ Repeat Buyers",
])

# ==========================================
# TAB 1: MARKET PULSE (SIMPLE VISUAL CHARTS)
# ==========================================
with tab1:
    m_df = df[df["month"].between(1, 12)].groupby("month").agg(
        Tenders=("l1_price", "count"),
        Spend_Cr=("l1_price", lambda x: x.sum() / 1e7)
    ).reset_index()
    m_df["Month"] = m_df["month"].map(MONTH_NAMES)

    bar_fmt = "₹%{y:,.0f}" if (len(m_df) and m_df["Spend_Cr"].max() >= 100) else "₹%{y:,.1f}"

    fig_trend = go.Figure()
    fig_trend.add_trace(go.Bar(
        x=m_df["Month"], y=m_df["Spend_Cr"], name="Spend (₹ Cr)",
        marker_color="#2EC4B6",
        texttemplate=bar_fmt,
        textposition="outside",
        hovertemplate="Month: %{x}<br>Spend: ₹%{y:,.1f} Cr<extra></extra>",
    ))
    fig_trend.add_trace(go.Scatter(
        x=m_df["Month"], y=m_df["Tenders"], name="Tender Count",
        yaxis="y2", mode="lines+markers", line=dict(color="#F4A261", width=3),
        hovertemplate="Month: %{x}<br>Tenders: %{y:,}<extra></extra>",
    ))
    fig_trend.update_layout(
        title="2026 Monthly Procurement Trend (Spend vs. Volume)",
        yaxis=dict(title="Total Spend (₹ Cr)"),
        yaxis2=dict(title="Tenders", overlaying="y", side="right", showgrid=False),
        legend=dict(orientation="h", y=1.12, x=0),
        height=350, margin=dict(t=65, b=20)
    )
    st.plotly_chart(fig_trend, use_container_width=True)

    col1, col2 = st.columns(2)
    with col1:
        view_dim = st.radio("View Top 10 Spend by:", ["Categories", "Broad Sectors"], horizontal=True, label_visibility="collapsed")
        if view_dim == "Broad Sectors":
            top_left = df.groupby("sector")["l1_price"].sum().div(1e7).nlargest(10).sort_values().reset_index()
            top_left.columns = ["Label", "Spend (₹ Cr)"]
            left_title = "Top Sectors by Spend (₹ Cr)"
        else:
            top_left = df.groupby("category")["l1_price"].sum().div(1e7).nlargest(10).sort_values().reset_index()
            top_left.columns = ["Label", "Spend (₹ Cr)"]
            left_title = "Top 10 Categories by Spend (₹ Cr)"

        fig_c = px.bar(top_left, x="Spend (₹ Cr)", y="Label", orientation="h",
                       text_auto=".1f", color_discrete_sequence=["#00B4D8"],
                       title=left_title)
        fig_c.update_layout(height=360, margin=dict(t=45, b=20), yaxis_title="")
        st.plotly_chart(fig_c, use_container_width=True)

    with col2:
        st.write("")  # Align height with radio button on left
        top_mins = df.groupby("ministry")["l1_price"].sum().div(1e7).nlargest(10).sort_values().reset_index()
        top_mins.columns = ["Ministry / Dept", "Spend (₹ Cr)"]
        fig_m = px.bar(top_mins, x="Spend (₹ Cr)", y="Ministry / Dept", orientation="h",
                       text_auto=".1f", color_discrete_sequence=["#4EA8DE"],
                       title="Top 10 Ministries / Buyer Ecosystems (₹ Cr)")
        fig_m.update_layout(height=360, margin=dict(t=45, b=20), yaxis_title="")
        st.plotly_chart(fig_m, use_container_width=True)

    col3, col4 = st.columns(2)
    with col3:
        bkt = df.groupby("ticket_bucket", observed=False).agg(
            Tenders=("l1_price", "count"), Spend_Cr=("l1_price", lambda x: x.sum() / 1e7)
        ).reset_index()
        fig_b = px.bar(bkt, x="ticket_bucket", y="Spend_Cr", text_auto=".1f",
                       hover_data={"Tenders": ":,"}, color_discrete_sequence=["#2EC4B6"],
                       labels={"ticket_bucket": "Order Size Bracket", "Spend_Cr": "Spend (₹ Cr)"},
                       title="Where the Money Sits: Spend by Ticket Size")
        fig_b.update_layout(height=330, margin=dict(t=45, b=20))
        st.plotly_chart(fig_b, use_container_width=True)

    with col4:
        st_df = df[df["state"] != "Other / Unknown"].groupby("state")["l1_price"].sum().div(1e7).nlargest(10).sort_values().reset_index()
        st_df.columns = ["State / Region", "Spend (₹ Cr)"]
        fig_s = px.bar(st_df, x="Spend (₹ Cr)", y="State / Region", orientation="h",
                       text_auto=".1f", color_discrete_sequence=["#F4A261"],
                       title="Top 10 States / Regions by Spend (₹ Cr)")
        fig_s.update_layout(height=330, margin=dict(t=45, b=20), yaxis_title="")
        st.plotly_chart(fig_s, use_container_width=True)

# ==========================================
# TAB 2: OPPORTUNITY SHORTLIST & DRILL-DOWN
# ==========================================
with tab2:
    if len(cat) == 0:
        st.info("Too few tenders per category for aggregation. Try broadening your sidebar filters.")
    else:
        col_a, col_b = st.columns([2.2, 1])
        with col_a:
            plot_df = cat.sort_values("Spend_Cr", ascending=False).head(60).copy()
            plot_df["Spread_%"] = (plot_df["Med_Spread"] * 100).round(1)
            fig_sc = px.scatter(
                plot_df, x="Entry_Ease", y="Spread_%", size="Spend_Cr", color="Top5_Share",
                hover_name="category",
                hover_data={"Sector": True, "Med_L1_L": ":.2f", "Avg_Bidders": ":.1f", "Tenders": True, "Top5_Share": ":.0%"},
                color_continuous_scale="Tealrose",
                labels={"Entry_Ease": "Entry Ease Score (0–100)", "Spread_%": "Median Spread (%)", "Top5_Share": "Top-5 Share"},
                title="Top 60 Categories: Entry Ease vs. Margin Spread"
            )
            fig_sc.add_vline(x=plot_df["Entry_Ease"].median(), line_dash="dot", line_color="gray", opacity=0.5)
            fig_sc.add_hline(y=plot_df["Spread_%"].median(), line_dash="dot", line_color="gray", opacity=0.5)
            fig_sc.update_layout(height=400, margin=dict(t=45, b=20))
            st.plotly_chart(fig_sc, use_container_width=True)

        with col_b:
            st.markdown("""
            **How to Spot Sweet Spots:**
            - **Top-Right Quadrant:** Easier entry + wider L2–L1 margin headroom.
            - **Bigger Bubbles:** Larger 2026 ₹ Cr spend.
            - **Teal Bubbles:** Fragmented market (no dominant oligopoly).
            - **Pink Bubbles:** Concentrated among Top 5 suppliers.
            """)
            disp = cat.sort_values(["Entry_Ease", "Spend_Cr"], ascending=[False, False]).head(200)
            st.download_button(
                "⬇️ Download Shortlist (CSV)",
                data=disp.to_csv(index=False).encode("utf-8"),
                file_name="gem_2026_opportunity_shortlist.csv",
                mime="text/csv",
                use_container_width=True,
            )

        st.divider()
        st.subheader("🔎 Instant Category Deep-Dive")
        cat_choices = disp["category"].tolist()
        picked_cat = st.selectbox("Pick any category to inspect its monthly trend, top winners & repeat buyers:", cat_choices)

        if picked_cat:
            cdf = df[df["category"] == picked_cat]
            d1, d2, d3 = st.columns([1.2, 1, 1])
            with d1:
                cm = cdf[cdf["month"].between(1, 12)].groupby("month")["l1_price"].sum().div(1e5).reindex(range(1, 13), fill_value=0).reset_index()
                cm["Month"] = cm["month"].map(MONTH_NAMES)
                fig_cm = px.area(cm, x="Month", y="l1_price", markers=True,
                                 labels={"l1_price": "Spend (₹ Lakhs)"},
                                 title=f"Monthly Trend: {picked_cat[:30]}")
                fig_cm.update_traces(line_color="#00B4D8", fillcolor="rgba(0, 180, 216, 0.2)")
                fig_cm.update_layout(height=270, margin=dict(t=40, b=10))
                st.plotly_chart(fig_cm, use_container_width=True)
            with d2:
                st.markdown("**Top 5 Winning Companies**")
                cw = cdf.groupby("winner").agg(Wins=("l1_price", "count"), Spend_L=("l1_price", lambda x: round(x.sum()/1e5, 1))).sort_values("Spend_L", ascending=False).head(5).reset_index()
                st.dataframe(cw, use_container_width=True, hide_index=True)
            with d3:
                st.markdown("**Top 5 Buying Organisations**")
                cb = cdf.groupby(["buyer_org", "state"]).agg(Tenders=("l1_price", "count"), Spend_L=("l1_price", lambda x: round(x.sum()/1e5, 1))).sort_values("Tenders", ascending=False).head(5).reset_index()
                st.dataframe(cb, use_container_width=True, hide_index=True)

        st.subheader("Full Filtered Shortlist")
        st.dataframe(
            disp[["category", "Sector", "Type", "Entry_Ease", "Tenders", "Spend_Cr", "Med_L1_L", "Avg_Bidders", "Tech_Pass", "Med_Spread", "Top5_Share", "Pct_RA"]],
            use_container_width=True, hide_index=True,
            column_config={
                "category": "Item Category",
                "Entry_Ease": st.column_config.ProgressColumn("Entry Ease", min_value=0, max_value=100, format="%.1f"),
                "Spend_Cr": st.column_config.NumberColumn("Spend (₹ Cr)", format="₹%.2f"),
                "Med_L1_L": st.column_config.NumberColumn("Med L1 (₹ L)", format="₹%.2f"),
                "Avg_Bidders": st.column_config.NumberColumn("Avg Bidders", format="%.1f"),
                "Tech_Pass": st.column_config.NumberColumn("Tech Pass", format="%.0%%"),
                "Med_Spread": st.column_config.NumberColumn("L2–L1 Spread", format="%.1%%"),
                "Top5_Share": st.column_config.NumberColumn("Top-5 Share", format="%.0%%"),
                "Pct_RA": st.column_config.NumberColumn("% RA", format="%.0%%"),
            }
        )

# ==========================================
# TAB 3: RISING TRENDS & MSE WEDGE
# ==========================================
with tab3:
    df_h = df[df["month"].between(1, 12)].copy()
    df_h["half"] = np.where(df_h["month"] <= 6, "H1", "H2")
    piv = df_h.pivot_table(index="category", columns="half", values="l1_price", aggfunc=["count", "sum"], fill_value=0)
    piv.columns = [f"{a}_{b}" for a, b in piv.columns]
    for c in ["count_H1", "count_H2", "sum_H1", "sum_H2"]:
        if c not in piv.columns:
            piv[c] = 0
    min_h = 3 if has_narrow_filter else 10
    ris = piv[(piv["count_H1"] >= min_h) & (piv["count_H2"] >= min_h)].copy()
    ris["Tender_Growth_%"] = ((ris["count_H2"] - ris["count_H1"]) / ris["count_H1"] * 100).round(1)
    ris["H2_Spend_Cr"] = (ris["sum_H2"] / 1e7).round(2)
    ris = ris.reset_index().sort_values("Tender_Growth_%", ascending=False)

    col_r1, col_r2 = st.columns([1.2, 1])
    with col_r1:
        top_ris = ris.head(15).sort_values("Tender_Growth_%")
        if len(top_ris) > 0:
            fig_r = px.bar(
                top_ris, x="Tender_Growth_%", y="category", orientation="h",
                color="H2_Spend_Cr", color_continuous_scale="Teal",
                text_auto=".0f",
                labels={"Tender_Growth_%": "Tender Growth % (H2 vs H1)", "H2_Spend_Cr": "H2 Spend (₹ Cr)"},
                title="Top 15 Fastest-Rising Categories (H2 vs H1)"
            )
            fig_r.update_layout(height=420, margin=dict(t=45, b=20), yaxis_title="")
            st.plotly_chart(fig_r, use_container_width=True)
        else:
            st.info("Not enough H1 & H2 volume in this slice to compute growth.")

    with col_r2:
        st.markdown("**Compare Monthly Spend Trends (Pick up to 4)**")
        comp_pool = df.groupby("category")["l1_price"].sum().nlargest(100).index.tolist()
        picked_multi = st.multiselect("Select categories to compare", comp_pool, default=comp_pool[:3], max_selections=4)
        if picked_multi:
            mc = df[df["category"].isin(picked_multi) & df["month"].between(1, 12)].groupby(["month", "category"])["l1_price"].sum().div(1e5).reset_index()
            mc["Month"] = mc["month"].map(MONTH_NAMES)
            fig_mc = px.line(mc, x="Month", y="l1_price", color="category", markers=True,
                             labels={"l1_price": "Spend (₹ Lakhs)", "category": "Category"},
                             title="Side-by-Side 2026 Monthly Spend")
            fig_mc.update_layout(height=345, margin=dict(t=40, b=10), legend=dict(orientation="h", y=-0.25))
            st.plotly_chart(fig_mc, use_container_width=True)

    st.divider()
    st.subheader("🏢 MSE Purchase-Preference Wedge (Non-MSE Dominated Niches)")
    st.caption("Categories with ≥40% non-MSE winners where an Udyam/MSE seller gets the L1+15% price-matching preference.")
    if len(cat) > 0:
        mse_w = cat[cat["Non_MSE_Win"] >= 0.40].sort_values(["Spend_Cr", "Med_Spread"], ascending=[False, False]).head(100)
        st.dataframe(
            mse_w[["category", "Sector", "Tenders", "Spend_Cr", "Med_L1_L", "Non_MSE_Win", "Med_Spread", "Entry_Ease"]],
            use_container_width=True, hide_index=True,
            column_config={
                "Spend_Cr": st.column_config.NumberColumn("Spend (₹ Cr)", format="₹%.2f"),
                "Med_L1_L": st.column_config.NumberColumn("Med L1 (₹ L)", format="₹%.2f"),
                "Non_MSE_Win": st.column_config.NumberColumn("% Won by Non-MSE", format="%.0%%"),
                "Med_Spread": st.column_config.NumberColumn("L2–L1 Spread", format="%.1%%"),
            }
        )

# ==========================================
# TAB 4: COMPANY X-RAY
# ==========================================
with tab4:
    st.subheader("Competitor Profile & Winning Playbook")
    local_winners = df.groupby("winner")["l1_price"].sum().sort_values(ascending=False).head(500).index.tolist()
    chosen = st.selectbox("Select a Winning Company (ranked by ₹ won in current filter)", local_winners)

    if chosen:
        s_row = sellers[sellers["seller"] == chosen]
        w_df = df[df["winner"] == chosen]

        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Won (Filtered)", f"₹{w_df['l1_price'].sum()/1e7:,.2f} Cr", border=True)
        c2.metric("Wins (Filtered)", f"{len(w_df):,}", border=True)
        if len(s_row) > 0:
            r = s_row.iloc[0]
            c3.metric("2026 Win Rate", f"{r['fin_win_rate']*100:.1f}%", border=True)
            c4.metric("Tech Pass Rate", f"{r['tech_pass']*100:.1f}%" if pd.notna(r["tech_pass"]) else "N/A", border=True)
            c5.metric("MSE/MII Tag", "Yes" if r["mse_mii"] == 1 else "No", border=True)

        w1, w2 = st.columns(2)
        with w1:
            wm = w_df[w_df["month"].between(1, 12)].groupby("month")["l1_price"].sum().div(1e5).reindex(range(1, 13), fill_value=0).reset_index()
            wm["Month"] = wm["month"].map(MONTH_NAMES)
            fig_wm = px.bar(wm, x="Month", y="l1_price", text_auto=".1f", color_discrete_sequence=["#2EC4B6"],
                            labels={"l1_price": "Won Value (₹ Lakhs)"}, title="Monthly Wins in 2026")
            fig_wm.update_layout(height=300, margin=dict(t=40, b=10))
            st.plotly_chart(fig_wm, use_container_width=True)
        with w2:
            wc = w_df.groupby("category")["l1_price"].sum().div(1e5).nlargest(8).sort_values().reset_index()
            wc.columns = ["Category", "Won (₹ Lakhs)"]
            fig_wc = px.bar(wc, x="Won (₹ Lakhs)", y="Category", orientation="h", text_auto=".1f",
                            color_discrete_sequence=["#00B4D8"], title="Top Categories Won")
            fig_wc.update_layout(height=300, margin=dict(t=40, b=10), yaxis_title="")
            st.plotly_chart(fig_wc, use_container_width=True)

        st.markdown("**Top Buyer Organisations Supplied**")
        top_b = w_df.groupby(["buyer_org", "state", "pin2"]).agg(
            Wins=("l1_price", "count"),
            Spend_L=("l1_price", lambda x: round(x.sum() / 1e5, 2)),
            Med_Order_L=("l1_price", lambda x: round(x.median() / 1e5, 2))
        ).sort_values("Spend_L", ascending=False).head(15).reset_index()
        st.dataframe(top_b, use_container_width=True, hide_index=True)

# ==========================================
# TAB 5: REPEAT BUYERS RADAR
# ==========================================
with tab5:
    st.subheader("Repeat Buyers Radar (Recurring Same-Item Demand)")
    rb = df.groupby(["buyer_org", "ministry", "state", "pin2", "category"]).agg(
        Tenders=("l1_price", "count"),
        Spend_Cr=("l1_price", lambda x: x.sum() / 1e7),
        Med_L1_L=("l1_price", lambda x: x.median() / 1e5),
        Avg_Bidders=("n_bidders", "mean"),
        Tech_Pass=("tech_pass", "mean"),
    ).reset_index()
    rb = rb[rb["Tenders"] >= 3].sort_values(["Tenders", "Spend_Cr"], ascending=[False, False]).head(300)

    if len(rb) > 0:
        top_rb = rb.head(12).copy()
        top_rb["Label"] = top_rb["buyer_org"].str.slice(0, 25) + " · " + top_rb["category"].str.slice(0, 22)
        top_rb = top_rb.sort_values("Tenders")
        fig_rb = px.bar(top_rb, x="Tenders", y="Label", orientation="h", text_auto=True,
                        color="Spend_Cr", color_continuous_scale="Blues",
                        labels={"Tenders": "2026 Tenders Floated", "Spend_Cr": "Spend (₹ Cr)"},
                        title="Top 12 Most Frequent Repeat Buyer–Category Pairs")
        fig_rb.update_layout(height=380, margin=dict(t=45, b=20), yaxis_title="")
        st.plotly_chart(fig_rb, use_container_width=True)

        st.download_button(
            "⬇️ Download Repeat Buyers (CSV)",
            data=rb.to_csv(index=False).encode("utf-8"),
            file_name="gem_2026_repeat_buyers.csv",
            mime="text/csv",
        )
        st.dataframe(rb, use_container_width=True, hide_index=True)
    else:
        st.info("No repeat buyers with ≥3 identical-item tenders in the current filter.")
