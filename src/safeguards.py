"""
SQL Safeguards module — validates generated SQL to prevent dangerous operations.
Separated from nl_to_sql so tests can import without needing env vars / LLM setup.
"""

import re

# ── Blocked SQL keywords ──────────────────────────────────────────
_DANGEROUS_KEYWORDS = [
    "DROP", "DELETE", "INSERT", "UPDATE", "ALTER",
    "TRUNCATE", "CREATE", "GRANT", "REVOKE", "EXEC",
]


def validate_sql(sql: str) -> tuple[bool, str]:
    """
    Validate that the SQL is a safe SELECT statement.

    Returns:
        (is_valid, error_message)
    """
    upper_sql = sql.upper().strip()

    # Must start with SELECT
    if not upper_sql.startswith("SELECT"):
        return False, "Only SELECT queries are allowed."

    # Check for dangerous keywords
    for keyword in _DANGEROUS_KEYWORDS:
        # Match as whole word to avoid false positives
        pattern = r"\b" + keyword + r"\b"
        if re.search(pattern, upper_sql):
            return False, f"Query contains forbidden keyword: {keyword}"

    return True, ""
