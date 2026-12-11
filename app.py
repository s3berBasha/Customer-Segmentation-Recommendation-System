
import streamlit as st
import pandas as pd
import plotly.express as px

# -------------------- Page configuration --------------------
st.set_page_config(
    page_title="Retail BI Dashboard",
    page_icon="🛍️",
    layout="wide"
)

# -------------------- Dark dashboard styling --------------------
st.markdown("""
<style>
.stApp { background-color: #0e1117; color: #f5f7fa; }
[data-testid="stSidebar"] { background-color: #20232f; }
[data-testid="stMetric"] {
    background-color: #1b2230;
    border: 1px solid #30394a;
    padding: 16px;
    border-radius: 12px;
}
[data-testid="stMetricLabel"] { color: #b8c2d1; }
[data-testid="stMetricValue"] { color: #ffffff; }
</style>
""", unsafe_allow_html=True)


# -------------------- Load data --------------------
@st.cache_data
def load_data():
    data = pd.read_csv(
        r"C:\Users\Eng.Youssef\OneDrive\Desktop\projctML\sc_unsp\data.csv",
        encoding="ISO-8859-1"
    )
    data = data.dropna(subset=["CustomerID", "Description"])
    data = data.drop_duplicates().copy()
    data["InvoiceDate"] = pd.to_datetime(data["InvoiceDate"])
    data = data[data["UnitPrice"] > 0].copy()
    data["Total_Spend"] = data["Quantity"] * data["UnitPrice"]


    data["Transaction_Status"] = data["InvoiceNo"].astype(str).str.startswith("C").map(
        {True: "Cancelled", False: "Completed"}
    )

    return data


@st.cache_data
def load_customer_data():
    return pd.read_csv("customer_segments.csv")


@st.cache_data
def load_cluster_products():
    return pd.read_csv("top_products_per_cluster.csv")


try:
    df = load_data()
except FileNotFoundError:
    st.error("لم يتم العثور على data.csv.")
    st.stop()


sales = df[df["Transaction_Status"] == "Completed"].copy()


# -------------------- Sidebar --------------------
st.sidebar.title("🛍️ Retail BI")
st.sidebar.caption("Retail Business Intelligence Project")

page = st.sidebar.radio(
    "Navigation",
    ["Overview", "Customer Segmentation"]
)

st.sidebar.markdown("---")
st.sidebar.caption("Data source: Online Retail dataset")


# ============================================================
#                       OVERVIEW PAGE
# ============================================================

if page == "Overview":

    st.title("🛍️ Retail Business Intelligence Dashboard")
    st.caption("An overview of sales performance, customers, and products.")

    # Date filter
    min_date = sales["InvoiceDate"].min().date()
    max_date = sales["InvoiceDate"].max().date()

    selected_dates = st.date_input(
        "Select date range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )

    if isinstance(selected_dates, tuple) and len(selected_dates) == 2:
        start_date, end_date = selected_dates

        filtered_sales = sales[
            sales["InvoiceDate"].dt.date.between(start_date, end_date)
        ].copy()
    else:
        filtered_sales = sales.copy()

    if filtered_sales.empty:
        st.warning("No completed sales found in this date range.")
        st.stop()

    # KPI calculations
    revenue = filtered_sales["Total_Spend"].sum()
    customers = filtered_sales["CustomerID"].nunique()
    transactions = filtered_sales["InvoiceNo"].nunique()

    avg_transaction = (
        filtered_sales.groupby("InvoiceNo")["Total_Spend"].sum().mean()
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Revenue", f"£{revenue:,.0f}")
    c2.metric("Customers", f"{customers:,}")
    c3.metric("Completed Transactions", f"{transactions:,}")
    c4.metric("Avg. Transaction Value", f"£{avg_transaction:,.2f}")

    st.markdown("---")

    # Monthly revenue
    monthly = filtered_sales.copy()
    monthly["Month"] = monthly["InvoiceDate"].dt.to_period("M").astype(str)

    monthly_revenue = monthly.groupby(
        "Month", as_index=False
    )["Total_Spend"].sum()

    # Top products
    top_products = (
        filtered_sales.groupby("Description", as_index=False)["Quantity"]
        .sum()
        .sort_values("Quantity", ascending=False)
        .head(10)
    )

    left, right = st.columns(2)

    with left:
        st.subheader("Monthly Revenue")

        fig_month = px.line(
            monthly_revenue,
            x="Month",
            y="Total_Spend",
            markers=True,
            labels={
                "Month": "Month",
                "Total_Spend": "Revenue (£)"
            }
        )

        fig_month.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)"
        )

        st.plotly_chart(fig_month, use_container_width=True)

    with right:
        st.subheader("Top 10 Products by Quantity")

        fig_products = px.bar(
            top_products.sort_values("Quantity"),
            x="Quantity",
            y="Description",
            orientation="h",
            labels={
                "Quantity": "Quantity Sold",
                "Description": "Product"
            }
        )

        fig_products.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)"
        )

        st.plotly_chart(fig_products, use_container_width=True)

    # Country chart
    st.subheader("Revenue by Country")

    country_revenue = (
        filtered_sales.groupby("Country", as_index=False)["Total_Spend"]
        .sum()
        .sort_values("Total_Spend", ascending=False)
        .head(10)
    )

    fig_country = px.bar(
        country_revenue,
        x="Country",
        y="Total_Spend",
        labels={
            "Total_Spend": "Revenue (£)",
            "Country": "Country"
        }
    )

    fig_country.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)"
    )

    st.plotly_chart(fig_country, use_container_width=True)

    st.caption(
        "Note: Sales KPIs and sales charts include completed transactions only. "
        "Currency is GBP (£)."
    )


# ============================================================
#                 CUSTOMER SEGMENTATION PAGE
# ============================================================

elif page == "Customer Segmentation":

    st.title("👥 Customer Segmentation")
    st.caption(
        "Understanding customer groups using K-Means Clustering."
    )

    try:
        customer_data = load_customer_data()
        cluster_products = load_cluster_products()

    except FileNotFoundError:
        st.error(
            "Customer segmentation files were not found. "
            "Make sure customer_segments.csv and "
            "top_products_per_cluster.csv are in the same folder as app.py."
        )
        st.stop()

    if "cluster" not in customer_data.columns:
        st.error("The customer file does not contain a cluster column.")
        st.stop()

    # Cluster statistics
    cluster_counts = (
        customer_data.groupby("cluster")["CustomerID"]
        .nunique()
        .reset_index(name="Customers")
    )

    cluster_counts["Percentage"] = (
        cluster_counts["Customers"] /
        cluster_counts["Customers"].sum() * 100
    )

    total_customers = customer_data["CustomerID"].nunique()
    number_of_clusters = customer_data["cluster"].nunique()

    # KPIs
    c1, c2, c3 = st.columns(3)

    c1.metric("Total Customers", f"{total_customers:,}")
    c2.metric("Number of Clusters", number_of_clusters)
    c3.metric("Largest Cluster", f"{cluster_counts['Customers'].max():,}")

    st.markdown("---")

    # Cluster distribution
    left, right = st.columns(2)

    with left:

        st.subheader("Customer Distribution")

        fig_cluster = px.pie(
            cluster_counts,
            names="cluster",
            values="Customers",
            hole=0.45,
            title="Customers by Cluster"
        )

        fig_cluster.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)"
        )

        st.plotly_chart(fig_cluster, use_container_width=True)

    with right:

        st.subheader("Cluster Comparison")

        fig_comparison = px.bar(
            cluster_counts,
            x="cluster",
            y="Customers",
            text="Customers",
            title="Number of Customers in Each Cluster",
            labels={
                "cluster": "Cluster",
                "Customers": "Number of Customers"
            }
        )

        fig_comparison.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)"
        )

        st.plotly_chart(fig_comparison, use_container_width=True)

    # Cluster percentages
    st.subheader("Cluster Statistics")

    display_clusters = cluster_counts.copy()
    display_clusters["Percentage"] = (
        display_clusters["Percentage"].round(2).astype(str) + "%"
    )

    st.dataframe(
        display_clusters,
        use_container_width=True,
        hide_index=True
    )

    st.markdown("---")

    # Products in each cluster
    st.subheader("🏆 Best-Selling Products in Each Cluster")

    selected_cluster = st.selectbox(
        "Select Customer Cluster",
        sorted(cluster_products["cluster"].unique())
    )

    selected_products = cluster_products[
        cluster_products["cluster"] == selected_cluster
    ].sort_values("Quantity", ascending=False)

    fig_top_products = px.bar(
        selected_products.sort_values("Quantity"),
        x="Quantity",
        y="Description",
        orientation="h",
        title=f"Top Products in Cluster {selected_cluster}",
        labels={
            "Quantity": "Quantity Sold",
            "Description": "Product"
        }
    )

    fig_top_products.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)"
    )

    st.plotly_chart(fig_top_products, use_container_width=True)

    st.markdown("---")

    # Customer data
    st.subheader("Customer Data by Cluster")

    selected_customers = customer_data[
        customer_data["cluster"] == selected_cluster
    ]

    st.dataframe(
        selected_customers,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Customer segmentation is based on the K-Means results "
        "generated during the project analysis."
    )

# ============================================================
#                    CUSTOMER EXPLORER
# ============================================================

elif page == "Customer Explorer":

    st.title("🔎 Customer Explorer")
    st.caption("Explore individual customer profiles and recommendations.")

    try:
        customer_data = load_customer_data()
    except FileNotFoundError:
        st.error("Customer data file not found.")
        st.stop()

    # Customer selection
    customer_ids = sorted(customer_data["CustomerID"].dropna().unique())

    selected_customer = st.selectbox(
        "Search Customer ID",
        customer_ids
    )

    customer = customer_data[
        customer_data["CustomerID"] == selected_customer
    ]

    if not customer.empty:

        customer = customer.iloc[0]

        st.markdown("---")

        # Customer KPIs
        c1, c2, c3 = st.columns(3)

        c1.metric("Customer ID", int(customer["CustomerID"]))
        c2.metric("Customer Cluster", int(customer["cluster"]))

        c3.metric(
            "Days Since Last Purchase",
            int(customer["Days_Since_Last_Purchase"])
            if "Days_Since_Last_Purchase" in customer_data.columns
            else "N/A"
        )

        st.markdown("---")

        # Customer profile
        st.subheader("👤 Customer Profile")

        profile = customer.to_frame(name="Value")
        st.dataframe(profile, use_container_width=True)

        st.markdown("---")

        # Product recommendations
        st.subheader("🎯 Recommended Products")

        recommendation_columns = [
            ("Rec1_StockCode", "Rec1_Description"),
            ("Rec2_StockCode", "Rec2_Description"),
            ("Rec3_StockCode", "Rec3_Description")
        ]

        rec_cols = st.columns(3)

        for i, (code_col, description_col) in enumerate(recommendation_columns):

            with rec_cols[i]:

                description = customer.get(description_col)
                code = customer.get(code_col)

                st.markdown(f"### Recommendation {i + 1}")

                if pd.notna(description):
                    st.success(str(description))
                    st.caption(f"Stock Code: {code}")
                else:
                    st.info("No recommendation available.")

page = st.sidebar.radio(
    "Choose a Page",
    ["Home", "Customer Segmentation", "Market Basket Analysis", "About"]
)
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

df = pd.read_csv(BASE_DIR / "data.csv", encoding="latin1")
