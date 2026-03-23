import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
from normalizer import load_all_csvs, load_and_normalize, save_master

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Finance Dashboard",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Theme / CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@300;400;600&display=swap');

html, body, [class*="css"] {
    font-family: 'IBM Plex Sans', sans-serif;
}
h1, h2, h3 { font-family: 'IBM Plex Mono', monospace; }

.metric-card {
    background: #0f0f0f;
    border: 1px solid #2a2a2a;
    border-radius: 8px;
    padding: 20px 24px;
    margin-bottom: 8px;
}
.metric-label {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 11px;
    color: #666;
    text-transform: uppercase;
    letter-spacing: 1.5px;
    margin-bottom: 6px;
}
.metric-value {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 28px;
    font-weight: 600;
    color: #f0f0f0;
}
.metric-value.negative { color: #ff5c5c; }
.metric-value.positive { color: #4ade80; }
.metric-value.neutral  { color: #60a5fa; }
.metric-delta {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 12px;
    color: #888;
    margin-top: 4px;
}

[data-testid="stSidebar"] {
    background: #0a0a0a;
    border-right: 1px solid #1e1e1e;
}
[data-testid="stSidebar"] * { font-family: 'IBM Plex Mono', monospace !important; }

.stDataFrame { font-family: 'IBM Plex Mono', monospace; font-size: 13px; }

section[data-testid="stSidebar"] .stSelectbox label,
section[data-testid="stSidebar"] .stMultiSelect label,
section[data-testid="stSidebar"] .stSlider label {
    font-size: 11px;
    color: #888;
    text-transform: uppercase;
    letter-spacing: 1px;
}
</style>
""", unsafe_allow_html=True)

PLOTLY_THEME = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="IBM Plex Mono", color="#aaa", size=12),
    xaxis=dict(gridcolor="#1e1e1e", linecolor="#333", tickcolor="#555"),
    yaxis=dict(gridcolor="#1e1e1e", linecolor="#333", tickcolor="#555"),
    legend=dict(bgcolor="rgba(0,0,0,0)", bordercolor="#333"),
    colorway=["#60a5fa","#4ade80","#f472b6","#fb923c","#a78bfa","#34d399","#fbbf24","#f87171","#38bdf8","#e879f9"],
)

CATEGORY_COLORS = {
    "Food & Dining":     "#fb923c",
    "Groceries":         "#4ade80",
    "Transport":         "#60a5fa",
    "Rent & Utilities":  "#a78bfa",
    "Entertainment":     "#f472b6",
    "Shopping":          "#fbbf24",
    "Health & Fitness":  "#34d399",
    "Travel":            "#38bdf8",
    "Subscriptions":     "#e879f9",
    "Transfers":         "#94a3b8",
    "Income":            "#22c55e",
    "Other":             "#555",
}

# ── Data loading ──────────────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def load_data(folder: str) -> pd.DataFrame:
    df = load_all_csvs(folder)
    df["month"] = df["date"].dt.to_period("M").astype(str)
    df["month_dt"] = df["date"].dt.to_period("M").dt.to_timestamp()
    return df

@st.cache_data(show_spinner=False)
def load_uploaded(files) -> pd.DataFrame:
    import tempfile, shutil
    tmpdir = tempfile.mkdtemp()
    for f in files:
        path = os.path.join(tmpdir, f.name)
        with open(path, "wb") as out:
            out.write(f.read())
    df = load_all_csvs(tmpdir)
    shutil.rmtree(tmpdir)
    df["month"] = df["date"].dt.to_period("M").astype(str)
    df["month_dt"] = df["date"].dt.to_period("M").dt.to_timestamp()
    return df

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 💳 FINANCE")
    st.markdown("---")

    data_source = st.radio("DATA SOURCE", ["Upload CSVs", "Use Sample Data"], index=1)

    df_raw = None

    if data_source == "Upload CSVs":
        uploaded = st.file_uploader(
            "Drop your bank CSVs here",
            type="csv",
            accept_multiple_files=True,
        )
        if uploaded:
            with st.spinner("Parsing..."):
                try:
                    df_raw = load_uploaded(uploaded)
                    st.success(f"{len(df_raw)} transactions loaded")
                except Exception as e:
                    st.error(str(e))
        else:
            st.info("Upload one or more bank CSVs to begin.")
    else:
        sample_dir = "sample_csvs"
        if os.path.exists(sample_dir):
            with st.spinner("Loading sample data..."):
                df_raw = load_data(sample_dir)
        else:
            st.warning("Run `python generate_samples.py` first to create sample data.")

    if df_raw is not None and len(df_raw) > 0:
        st.markdown("---")

        # Account filter
        all_accounts = sorted(df_raw["account"].unique())
        sel_accounts = st.multiselect("ACCOUNTS", all_accounts, default=all_accounts)

        # Category filter
        all_cats = sorted(df_raw["category"].unique())
        sel_cats = st.multiselect("CATEGORIES", all_cats, default=all_cats)

        # Date range
        min_d = df_raw["date"].min().date()
        max_d = df_raw["date"].max().date()
        date_range = st.date_input("DATE RANGE", value=(min_d, max_d), min_value=min_d, max_value=max_d)

        st.markdown("---")
        if st.button("⬇ Download Master CSV"):
            csv = df_raw.to_csv(index=False)
            st.download_button("Save CSV", csv, "master_transactions.csv", "text/csv")

# ── Main content ──────────────────────────────────────────────────────────────
if df_raw is None or len(df_raw) == 0:
    st.markdown("# 💳 Finance Dashboard")
    st.markdown("Upload your bank CSVs in the sidebar or switch to sample data to get started.")
    st.stop()

# Apply filters
if len(date_range) == 2:
    start_d, end_d = date_range
    df = df_raw[
        (df_raw["account"].isin(sel_accounts)) &
        (df_raw["category"].isin(sel_cats)) &
        (df_raw["date"].dt.date >= start_d) &
        (df_raw["date"].dt.date <= end_d)
    ].copy()
else:
    df = df_raw[
        (df_raw["account"].isin(sel_accounts)) &
        (df_raw["category"].isin(sel_cats))
    ].copy()

expenses = df[df["tx_type"] == "expense"]
income   = df[df["tx_type"] == "income"]

total_income   = income["amount"].sum()
total_expense  = abs(expenses["amount"].sum())
net_cashflow   = total_income - total_expense

# ── KPI row ───────────────────────────────────────────────────────────────────
st.markdown("# 💳 Finance Dashboard")
st.markdown("---")

c1, c2, c3, c4 = st.columns(4)

def metric_card(label, value, cls="neutral"):
    return f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value {cls}">{value}</div>
    </div>"""

with c1:
    st.markdown(metric_card("Total Income", f"${total_income:,.0f}", "positive"), unsafe_allow_html=True)
with c2:
    st.markdown(metric_card("Total Expenses", f"${total_expense:,.0f}", "negative"), unsafe_allow_html=True)
with c3:
    cls = "positive" if net_cashflow >= 0 else "negative"
    st.markdown(metric_card("Net Cashflow", f"${net_cashflow:+,.0f}", cls), unsafe_allow_html=True)
with c4:
    st.markdown(metric_card("Transactions", f"{len(df):,}", "neutral"), unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Row 1: Monthly trend + Category donut ────────────────────────────────────
col_left, col_right = st.columns([3, 2])

with col_left:
    st.markdown("#### Monthly Income vs Expenses")

    monthly = df.groupby(["month_dt", "tx_type"])["amount"].sum().reset_index()
    monthly.loc[monthly["tx_type"] == "expense", "amount"] = monthly.loc[monthly["tx_type"] == "expense", "amount"].abs()
    monthly_pivot = monthly.pivot(index="month_dt", columns="tx_type", values="amount").fillna(0).reset_index()

    fig_trend = go.Figure()
    if "income" in monthly_pivot.columns:
        fig_trend.add_trace(go.Bar(
            x=monthly_pivot["month_dt"], y=monthly_pivot["income"],
            name="Income", marker_color="#4ade80", opacity=0.85
        ))
    if "expense" in monthly_pivot.columns:
        fig_trend.add_trace(go.Bar(
            x=monthly_pivot["month_dt"], y=monthly_pivot["expense"],
            name="Expenses", marker_color="#ff5c5c", opacity=0.85
        ))
    fig_trend.update_layout(
        **PLOTLY_THEME, barmode="group",
        height=300, margin=dict(t=20, b=20, l=0, r=0),
        xaxis_tickformat="%b %Y",
    )
    st.plotly_chart(fig_trend, use_container_width=True)

with col_right:
    st.markdown("#### Spending by Category")

    cat_spend = expenses.groupby("category")["amount"].sum().abs().reset_index()
    cat_spend = cat_spend.sort_values("amount", ascending=False)
    cat_spend["color"] = cat_spend["category"].map(CATEGORY_COLORS).fillna("#555")

    fig_donut = go.Figure(go.Pie(
        labels=cat_spend["category"],
        values=cat_spend["amount"],
        hole=0.55,
        marker=dict(colors=cat_spend["color"].tolist(), line=dict(color="#0a0a0a", width=2)),
        textinfo="percent",
        hovertemplate="<b>%{label}</b><br>$%{value:,.0f}<extra></extra>",
    ))
    fig_donut.update_layout(
        **PLOTLY_THEME,
        height=300, margin=dict(t=20, b=20, l=0, r=20),
        showlegend=True,
    )
    fig_donut.update_layout(legend=dict(font=dict(family="IBM Plex Mono", size=10)))
    st.plotly_chart(fig_donut, use_container_width=True)

# ── Row 2: Spending over time (line) + per-account breakdown ─────────────────
col_l2, col_r2 = st.columns([3, 2])

with col_l2:
    st.markdown("#### Monthly Spending by Category")

    monthly_cat = expenses.groupby(["month_dt", "category"])["amount"].sum().abs().reset_index()

    fig_area = px.bar(
        monthly_cat, x="month_dt", y="amount", color="category",
        color_discrete_map=CATEGORY_COLORS,
        labels={"month_dt": "", "amount": "Amount ($)", "category": "Category"},
    )
    fig_area.update_layout(
        **PLOTLY_THEME, barmode="stack",
        height=300, margin=dict(t=20, b=20, l=0, r=0),
        xaxis_tickformat="%b %Y",
    )
    st.plotly_chart(fig_area, use_container_width=True)

with col_r2:
    st.markdown("#### Spend per Account")

    acct_spend = expenses.groupby("account")["amount"].sum().abs().reset_index().sort_values("amount")

    fig_bar = go.Figure(go.Bar(
        x=acct_spend["amount"], y=acct_spend["account"],
        orientation="h",
        marker=dict(color="#60a5fa", opacity=0.85),
        text=acct_spend["amount"].apply(lambda x: f"${x:,.0f}"),
        textposition="outside",
    ))
    fig_bar.update_layout(
        **PLOTLY_THEME,
        height=300, margin=dict(t=20, b=20, l=0, r=60),
    )
    st.plotly_chart(fig_bar, use_container_width=True)

# ── Row 3: Top merchants + Transaction table ──────────────────────────────────
col_l3, col_r3 = st.columns([2, 3])

with col_l3:
    st.markdown("#### Top 10 Merchants")

    top_merchants = (
        expenses.groupby("description")["amount"].sum().abs()
        .reset_index().sort_values("amount", ascending=False).head(10)
    )
    fig_merch = go.Figure(go.Bar(
        x=top_merchants["amount"][::-1],
        y=top_merchants["description"][::-1],
        orientation="h",
        marker=dict(
            color=top_merchants["amount"][::-1],
            colorscale=[[0, "#1e3a5f"], [1, "#60a5fa"]],
            showscale=False,
        ),
        text=top_merchants["amount"][::-1].apply(lambda x: f"${x:,.0f}"),
        textposition="outside",
    ))
    fig_merch.update_layout(
        **PLOTLY_THEME,
        height=360, margin=dict(t=20, b=20, l=0, r=60),
    )
    st.plotly_chart(fig_merch, use_container_width=True)

with col_r3:
    st.markdown("#### Transaction Log")

    search = st.text_input("🔍 Search description", "", placeholder="e.g. Uber, Amazon...")
    display_df = df.copy()
    if search:
        display_df = display_df[display_df["description"].str.contains(search, case=False, na=False)]

    display_df["amount_fmt"] = display_df["amount"].apply(
        lambda x: f"+${x:,.2f}" if x > 0 else f"-${abs(x):,.2f}"
    )

    table = display_df[["date", "description", "amount_fmt", "category", "account"]].rename(columns={
        "date": "Date", "description": "Merchant",
        "amount_fmt": "Amount", "category": "Category", "account": "Account",
    })
    table["Date"] = table["Date"].dt.strftime("%b %d, %Y")

    st.dataframe(table.reset_index(drop=True), use_container_width=True, height=320)

st.markdown("---")
st.markdown(
    "<p style='font-family:IBM Plex Mono;font-size:11px;color:#444;text-align:center;'>"
    "100% local · no data leaves your machine</p>",
    unsafe_allow_html=True,
)
