import pandas as pd
from sqlalchemy import create_engine
import os

# Absolute paths
BASE_DIR = os.path.dirname(__file__)
CSV_PATH = os.path.abspath(os.path.join(BASE_DIR, "../data/ecommerce.csv"))
DB_PATH = os.path.abspath(os.path.join(BASE_DIR, "../data/nl2sql.db"))

# Load CSV
df = pd.read_csv(CSV_PATH, encoding="ISO-8859-1")
df = df.dropna(subset=["CustomerID"])
df["CustomerID"] = df["CustomerID"].astype(int)
df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
df["Quantity"] = df["Quantity"].astype(int)
df["UnitPrice"] = df["UnitPrice"].astype(float)
df["Total"] = df["Quantity"] * df["UnitPrice"]

# Customers
customers = (
    df.groupby("CustomerID")
    .agg(city=("Country", "first"), signup_date=("InvoiceDate", "min"))
    .reset_index()
)
customers["name"] = "Customer_" + customers["CustomerID"].astype(str)
customers["email"] = customers["CustomerID"].astype(str) + "@example.com"
customers = customers[["CustomerID", "name", "email", "city", "signup_date"]]
customers.columns = ["id", "name", "email", "city", "signup_date"]

# Products
products = (
    df.groupby("StockCode")
    .agg(name=("Description", "first"), price=("UnitPrice", "mean"))
    .reset_index()
)
products["category"] = "general"
products["stock"] = 100
products = products[["StockCode", "name", "category", "price", "stock"]]
products.columns = ["id", "name", "category", "price", "stock"]

# Orders
orders = df[["InvoiceNo", "CustomerID", "StockCode", "Quantity", "InvoiceDate", "Total"]].copy()
orders.columns = ["id", "customer_id", "product_id", "quantity", "order_date", "total"]

# Sales
sales = orders.copy()
sales.reset_index(drop=True, inplace=True)
sales["id"] = sales.index
sales["revenue"] = sales["total"]
sales["profit_margin"] = sales["revenue"] * 0.2
sales["sales_date"] = sales["order_date"]
sales = sales[["id", "id", "revenue", "profit_margin", "sales_date"]]
sales.columns = ["id", "order_id", "revenue", "profit_margin", "sales_date"]

# Save to SQLite
engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)
customers.to_sql("customers", engine, if_exists="replace", index=False)
products.to_sql("products", engine, if_exists="replace", index=False)
orders.to_sql("orders", engine, if_exists="replace", index=False)
sales.to_sql("sales", engine, if_exists="replace", index=False)

print("✅ Database created successfully at", DB_PATH)
