# =============================================================
# FILE  : app/dashboard.py
# PURPOSE: Full e-commerce analytics Streamlit dashboard
# RUN   : streamlit run app/dashboard.py
#
# PAGES:
#   1. Executive Summary  - top KPIs at a glance
#   2. Revenue Analysis   - GMV trends, AOV, growth
#   3. Customer Insights  - new vs repeat, retention, LTV
#   4. Product Analysis   - top categories, ratings
#   5. Delivery & Ops     - fulfilment speed, on-time rate
#   6. Cohort Retention   - retention heatmap by cohort
#   7. Geography          - revenue map by state
# =============================================================

import os
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ── App config ────────────────────────────────────────────────
st.set_page_config(
    page_title = "E-Commerce Analytics",
    page_icon  = "📦",
    layout     = "wide",
    initial_sidebar_state = "expanded"
)

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'ecommerce.db')

# ── Color palette ─────────────────────────────────────────────
BLUE   = "#3B8BD4"
GREEN  = "#1D9E75"
ORANGE = "#EF9F27"
RED    = "#E24B4A"
PURPLE = "#7F77DD"
GRAY   = "#888780"
COLORS = [BLUE, GREEN, ORANGE, RED, PURPLE, GRAY]


# ── Database helper ───────────────────────────────────────────
@st.cache_data(ttl=300)   # cache for 5 minutes
def query(sql: str) -> pd.DataFrame:
    """Run a SQL query and return a DataFrame."""
    if not os.path.exists(DB_PATH):
        st.error(
            "Database not found! Run these commands first:\n"
            "1. python setup/step2_load_database.py\n"
            "2. python setup/step3_build_models.py"
        )
        st.stop()
    conn = sqlite3.connect(DB_PATH)
    df   = pd.read_sql(sql, conn)
    conn.close()
    return df


def fmt_currency(value) -> str:
    """Format a number as $1,234,567."""
    if pd.isna(value):
        return "N/A"
    return f"${value:,.0f}"


def fmt_pct(value) -> str:
    """Format a number as 12.3%."""
    if pd.isna(value):
        return "N/A"
    return f"{value:.1f}%"


# ── Sidebar navigation ────────────────────────────────────────
with st.sidebar:
    st.title("📦 E-Commerce Analytics")
    st.caption("Olist Brazilian E-Commerce · 2016–2018")
    st.divider()

    page = st.radio(
        "Navigate to",
        [
            "📊 Executive Summary",
            "💰 Revenue Analysis",
            "👥 Customer Insights",
            "🛍️ Product Analysis",
            "🚚 Delivery & Ops",
            "🔄 Cohort Retention",
            "🗺️ Geography",
        ],
        label_visibility="collapsed"
    )

    st.divider()

    # Year filter (applies across all pages)
    years_df = query("SELECT DISTINCT order_year FROM fact_orders WHERE order_year IS NOT NULL ORDER BY order_year")
    available_years = years_df['order_year'].tolist()

    selected_years = st.multiselect(
        "Filter by year",
        options  = available_years,
        default  = available_years,
        help     = "Select one or more years to filter the dashboard"
    )

    if not selected_years:
        selected_years = available_years
        st.warning("No year selected — showing all years")

    year_filter = f"({','.join(str(y) for y in selected_years)})"

    st.divider()
    st.caption("Built with Streamlit + SQLite + Plotly")


# =============================================================
# PAGE 1: Executive Summary
# =============================================================
if page == "📊 Executive Summary":
    st.title("Executive Summary")
    st.caption("High-level KPIs across the entire business")

    # Top-line numbers
    summary = query(f"""
        SELECT
            ROUND(SUM(payment_value), 0)            AS gmv,
            COUNT(DISTINCT order_id)                AS total_orders,
            COUNT(DISTINCT customer_id)             AS total_customers,
            ROUND(AVG(payment_value), 2)            AS aov,
            ROUND(AVG(review_score), 2)             AS avg_rating,
            ROUND(AVG(days_to_deliver), 1)          AS avg_delivery_days,
            ROUND(
                SUM(delivered_on_time) * 100.0
                / NULLIF(COUNT(delivered_on_time), 0)
            , 1)                                    AS on_time_pct
        FROM fact_orders
        WHERE order_year IN {year_filter}
    """)

    r = summary.iloc[0]

    # KPI metric cards — row 1
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total GMV",        fmt_currency(r['gmv']))
    c2.metric("Total Orders",     f"{int(r['total_orders']):,}")
    c3.metric("Unique Customers", f"{int(r['total_customers']):,}")
    c4.metric("Avg Order Value",  fmt_currency(r['aov']))

    # KPI metric cards — row 2
    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Avg Review Score",   f"{r['avg_rating']:.2f} / 5.0")
    c6.metric("Avg Delivery Days",  f"{r['avg_delivery_days']} days")
    c7.metric("On-time Delivery",   fmt_pct(r['on_time_pct']))
    c8.metric("Orders per Customer",
              f"{int(r['total_orders']) / max(int(r['total_customers']), 1):.2f}")

    st.divider()

    # Revenue trend and top categories side by side
    col_left, col_right = st.columns([3, 2])

    with col_left:
        st.subheader("Monthly revenue trend")
        rev = query(f"""
            SELECT year_month, gmv, total_orders
            FROM kpi_revenue
            WHERE SUBSTR(year_month, 1, 4) IN ({','.join(f"'{y}'" for y in selected_years)})
            ORDER BY year_month
        """)
        if not rev.empty:
            fig = px.area(rev, x='year_month', y='gmv',
                         labels={'year_month': '', 'gmv': 'Revenue ($)'},
                         color_discrete_sequence=[BLUE])
            fig.update_layout(height=280, margin=dict(t=10, b=0))
            st.plotly_chart(fig, use_container_width=True)

    with col_right:
        st.subheader("Top 5 categories")
        top_cats = query(f"""
            SELECT product_category, total_revenue
            FROM kpi_products
            LIMIT 5
        """)
        if not top_cats.empty:
            fig2 = px.bar(top_cats.sort_values('total_revenue'),
                          x='total_revenue', y='product_category',
                          orientation='h',
                          labels={'total_revenue': 'Revenue ($)', 'product_category': ''},
                          color_discrete_sequence=[GREEN])
            fig2.update_layout(height=280, margin=dict(t=10, b=0))
            st.plotly_chart(fig2, use_container_width=True)

    # Customer and review split
    col_a, col_b = st.columns(2)

    with col_a:
        st.subheader("Payment methods")
        payments = query("SELECT payment_type, total_orders, revenue_share_pct FROM kpi_payment")
        if not payments.empty:
            fig3 = px.pie(payments,
                          values='total_orders', names='payment_type',
                          color_discrete_sequence=COLORS,
                          hole=0.4)
            fig3.update_layout(height=280, margin=dict(t=10, b=0))
            st.plotly_chart(fig3, use_container_width=True)

    with col_b:
        st.subheader("Review score distribution")
        reviews = query(f"""
            SELECT review_score, COUNT(*) AS count
            FROM fact_orders
            WHERE review_score IS NOT NULL
              AND order_year IN {year_filter}
            GROUP BY review_score
            ORDER BY review_score
        """)
        if not reviews.empty:
            colors_review = [RED, ORANGE, ORANGE, GREEN, GREEN]
            fig4 = px.bar(reviews, x='review_score', y='count',
                          labels={'review_score': 'Stars', 'count': 'Orders'},
                          color='review_score',
                          color_discrete_sequence=colors_review)
            fig4.update_layout(height=280, margin=dict(t=10, b=0),
                               showlegend=False)
            st.plotly_chart(fig4, use_container_width=True)


# =============================================================
# PAGE 2: Revenue Analysis
# =============================================================
elif page == "💰 Revenue Analysis":
    st.title("Revenue Analysis")
    st.caption("GMV trends, growth rates, AOV, and revenue composition")

    rev = query(f"""
        SELECT *
        FROM kpi_revenue
        WHERE SUBSTR(year_month, 1, 4) IN ({','.join(f"'{y}'" for y in selected_years)})
        ORDER BY year_month
    """)

    if rev.empty:
        st.warning("No revenue data for selected years.")
        st.stop()

    # Summary row
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total GMV",      fmt_currency(rev['gmv'].sum()))
    c2.metric("Total Orders",   f"{rev['total_orders'].sum():,}")
    c3.metric("Avg AOV",        fmt_currency(rev['aov'].mean()))
    avg_growth = rev['revenue_growth_pct'].dropna().mean()
    c4.metric("Avg Monthly Growth", fmt_pct(avg_growth))

    st.divider()

    # GMV bar chart with growth overlay
    st.subheader("Monthly GMV and growth rate")
    fig = go.Figure()
    fig.add_bar(x=rev['year_month'], y=rev['gmv'],
                name='GMV', marker_color=BLUE)
    fig.add_scatter(x=rev['year_month'], y=rev['gmv_3mo_avg'],
                    name='3-month avg', line=dict(color=ORANGE, width=2),
                    mode='lines')
    fig.update_layout(height=340, hovermode='x unified',
                      legend=dict(orientation='h', yanchor='bottom', y=1))
    st.plotly_chart(fig, use_container_width=True)

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Month-over-month growth (%)")
        fig2 = px.bar(rev.dropna(subset=['revenue_growth_pct']),
                      x='year_month', y='revenue_growth_pct',
                      color='revenue_growth_pct',
                      color_continuous_scale='RdYlGn',
                      color_continuous_midpoint=0,
                      labels={'revenue_growth_pct': 'Growth (%)',
                              'year_month': 'Month'})
        fig2.add_hline(y=0, line_dash='dash', line_color=GRAY)
        fig2.update_layout(height=280, showlegend=False)
        st.plotly_chart(fig2, use_container_width=True)

    with col2:
        st.subheader("Average order value trend")
        fig3 = px.line(rev, x='year_month', y='aov',
                       markers=True,
                       labels={'aov': 'AOV ($)', 'year_month': 'Month'},
                       color_discrete_sequence=[GREEN])
        fig3.update_layout(height=280)
        st.plotly_chart(fig3, use_container_width=True)

    st.subheader("Freight as % of revenue")
    fig4 = px.area(rev, x='year_month', y='freight_pct_of_revenue',
                   labels={'freight_pct_of_revenue': 'Freight (%)',
                           'year_month': 'Month'},
                   color_discrete_sequence=[ORANGE])
    fig4.update_layout(height=240)
    st.plotly_chart(fig4, use_container_width=True)

    with st.expander("View raw revenue data"):
        st.dataframe(
            rev.rename(columns={
                'year_month':           'Month',
                'gmv':                  'GMV ($)',
                'total_orders':         'Orders',
                'aov':                  'AOV ($)',
                'revenue_growth_pct':   'Growth (%)',
                'order_growth_pct':     'Order Growth (%)',
            }),
            use_container_width=True
        )


# =============================================================
# PAGE 3: Customer Insights
# =============================================================
elif page == "👥 Customer Insights":
    st.title("Customer Insights")
    st.caption("New vs returning customers, retention, and lifetime value")

    cust = query(f"""
        SELECT *
        FROM kpi_customers
        WHERE SUBSTR(year_month, 1, 4) IN ({','.join(f"'{y}'" for y in selected_years)})
        ORDER BY year_month
    """)

    if cust.empty:
        st.warning("No customer data for selected years.")
        st.stop()

    # Summary
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total New Customers",   f"{cust['new_customers'].sum():,}")
    c2.metric("Total Active Customers",f"{cust['active_customers'].sum():,}")
    c3.metric("Avg Repeat Rate",       fmt_pct(cust['repeat_rate_pct'].mean()))
    c4.metric("Avg New Customer LTV",  fmt_currency(cust['avg_new_ltv'].mean()))

    st.divider()

    # Stacked bar: new vs repeat
    st.subheader("Customer acquisition by month")
    fig = px.bar(cust, x='year_month',
                 y=['new_customers', 'repeat_customers'],
                 barmode='stack',
                 labels={'year_month': 'Month', 'value': 'Customers',
                         'variable': 'Type'},
                 color_discrete_map={
                     'new_customers':    BLUE,
                     'repeat_customers': GREEN
                 })
    fig.update_layout(height=300, hovermode='x unified',
                      legend=dict(orientation='h', yanchor='bottom', y=1))
    st.plotly_chart(fig, use_container_width=True)

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Repeat purchase rate (%)")
        fig2 = px.line(cust, x='year_month', y='repeat_rate_pct',
                       markers=True,
                       labels={'repeat_rate_pct': 'Repeat Rate (%)',
                               'year_month': 'Month'},
                       color_discrete_sequence=[GREEN])
        fig2.update_layout(height=280)
        st.plotly_chart(fig2, use_container_width=True)

    with col2:
        st.subheader("Avg LTV of new customers ($)")
        fig3 = px.bar(cust, x='year_month', y='avg_new_ltv',
                      labels={'avg_new_ltv': 'LTV ($)',
                              'year_month': 'Month'},
                      color_discrete_sequence=[PURPLE])
        fig3.update_layout(height=280)
        st.plotly_chart(fig3, use_container_width=True)

    # Customer segments pie
    st.subheader("Customer segments")
    segments = query("""
        SELECT customer_segment, COUNT(*) AS count
        FROM dim_customers
        GROUP BY customer_segment
        ORDER BY count DESC
    """)
    if not segments.empty:
        col_a, col_b = st.columns([1, 2])
        with col_a:
            fig4 = px.pie(segments, values='count', names='customer_segment',
                          color_discrete_sequence=[BLUE, GREEN, ORANGE],
                          hole=0.45)
            fig4.update_layout(height=280, margin=dict(t=10))
            st.plotly_chart(fig4, use_container_width=True)
        with col_b:
            st.dataframe(
                segments.rename(columns={
                    'customer_segment': 'Segment',
                    'count':            'Customers'
                }),
                use_container_width=True,
                hide_index=True
            )


# =============================================================
# PAGE 4: Product Analysis
# =============================================================
elif page == "🛍️ Product Analysis":
    st.title("Product Analysis")
    st.caption("Revenue, ratings, and performance by category")

    prod = query("""
        SELECT * FROM kpi_products ORDER BY total_revenue DESC
    """)

    if prod.empty:
        st.warning("No product data available.")
        st.stop()

    top_n = st.slider("Show top N categories", 5, 30, 15)
    prod_top = prod.head(top_n)

    # Summary
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Categories",   f"{len(prod):,}")
    c2.metric("Best Revenue Cat.",  prod.iloc[0]['product_category'])
    c3.metric("Highest Rated Cat.",
              prod.loc[prod['avg_review_score'].idxmax(), 'product_category'])
    c4.metric("Fastest Delivery",
              prod.loc[prod['avg_delivery_days'].idxmin(), 'product_category'])

    st.divider()

    # Horizontal bar: revenue by category
    st.subheader(f"Revenue by category (top {top_n})")
    fig = px.bar(prod_top.sort_values('total_revenue'),
                 x='total_revenue', y='product_category',
                 orientation='h',
                 color='avg_review_score',
                 color_continuous_scale='RdYlGn',
                 color_continuous_midpoint=3.5,
                 labels={'total_revenue':    'Revenue ($)',
                         'product_category': 'Category',
                         'avg_review_score': 'Avg Rating'})
    fig.update_layout(height=max(300, top_n * 22))
    st.plotly_chart(fig, use_container_width=True)

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Revenue vs rating (bubble = order count)")
        fig2 = px.scatter(prod_top,
                          x='avg_review_score',
                          y='total_revenue',
                          size='total_orders',
                          color='product_category',
                          hover_name='product_category',
                          labels={
                              'avg_review_score': 'Avg Review Score',
                              'total_revenue':    'Revenue ($)',
                              'total_orders':     'Orders'
                          })
        fig2.update_layout(height=360, showlegend=False)
        st.plotly_chart(fig2, use_container_width=True)

    with col2:
        st.subheader("On-time delivery % by category")
        fig3 = px.bar(
            prod_top.sort_values('on_time_pct'),
            x='on_time_pct', y='product_category',
            orientation='h',
            color='on_time_pct',
            color_continuous_scale='RdYlGn',
            labels={'on_time_pct': 'On-time (%)',
                    'product_category': ''}
        )
        fig3.update_layout(height=360)
        st.plotly_chart(fig3, use_container_width=True)

    st.subheader("Full product category table")
    st.dataframe(
        prod.rename(columns={
            'product_category':  'Category',
            'total_orders':      'Orders',
            'unique_buyers':     'Buyers',
            'total_revenue':     'Revenue ($)',
            'avg_order_value':   'AOV ($)',
            'avg_review_score':  'Rating',
            'avg_delivery_days': 'Avg Days',
            'on_time_pct':       'On-time %',
            'revenue_share_pct': 'Rev Share %',
        }).style.format({
            'Revenue ($)':  '{:,.0f}',
            'AOV ($)':      '{:,.2f}',
            'Rating':       '{:.2f}',
            'Avg Days':     '{:.1f}',
            'On-time %':    '{:.1f}',
            'Rev Share %':  '{:.2f}',
        }),
        use_container_width=True,
        height=400
    )


# =============================================================
# PAGE 5: Delivery & Operations
# =============================================================
elif page == "🚚 Delivery & Ops":
    st.title("Delivery & Operations")
    st.caption("Fulfilment speed, on-time rate, and late order analysis")

    deliv = query(f"""
        SELECT *
        FROM kpi_delivery
        WHERE SUBSTR(year_month, 1, 4) IN ({','.join(f"'{y}'" for y in selected_years)})
        ORDER BY year_month
    """)

    if deliv.empty:
        st.warning("No delivery data for selected years.")
        st.stop()

    # Summary
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Avg Delivery Days",
              f"{deliv['avg_days_to_deliver'].mean():.1f} days")
    c2.metric("Best Month",
              deliv.loc[deliv['avg_days_to_deliver'].idxmin(), 'year_month'])
    c3.metric("Avg On-time Rate",
              fmt_pct(deliv['on_time_pct'].mean()))
    c4.metric("Total Late Orders",
              f"{deliv['late_orders'].sum():,}")

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Average delivery days by month")
        fig = px.line(deliv, x='year_month', y='avg_days_to_deliver',
                      markers=True,
                      labels={'avg_days_to_deliver': 'Days',
                              'year_month': 'Month'},
                      color_discrete_sequence=[ORANGE])
        fig.update_layout(height=280)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("On-time delivery rate (%)")
        fig2 = px.bar(deliv, x='year_month', y='on_time_pct',
                      color='on_time_pct',
                      color_continuous_scale='RdYlGn',
                      color_continuous_midpoint=80,
                      labels={'on_time_pct': 'On-time (%)',
                              'year_month': 'Month'})
        fig2.add_hline(y=80, line_dash='dash', line_color=GRAY,
                       annotation_text="80% target")
        fig2.update_layout(height=280, showlegend=False)
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Early vs late deliveries (avg days)")
    fig3 = px.bar(deliv, x='year_month', y='avg_days_early_late',
                  color='avg_days_early_late',
                  color_continuous_scale='RdYlGn',
                  color_continuous_midpoint=0,
                  labels={'avg_days_early_late': 'Days early (+) / late (-)',
                          'year_month': 'Month'})
    fig3.add_hline(y=0, line_dash='dash', line_color=GRAY)
    fig3.update_layout(height=280, showlegend=False)
    st.plotly_chart(fig3, use_container_width=True)


# =============================================================
# PAGE 6: Cohort Retention
# =============================================================
elif page == "🔄 Cohort Retention":
    st.title("Cohort Retention Analysis")
    st.caption("What % of customers from each cohort return in subsequent months?")

    st.info(
        "Each row = customers who first purchased in that month. "
        "Each column = months after their first purchase. "
        "Values show what % are still buying."
    )

    max_period = st.slider("Max periods to show", 2, 12, 6)

    cohort = query(f"""
        SELECT cohort_month, period_number, retention_rate_pct
        FROM kpi_cohort
        WHERE period_number <= {max_period}
          AND SUBSTR(cohort_month, 1, 4) IN ({','.join(f"'{y}'" for y in selected_years)})
        ORDER BY cohort_month, period_number
    """)

    if cohort.empty:
        st.warning("No cohort data available.")
        st.stop()

    # Pivot to matrix form
    pivot = cohort.pivot(
        index='cohort_month',
        columns='period_number',
        values='retention_rate_pct'
    )

    # Heatmap
    fig = px.imshow(
        pivot,
        color_continuous_scale='YlGn',
        labels=dict(x='Month after acquisition', y='Cohort', color='Retention %'),
        text_auto='.1f',
        aspect='auto'
    )
    fig.update_layout(height=max(400, len(pivot) * 28))
    st.plotly_chart(fig, use_container_width=True)

    # Key insight: average retention by period
    avg_retention = cohort.groupby('period_number')['retention_rate_pct'].mean().reset_index()
    avg_retention.columns = ['Period', 'Avg Retention (%)']

    st.subheader("Average retention rate by period (all cohorts)")
    fig2 = px.line(avg_retention, x='Period', y='Avg Retention (%)',
                   markers=True, color_discrete_sequence=[GREEN])
    fig2.update_layout(height=260)
    st.plotly_chart(fig2, use_container_width=True)

    with st.expander("View raw cohort table"):
        st.dataframe(pivot.style.format("{:.1f}%", na_rep="-"),
                     use_container_width=True)


# =============================================================
# PAGE 7: Geography
# =============================================================
elif page == "🗺️ Geography":
    st.title("Geographic Analysis")
    st.caption("Revenue and orders by Brazilian state")

    geo = query("SELECT * FROM kpi_geo ORDER BY total_revenue DESC")

    if geo.empty:
        st.warning("No geographic data available.")
        st.stop()

    # Summary
    c1, c2, c3 = st.columns(3)
    c1.metric("Top State",      geo.iloc[0]['state'])
    c2.metric("States covered", f"{len(geo)}")
    top_rev_share = geo.iloc[0]['total_revenue'] / geo['total_revenue'].sum() * 100
    c3.metric("Top state rev share", fmt_pct(top_rev_share))

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Revenue by state")
        fig = px.bar(geo.head(15).sort_values('total_revenue'),
                     x='total_revenue', y='state',
                     orientation='h',
                     color='avg_review_score',
                     color_continuous_scale='RdYlGn',
                     color_continuous_midpoint=3.5,
                     labels={'total_revenue': 'Revenue ($)',
                             'state': 'State',
                             'avg_review_score': 'Rating'})
        fig.update_layout(height=420)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Orders vs avg delivery days")
        fig2 = px.scatter(geo,
                          x='avg_delivery_days',
                          y='total_orders',
                          size='total_revenue',
                          text='state',
                          color='avg_review_score',
                          color_continuous_scale='RdYlGn',
                          color_continuous_midpoint=3.5,
                          labels={
                              'avg_delivery_days': 'Avg Delivery Days',
                              'total_orders':      'Total Orders',
                              'avg_review_score':  'Rating'
                          })
        fig2.update_traces(textposition='top center')
        fig2.update_layout(height=420)
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Full state breakdown")
    st.dataframe(
        geo.rename(columns={
            'state':            'State',
            'total_orders':     'Orders',
            'total_customers':  'Customers',
            'total_revenue':    'Revenue ($)',
            'avg_order_value':  'AOV ($)',
            'avg_review_score': 'Rating',
            'avg_delivery_days':'Avg Days',
        }).style.format({
            'Revenue ($)': '{:,.0f}',
            'AOV ($)':     '{:,.2f}',
            'Rating':      '{:.2f}',
            'Avg Days':    '{:.1f}',
        }),
        use_container_width=True,
        height=400
    )
