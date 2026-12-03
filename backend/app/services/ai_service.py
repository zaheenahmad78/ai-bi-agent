import re
from openai import OpenAI
from sqlalchemy import text
from app.database import SessionLocal
from app.core.config import settings

# Groq ka base_url (OpenAI compatible)
client = OpenAI(
    api_key=settings.OPENAI_API_KEY,
    base_url="https://api.groq.com/openai/v1"
)

MODEL_NAME = "openai/gpt-oss-20b"

FORBIDDEN_KEYWORDS = [
    "insert", "update", "delete", "drop", "alter", "truncate", "create",
    "grant", "revoke", "copy", "merge", "call", "execute", "vacuum",
    "pg_sleep", "pg_read_file", "pg_ls_dir", "lo_import", "lo_export",
    "dblink", "set", "reset", "do",
]

ALLOWED_TABLES = {"customers", "products", "orders"}


def validate_sql(sql: str) -> str:
    if not sql or not sql.strip():
        raise ValueError("Empty query generated.")

    cleaned = sql.strip()
    cleaned = re.sub(r"--.*?$", "", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"/\*.*?\*/", "", cleaned, flags=re.DOTALL)
    cleaned = cleaned.strip()

    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].strip()

    if ";" in cleaned:
        raise ValueError("Multiple SQL statements are not allowed.")

    lowered = cleaned.lower()

    if not (lowered.startswith("select") or lowered.startswith("with")):
        raise ValueError("Only SELECT queries are allowed.")

    for keyword in FORBIDDEN_KEYWORDS:
        if re.search(rf"\b{keyword}\b", lowered):
            raise ValueError(f"Query blocked: '{keyword.upper()}' is not allowed.")

    if re.search(r"\b(pg_catalog|information_schema|pg_[a-z_]+)\b", lowered):
        raise ValueError("Access to system tables is not allowed.")

    used_tables = set(re.findall(r"\b(?:from|join)\s+([a-z_][a-z0-9_]*)", lowered))
    cte_names = set(re.findall(r"\b([a-z_][a-z0-9_]*)\s+as\s*\(", lowered))
    unknown = used_tables - ALLOWED_TABLES - cte_names
    if unknown:
        raise ValueError(f"Unknown or restricted table: {', '.join(sorted(unknown))}")

    return cleaned


def generate_sql_from_question(question: str) -> str:
    schema = """
    Tables:
    - customers (id, name, city, created_at)
    - products (id, name, category, price)
    - orders (id, customer_id, product_id, quantity, total_amount, order_date)

    Foreign Keys:
    - orders.customer_id -> customers.id
    - orders.product_id -> products.id
    """

    prompt = f"""
    You are an expert SQL developer. Based on the schema below, write a valid PostgreSQL query to answer the user's question.

    IMPORTANT RULES:
    1. ONLY return the SQL query, no explanations, no markdown formatting like ```sql.
    2. The query MUST be a read-only SELECT query. Never use INSERT, UPDATE, DELETE, DROP or any other write command.
    3. The query MUST return exactly TWO columns.
    4. The FIRST column must be a string (e.g., name, city, category) for the X-axis.
    5. The SECOND column must be a numeric value (e.g., total revenue, count, sum) for the Y-axis.
    6. Add an ORDER BY clause to sort the results and a LIMIT clause (e.g., LIMIT 10) to show only the top results.
    7. If the question asks to modify or delete data, return exactly: SELECT 'blocked' AS name, 0 AS value
    8. For trend or over-time questions, group by month and ORDER BY the date ascending (oldest first).

    Schema:
    {schema}

    Question: {question}
    """

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
        temperature=0
    )

    sql = response.choices[0].message.content.strip()

    if sql.startswith("```sql"):
        sql = sql.replace("```sql", "").replace("```", "").strip()
    elif sql.startswith("```"):
        sql = sql.replace("```", "").strip()

    return sql


def generate_insight(question: str, data: list):
    """Data dekh kar 2-3 line ka business insight deta hai.
    Fail ho jaye toh None return karta hai (app crash nahi hoga)."""
    if not data:
        return None

    rows = data[:20]  # zyada data AI ko nahi bhejna

    prompt = f"""
    You are a business data analyst. A user asked this question about their business:
    "{question}"

    The database returned this data (this may be only the top rows, NOT the full dataset):
    {rows}

    Write a short business insight in 2 to 3 sentences:
    - Start by directly answering the question using the real numbers.
    - Then mention one useful observation based ONLY on the rows shown (for example the gap between the top item and the next one).
    - The data may be a partial result (top N rows). NEVER say anything is a percentage or share of the "total", and never claim other items contributed nothing.
    - If only one row is shown, just state that result clearly and do not compare it to anything.
    - Use only the numbers present in the data. Do not invent anything.
    - Plain text only, no markdown, no bullet points.
    """

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3
        )
        insight = (response.choices[0].message.content or "").strip()
        return insight or None
    except Exception:
        return None


def execute_sql_and_get_answer(sql_query: str):
    db = SessionLocal()
    try:
        db.execute(text("SET TRANSACTION READ ONLY"))
        db.execute(text("SET LOCAL statement_timeout = 5000"))

        result = db.execute(text(sql_query))
        rows = result.fetchall()
        columns = result.keys()
        data = [dict(zip(columns, row)) for row in rows]
        return data
    except Exception as e:
        db.rollback()
        return {"error": str(e)}
    finally:
        db.close()