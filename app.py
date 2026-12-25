import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

st.set_page_config(page_title="GeM 2026 Market Explorer", page_icon="📊", layout="wide")

@st.cache_data
def load_data():
    t = pd.read_parquet("data/explorer_tenders.parquet")
    s = pd.read_parquet("data/explorer_sellers.parquet")
    return t, s

tenders, sellers = load_data()

# --- SIDEBAR FILTERS ---
st.sidebar.title("🔍 GeM 2026 Filters")

region_mode = st.sidebar.radio(
    "Geography",
    ["All India", "Telangana & AP (PIN 50–53)", "Custom PIN Prefix"],
    index=0
)
if region_mode == "Telangana & AP (PIN 50–53)":
    sel_pins = ["50", "51", "52", "53"]
elif region_mode == "Custom PIN Prefix":
    all_pins = sorted([p for p in tenders["pin2"].dropna().unique() if p != "Unknown"])
    sel_pins = st.sidebar.multiselect("Select 2-Digit PIN Prefixes", all_pins, default=["50", "53"])
else:
    sel_pins = []

kw = st.sidebar.text_input("Product / Keyword Search", placeholder="e.g. battery, solar, cable, chair")
zero_fee = st.sidebar.checkbox("Zero-Fee Bracket Only (≤ ₹10 Lakhs)", value=False)

max_cap = 10.0 if zero_fee else 500.0
ticket_range = st.sidebar.slider("Winning L1 Ticket Size (₹ Lakhs)", 0.25, max_cap, (0.25, max_cap), step=0.25)
ra_filter = st.sidebar.selectbox("Tender Mode", ["All", "Standard Sealed Bid Only", "Reverse Auction Only"])

# Apply filters
df = tenders.copy()
if sel_pins:
    df = df[df["pin2"].isin(sel_pins)]
if kw.strip():
    df = df[df["category"].str.contains(kw.strip(), case=False, na=False)]
df = df[df["l1_price"].between(ticket_range[0] * 1e5, ticket_range[1] * 1e5)]
if ra_filter == "Standard Sealed Bid Only":
    df = df[df["has_ra"] == 0]
elif ra_filter == "Reverse Auction Only":
    df = df[df["has_ra"] == 1]

# --- HEADER & KPIs ---
st.title("📊 GeM 2026 Market Intelligence & Opportunity Explorer")
st.caption("Interactive screening across 155k+ clean 2026 competitive tenders (lottery ties & placeholders removed).")

if len(df) == 0:
    st.warning("No tenders match the current filter combination. Try widening the ticket range or keyword.")
    st.stop()

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Clean Tenders", f"{len(df):,}")
c2.metric("Total L1 Spend", f"₹{df['l1_price'].sum()/1e7:,.1f} Cr")
c3.metric("Median Ticket", f"₹{df['l1_price'].median()/1e5:,.2f} L")
c4.metric("Avg Bidders", f"{df['n_bidders'].mean():.2f}")
c5.metric("Median L2–L1 Spread", f"{df['spread'].median()*100:.1f}%")

# --- BUILD DYNAMIC CATEGORY SUMMARY ---
min_t = 3 if (sel_pins or kw.strip()) else 15
cat = df.groupby("category").agg(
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

# Top-5 vendor share per category
cs = df.groupby(["category", "winner"])["l1_price"].sum().reset_index()
top5 = cs.sort_values(["category", "l1_price"], ascending=[True, False]).groupby("category").head(5).groupby("category")["l1_price"].sum()
tot  = cs.groupby("category")["l1_price"].sum()
conc = (top5 / tot).clip(0, 1).rename("Top5_Share").reset_index()

cat = cat.merge(conc, on="category", how="left")
cat = cat[cat["Tenders"] >= min_t].copy()

if len(cat) > 0:
    comp_s = 1.0 - ((cat["Avg_Bidders"].clip(1, 15) - 3.5).abs() / 11.5)
    spr_s  = cat["Med_Spread"].fillna(0.05).clip(0, 0.40) / 0.40
    cat["Entry_Ease"] = (25*cat["Low_Turnover"] + 25*cat["Tech_Pass"] + 20*(1-cat["Top5_Share"]) + 15*comp_s + 15*spr_s).round(1)

tab1, tab2, tab3, tab4 = st.tabs([
    "🎯 Opportunity Scanner",
    "🏢 Company X-Ray",
    "🏛️ Repeat Buyers & Seasonality",
    "📈 Rising & MSE Wedge"
])

# --- TAB 1: OPPORTUNITY SCANNER ---
with tab1:
    st.subheader("Easy-Entry & Margin Headroom Niches")
    if len(cat) == 0:
        st.info("Too few tenders per category for aggregation. Try broadening filters.")
    else:
        col_a, col_b = st.columns([2, 1])
        with col_a:
            plot_df = cat.sort_values("Spend_Cr", ascending=False).head(80).copy()
            plot_df["Spread_%"] = (plot_df["Med_Spread"] * 100).round(1)
            fig = px.scatter(
                plot_df, x="Entry_Ease", y="Spread_%", size="Spend_Cr", color="Top5_Share",
                hover_name="category",
                hover_data={"Med_L1_L": ":.2f", "Avg_Bidders": ":.1f", "Tenders": True, "Top5_Share": ":.0%"},
                color_continuous_scale="Tealrose",
                labels={"Entry_Ease": "Entry Ease Score (0–100)", "Spread_%": "Median L2–L1 Spread (%)", "Top5_Share": "Top-5 Share"},
                title="Top 80 Categories: Top-Right = Easier Entry + Wider Margin Spread"
            )
            fig.update_layout(height=420, margin=dict(t=40, b=20))
            st.plotly_chart(fig, use_container_width=True)
        with col_b:
            st.markdown("""
            **How to read this chart:**
            - **Right side:** Lower turnover barriers, higher tech pass rates, fragmented vendors.
            - **Upper half:** Wider L2–L1 spread = more pricing headroom.
            - **Bubble size:** Total 2026 ₹ Cr spend.
            - **Teal bubbles:** Fragmented (low Top-5 oligopoly).
            """)

        disp = cat.sort_values(["Entry_Ease", "Spend_Cr"], ascending=[False, False]).head(200)
        st.dataframe(
            disp[["category", "Entry_Ease", "Tenders", "Spend_Cr", "Med_L1_L", "Avg_Bidders", "Tech_Pass", "Med_Spread", "Top5_Share", "Pct_RA"]],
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

# --- TAB 2: COMPANY X-RAY ---
with tab2:
    st.subheader("Competitor Profile & Winning Playbook")
    # Limit dropdown to top winners in current filtered slice
    local_winners = df.groupby("winner")["l1_price"].sum().sort_values(ascending=False).head(500).index.tolist()
    chosen = st.selectbox("Select a Winning Company (sorted by ₹ won in current filter)", local_winners)

    if chosen:
        s_row = sellers[sellers["seller"] == chosen]
        w_df  = df[df["winner"] == chosen]

        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric("Won (Current Filter)", f"₹{w_df['l1_price'].sum()/1e7:,.2f} Cr")
        k2.metric("Wins (Current Filter)", f"{len(w_df):,}")
        if len(s_row) > 0:
            r = s_row.iloc[0]
            k3.metric("2026 Fin. Win Rate", f"{r['fin_win_rate']*100:.1f}%")
            k4.metric("2026 Tech Pass Rate", f"{r['tech_pass']*100:.1f}%" if pd.notna(r['tech_pass']) else "N/A")
            k5.metric("MSE/MII Tagged", "Yes" if r["mse_mii"] == 1 else "No")

        col1, col2 = st.columns(2)
        with col1:
            top_c = w_df.groupby("category").agg(Wins=("l1_price", "count"), Spend_L=("l1_price", lambda x: x.sum()/1e5)).sort_values("Spend_L", ascending=False).head(10).reset_index()
            st.markdown("**Top Categories Won**")
            st.dataframe(top_c, use_container_width=True, hide_index=True)
        with col2:
            top_b = w_df.groupby(["buyer_org", "pin2"]).agg(Wins=("l1_price", "count"), Spend_L=("l1_price", lambda x: x.sum()/1e5)).sort_values("Spend_L", ascending=False).head(10).reset_index()
            st.markdown("**Top Buyer Organizations**")
            st.dataframe(top_b, use_container_width=True, hide_index=True)

# --- TAB 3: REPEAT BUYERS & SEASONALITY ---
with tab3:
    st.subheader("Monthly Procurement Seasonality (2026)")
    m_df = df[df["month"].between(1, 12)].groupby("month").agg(
        Tenders=("l1_price", "count"),
        Spend_Cr=("l1_price", lambda x: x.sum() / 1e7)
    ).reset_index()
    fig_m = px.bar(m_df, x="month", y="Spend_Cr", text_auto=".1f",
                   labels={"month": "Month (2026)", "Spend_Cr": "Winning Spend (₹ Cr)"},
                   title="Total L1 Spend by Month")
    fig_m.update_xaxes(dtick=1)
    fig_m.update_layout(height=320, margin=dict(t=40, b=20))
    st.plotly_chart(fig_m, use_container_width=True)

    st.subheader("Repeat Buyers Radar (Recurring Same-Item Demand)")
    rb = df.groupby(["buyer_org", "ministry", "pin2", "category"]).agg(
        Tenders=("l1_price", "count"),
        Spend_Cr=("l1_price", lambda x: x.sum() / 1e7),
        Med_L1_L=("l1_price", lambda x: x.median() / 1e5),
        Avg_Bidders=("n_bidders", "mean"),
        Tech_Pass=("tech_pass", "mean"),
    ).reset_index()
    rb = rb[rb["Tenders"] >= 3].sort_values(["Tenders", "Spend_Cr"], ascending=[False, False]).head(300)
    st.dataframe(rb, use_container_width=True, hide_index=True)

# --- TAB 4: RISING & MSE WEDGE ---
with tab4:
    st.subheader("Fastest-Rising Categories (H2 vs. H1 2026)")
    df_h = df[df["month"].between(1, 12)].copy()
    df_h["half"] = np.where(df_h["month"] <= 6, "H1", "H2")
    piv = df_h.pivot_table(index="category", columns="half", values="l1_price", aggfunc=["count", "sum"], fill_value=0)
    piv.columns = [f"{a}_{b}" for a, b in piv.columns]
    for c in ["count_H1", "count_H2", "sum_H1", "sum_H2"]:
        if c not in piv.columns: piv[c] = 0
    min_h = 3 if (sel_pins or kw.strip()) else 10
    ris = piv[(piv["count_H1"] >= min_h) & (piv["count_H2"] >= min_h)].copy()
    ris["Tender_Growth_%"] = ((ris["count_H2"] - ris["count_H1"]) / ris["count_H1"] * 100).round(1)
    ris["H2_Spend_Cr"] = (ris["sum_H2"] / 1e7).round(2)
    ris = ris.reset_index().sort_values("Tender_Growth_%", ascending=False).head(100)
    st.dataframe(ris[["category", "count_H1", "count_H2", "Tender_Growth_%", "H2_Spend_Cr"]], use_container_width=True, hide_index=True)

    st.subheader("MSE Purchase-Preference Wedge (Categories Often Won by Non-MSEs)")
    if len(cat) > 0:
        mse_w = cat[cat["Non_MSE_Win"] >= 0.40].sort_values(["Spend_Cr", "Med_Spread"], ascending=[False, False]).head(100)
        st.dataframe(
            mse_w[["category", "Tenders", "Spend_Cr", "Med_L1_L", "Non_MSE_Win", "Med_Spread", "Entry_Ease"]],
            use_container_width=True, hide_index=True,
            column_config={"Non_MSE_Win": st.column_config.NumberColumn("% Won by Non-MSE", format="%.0%%")}
        )
