"""
Database module — manages Postgres connection and query execution.
"""

from decimal import Decimal
from sqlalchemy import create_engine, text
from src.config import DATABASE_URL

# ── Singleton engine ───────────────────────────────────────────────
_engine = None


def get_engine():
    """Return a singleton SQLAlchemy engine."""
    global _engine
    if _engine is None:
        _engine = create_engine(DATABASE_URL, pool_pre_ping=True)
    return _engine


def execute_query(sql: str) -> dict:
    """
    Execute a SELECT query and return results.

    Returns:
        {
            "columns": ["col1", "col2", ...],
            "rows": [[val1, val2, ...], ...],
            "row_count": int
        }
    """
    engine = get_engine()
    with engine.connect() as conn:
        result = conn.execute(text(sql))
        columns = list(result.keys())
        rows = [list(row) for row in result.fetchall()]

        # Convert non-serializable types to strings
        for i, row in enumerate(rows):
            for j, val in enumerate(row):
                if isinstance(val, Decimal):
                    rows[i][j] = float(val)
                elif hasattr(val, "isoformat"):
                    rows[i][j] = val.isoformat()
                elif isinstance(val, (int, float, str, bool, type(None))):
                    pass
                else:
                    rows[i][j] = str(val)

        return {
            "columns": columns,
            "rows": rows,
            "row_count": len(rows),
        }


def get_table_info() -> str:
    """
    Return a text description of the sales_daily table for the LLM prompt.
    """
    return """
Table: public.sales_daily
Columns:
  - date        DATE          (NOT NULL) — the date of the sales record
  - region      TEXT          (NOT NULL) — geographic region (e.g. North, South, East, West)
  - category    TEXT          (NOT NULL) — product category (e.g. Electronics, Grocery, Fashion)
  - revenue     NUMERIC(12,2)(NOT NULL) — revenue in currency units
  - orders      INTEGER       (NOT NULL) — number of orders
Primary Key: (date, region, category)
""".strip()
