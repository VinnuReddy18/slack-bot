"""
Formatter module — converts query results into Slack Block Kit messages.
Professional formatting with no emojis, clean layout.
"""

from tabulate import tabulate

# Max rows to show in Slack reply
MAX_DISPLAY_ROWS = 10


def format_results(question: str, sql: str, result: dict, cached: bool = False, insight: str = "") -> list[dict]:
    """
    Build Slack Block Kit blocks from query results.

    Args:
        question: Original natural language question.
        sql: The generated SQL query.
        result: {"columns": [...], "rows": [...], "row_count": int}
        cached: Whether the result came from cache.
        insight: Brief data insight text from LLM.

    Returns:
        List of Slack Block Kit block dicts.
    """
    columns = result["columns"]
    rows = result["rows"]
    row_count = result["row_count"]

    # ── Build the results table ────────────────────────────────
    display_rows = rows[:MAX_DISPLAY_ROWS]
    table_str = tabulate(display_rows, headers=columns, tablefmt="simple", floatfmt=".2f")

    # Truncation notice
    truncated = ""
    if row_count > MAX_DISPLAY_ROWS:
        truncated = f"\n_Showing {MAX_DISPLAY_ROWS} of {row_count} rows._"

    # Cache notice
    cache_note = "  |  _served from cache_" if cached else ""

    blocks = [
        # ── Header ─────────────────────────────────────────────
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": "Query Results",
                "emoji": False,
            },
        },
        # ── Question ───────────────────────────────────────────
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*{question}*{cache_note}",
            },
        },
    ]

    # ── Generated SQL ──────────────────────────────────────────
    blocks.append({
        "type": "section",
        "text": {
            "type": "mrkdwn",
            "text": f"*Generated SQL:*\n```{sql}```",
        },
    })

    # ── Insight (if available) ─────────────────────────────────
    if insight:
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": insight,
            },
        })

    blocks.append({"type": "divider"})

    # ── Results Table ──────────────────────────────────────────
    blocks.append({
        "type": "section",
        "text": {
            "type": "mrkdwn",
            "text": f"```{table_str}```{truncated}",
        },
    })

    # ── Summary ────────────────────────────────────────────────
    blocks.append({
        "type": "context",
        "elements": [
            {
                "type": "mrkdwn",
                "text": f"{row_count} row{'s' if row_count != 1 else ''} returned",
            }
        ],
    })

    return blocks


def format_results_with_csv_button(question: str, sql: str, result: dict, cached: bool = False, insight: str = "") -> list[dict]:
    """
    Same as format_results but adds a CSV export button at the end.
    """
    blocks = format_results(question, sql, result, cached, insight)

    # Add CSV export button
    blocks.append(
        {
            "type": "actions",
            "elements": [
                {
                    "type": "button",
                    "text": {
                        "type": "plain_text",
                        "text": "Export CSV",
                        "emoji": False,
                    },
                    "action_id": "export_csv",
                    "style": "primary",
                }
            ],
        }
    )

    return blocks


def format_error(error_msg: str) -> list[dict]:
    """
    Build Slack Block Kit blocks for an error response.
    """
    return [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": "Query Failed",
                "emoji": False,
            },
        },
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"```{error_msg}```",
            },
        },
        {
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": "Try rephrasing your question, or check that the data exists.",
                }
            ],
        },
    ]
