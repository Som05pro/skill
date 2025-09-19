import streamlit as st
import requests
import pandas as pd
import sqlite3
import os

# Absolute path to DB
DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "../data/nl2sql.db"))

# Check if DB exists
if not os.path.exists(DB_PATH):
    st.error(f"Database not found at {DB_PATH}. Please run create_db.py first.")
    st.stop()

API_URL = "http://127.0.0.1:8000/nl2sql"

st.set_page_config(page_title="NL→SQL Dashboard", layout="wide")
st.title("🔍 NL→SQL Dashboard")

# KPIs
def get_kpis():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT SUM(revenue) FROM sales;")
    revenue = cur.fetchone()[0] or 0
    cur.execute("SELECT COUNT(DISTINCT id) FROM orders;")
    orders = cur.fetchone()[0] or 0
    cur.execute("SELECT COUNT(DISTINCT id) FROM customers;")
    customers = cur.fetchone()[0] or 0
    conn.close()
    return revenue, orders, customers

rev, ords, custs = get_kpis()
col1, col2, col3 = st.columns(3)
with col1: st.metric("💰 Total Revenue", f"${rev:,.0f}")
with col2: st.metric("📦 Total Orders", f"{ords}")
with col3: st.metric("👥 Customers", f"{custs}")

st.markdown("---")

# Predefined queries
queries = {
    "Top 5 Customers by Revenue": "Show top 5 customers by revenue",
    "Monthly Revenue": "Show total revenue per month",
    "Top 5 Products Sold": "Show top 5 products by quantity sold"
}

choice = st.selectbox("Choose a quick query:", list(queries.keys()))
query_input = st.text_input("Or type your question:", queries[choice])

if st.button("Run Query"):
    try:
        resp = requests.post(API_URL, json={"question": query_input})
        if resp.status_code == 200:
            data = resp.json()
            st.code(data["sql"], language="sql")
            df = pd.DataFrame(data["rows"])
            if not df.empty:
                st.dataframe(df)
                if "sales_date" in df.columns and "revenue" in df.columns:
                    df["sales_date"] = pd.to_datetime(df["sales_date"], errors="coerce")
                    df_chart = df.groupby(df["sales_date"].dt.to_period("M")).sum().reset_index()
                    st.line_chart(df_chart, x="sales_date", y="revenue")
            else:
                st.warning("No results found.")
        else:
            st.error(resp.json().get("detail", "Unknown error"))
    except Exception as e:
        st.error(f"Error: {e}")
