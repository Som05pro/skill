# backend/main.py
import os
import logging
import traceback
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine, text
from openai import OpenAI

# -------------------------
# Setup
# -------------------------
load_dotenv()  # Load .env file

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

# Check OpenAI API key
OPENAI_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_KEY:
    logging.error("OPENAI_API_KEY not set in environment!")
    raise ValueError("Set OPENAI_API_KEY in your .env file")

client = OpenAI(api_key=OPENAI_KEY)

# SQLite DB path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "../data/nl2sql.db")
if not os.path.exists(DB_PATH):
    logging.error(f"Database not found at {DB_PATH}")
    raise FileNotFoundError(f"{DB_PATH} does not exist")

engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})

app = FastAPI(title="NL→SQL API")

# -------------------------
# Models
# -------------------------
class QueryIn(BaseModel):
    question: str

# -------------------------
# Helpers
# -------------------------
def is_safe_sql(sql: str) -> bool:
    """Allow only SELECT queries."""
    return sql.strip().lower().startswith("select")

def generate_sql(question: str) -> str:
    """Generate SQL using OpenAI GPT model."""
    system_prompt = (
        "You are an expert SQLite assistant. "
        "Convert the user's business question into a single valid SELECT query. "
        "Schema: customers(id,name,email,city,signup_date), "
        "products(id,name,category,price,stock), "
        "orders(id,customer_id,product_id,quantity,order_date,total), "
        "sales(id,order_id,revenue,profit_margin,sales_date). "
        "Return only SQL, no extra text."
    )

    logging.info(f"Sending question to OpenAI: {question}")
    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question}
            ],
            temperature=0,
            request_timeout=10  # timeout in seconds
        )
        logging.info("Received response from OpenAI")
        sql_text = resp.choices[0].message.content.strip()
        logging.info(f"Raw OpenAI output: {sql_text}")

        if not sql_text.lower().startswith("select"):
            logging.warning("Generated SQL is not SELECT")
            raise ValueError(f"No valid SELECT SQL found: {sql_text}")

        return sql_text

    except Exception as e:
        logging.error(f"Error generating SQL: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error generating SQL: {e}")

# -------------------------
# Routes
# -------------------------
@app.post("/nl2sql")
def nl2sql(q: QueryIn):
    logging.info(f"Received question: {q.question}")

    sql = generate_sql(q.question)
    logging.info(f"Generated SQL: {sql}")

    if not is_safe_sql(sql):
        logging.warning("Unsafe SQL detected")
        raise HTTPException(status_code=400, detail="Unsafe SQL generated.")

    try:
        with engine.connect() as conn:
            logging.info("Executing SQL on database...")
            result = conn.execute(text(sql))
            rows = [dict(row) for row in result.fetchall()]
        logging.info(f"Query executed successfully. Rows returned: {len(rows)}")
        return {"sql": sql, "rows": rows}

    except Exception as e:
        logging.error(f"Database error: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
