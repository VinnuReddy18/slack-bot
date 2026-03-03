"""
NL-to-SQL module — converts natural language questions to SQL using LangChain.
Includes caching and SQL safeguard validation.
"""

import re
import time
import hashlib
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from src.config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, LLM_MODEL, CACHE_TTL_SECONDS
from src.database import get_table_info
from src.safeguards import validate_sql  # noqa: F401 — re-exported for backwards compat

# ── LLM setup (via OpenRouter — OpenAI-compatible API) ─────────────
_llm = ChatOpenAI(
    model=LLM_MODEL,
    api_key=OPENROUTER_API_KEY,
    base_url=OPENROUTER_BASE_URL,
    temperature=0,
)

_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are a SQL expert. Given a natural language question about sales data, "
        "generate a single PostgreSQL SELECT statement to answer it.\n\n"
        "DATABASE SCHEMA:\n{table_info}\n\n"
        "RULES:\n"
        "1. Output ONLY the SQL query — no explanations, no markdown fencing.\n"
        "2. Use only SELECT statements.\n"
        "3. Always use the full table name: public.sales_daily\n"
        "4. Use appropriate aggregations (SUM, COUNT, AVG) when the question implies them.\n"
        "5. If the question mentions a date, use it in the WHERE clause.\n"
        "6. Format dates as 'YYYY-MM-DD'.\n"
        "7. Do NOT select the created_at column — it is internal only.\n"
        "8. If the question is gibberish, nonsensical, or completely unrelated to sales data, "
        "output exactly: INVALID_QUESTION\n\n"
        "EXAMPLES OF COMPLEX QUERIES:\n\n"
        "Q: Which region had the highest growth between sep 1 and sep 2?\n"
        "A: SELECT a.region, (SUM(b.revenue) - SUM(a.revenue)) AS growth "
        "FROM public.sales_daily a "
        "JOIN public.sales_daily b ON a.region = b.region AND a.category = b.category "
        "WHERE a.date = '2025-09-01' AND b.date = '2025-09-02' "
        "GROUP BY a.region ORDER BY growth DESC LIMIT 1;\n\n"
        "Q: What percentage of total revenue comes from Electronics?\n"
        "A: SELECT ROUND(SUM(CASE WHEN category = 'Electronics' THEN revenue ELSE 0 END) "
        "/ SUM(revenue) * 100, 2) AS electronics_percentage FROM public.sales_daily;\n\n"
        "Q: Compare revenue between two dates\n"
        "A: SELECT region, "
        "SUM(CASE WHEN date = '2025-09-01' THEN revenue ELSE 0 END) AS sep_1_revenue, "
        "SUM(CASE WHEN date = '2025-09-02' THEN revenue ELSE 0 END) AS sep_2_revenue, "
        "SUM(CASE WHEN date = '2025-09-02' THEN revenue ELSE 0 END) - "
        "SUM(CASE WHEN date = '2025-09-01' THEN revenue ELSE 0 END) AS difference "
        "FROM public.sales_daily GROUP BY region ORDER BY difference DESC;\n\n"
        "Q: Top 3 categories by orders\n"
        "A: SELECT category, SUM(orders) AS total_orders "
        "FROM public.sales_daily GROUP BY category ORDER BY total_orders DESC LIMIT 3;\n\n"
        "Q: asdfghjkl\n"
        "A: INVALID_QUESTION\n"
    ),
    ("human", "{question}"),
])

_chain = _prompt | _llm

# ── Cache ──────────────────────────────────────────────────────────
_cache: dict[str, dict] = {}


def _cache_key(question: str) -> str:
    """Generate a cache key from the question."""
    normalized = question.strip().lower()
    return hashlib.md5(normalized.encode()).hexdigest()


def _clean_sql(raw: str) -> str:
    """Strip markdown fencing and whitespace from LLM output."""
    # Remove ```sql ... ``` or ``` ... ```
    cleaned = re.sub(r"```(?:sql)?\s*", "", raw)
    cleaned = re.sub(r"```", "", cleaned)
    cleaned = cleaned.strip().rstrip(";")
    return cleaned + ";"


def convert(question: str, use_cache: bool = True) -> dict:
    """
    Convert a natural language question to SQL.

    Args:
        question: The user's natural language question.
        use_cache: Whether to check the cache first.

    Returns:
        {
            "sql": str,
            "cached": bool,
            "error": str | None
        }
    """
    # ── Check cache ────────────────────────────────────────────
    key = _cache_key(question)
    if use_cache and key in _cache:
        entry = _cache[key]
        if time.time() - entry["timestamp"] < CACHE_TTL_SECONDS:
            return {"sql": entry["sql"], "cached": True, "error": None}
        else:
            del _cache[key]  # Expired

    # ── Call LangChain ─────────────────────────────────────────
    try:
        table_info = get_table_info()
        response = _chain.invoke({
            "table_info": table_info,
            "question": question,
        })
        raw_sql = response.content
        sql = _clean_sql(raw_sql)
    except Exception as e:
        return {"sql": None, "cached": False, "error": f"LLM error: {str(e)}"}

    # ── Check for invalid question ─────────────────────────────
    if "INVALID_QUESTION" in sql.upper().replace("_", "_"):
        return {"sql": None, "cached": False, "error": "Could not understand the question. Please ask something related to sales data (e.g. revenue, orders, regions, categories)."}

    # ── Validate ───────────────────────────────────────────────
    is_valid, error_msg = validate_sql(sql)
    if not is_valid:
        return {"sql": sql, "cached": False, "error": f"Safety check failed: {error_msg}"}

    # ── Store in cache ─────────────────────────────────────────
    _cache[key] = {"sql": sql, "timestamp": time.time()}

    return {"sql": sql, "cached": False, "error": None}


def generate_insight(question: str, columns: list, rows: list) -> str:
    """
    Generate a brief, professional insight about the query results.

    Args:
        question: The user's original question.
        columns: Column names from the result.
        rows: Result rows (list of lists).

    Returns:
        A short 1-2 sentence insight string.
    """
    # Build a compact representation of the results
    if not rows:
        return "No matching records were found for this query."

    # Limit data sent to LLM
    preview_rows = rows[:10]
    data_str = ", ".join(columns) + "\n"
    for row in preview_rows:
        data_str += ", ".join(str(v) for v in row) + "\n"

    insight_prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "You are a concise data analyst. Given a question and its query results, "
            "write a brief 1-2 sentence insight that directly answers the question. "
            "Be specific — reference actual numbers and values from the data. "
            "Do NOT use emojis. Keep it professional and to the point."
        ),
        (
            "human",
            "Question: {question}\n\nResults:\n{data}"
        ),
    ])

    try:
        chain = insight_prompt | _llm
        response = chain.invoke({"question": question, "data": data_str})
        return response.content.strip()
    except Exception:
        return ""
