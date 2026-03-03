"""
Slack AI Data Bot — Main Application

Entry point for the Slack Bolt app with /ask-data slash command.
Handles NL→SQL conversion, query execution, chart generation, and CSV export.
"""

import io
import csv
import logging
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from src.config import SLACK_BOT_TOKEN, SLACK_SIGNING_SECRET, SLACK_APP_TOKEN
from src.nl_to_sql import convert, generate_insight
from src.database import execute_query
from src.formatter import format_results_with_csv_button, format_error
from src.chart import generate_chart

# ── Logging ────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-7s │ %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ── Slack App ──────────────────────────────────────────────────────
app = App(
    token=SLACK_BOT_TOKEN,
    signing_secret=SLACK_SIGNING_SECRET,
)

# ── In-memory store for last query results (per user) ──────────────
_last_results: dict[str, dict] = {}


# ══════════════════════════════════════════════════════════════════
#  /ask-data Slash Command
# ══════════════════════════════════════════════════════════════════
@app.command("/ask-data")
def handle_ask_data(ack, command, respond, client):
    """Handle the /ask-data slash command."""
    ack()  # Acknowledge within 3 seconds

    question = command.get("text", "").strip()
    user_id = command.get("user_id", "unknown")
    channel_id = command.get("channel_id")

    if not question:
        respond(
            text="Please provide a question! Usage: `/ask-data show revenue by region for 2025-09-01`"
        )
        return

    logger.info(f"📥 User {user_id}: {question}")

    try:
        # ── Step 1: NL → SQL ───────────────────────────────────
        nl_result = convert(question)

        if nl_result["error"]:
            logger.error(f"❌ NL→SQL failed: {nl_result['error']}")
            respond(blocks=format_error(nl_result["error"]))
            return

        sql = nl_result["sql"]
        cached = nl_result["cached"]
        logger.info(f"🔄 SQL: {sql} {'(cached)' if cached else ''}")

        # ── Step 2: Execute SQL ────────────────────────────────
        result = execute_query(sql)
        logger.info(f"✅ {result['row_count']} rows returned")

        # ── Step 3: Store for CSV export ───────────────────────
        _last_results[user_id] = {
            "question": question,
            "sql": sql,
            "result": result,
        }

        # ── Step 4: Generate insight ───────────────────────────
        insight = ""
        if not cached:
            insight = generate_insight(question, result["columns"], result["rows"])
            logger.info(f"Insight: {insight}")

        # ── Step 5: Format and respond ─────────────────────────
        blocks = format_results_with_csv_button(question, sql, result, cached, insight)
        respond(blocks=blocks)

        # ── Step 5: Generate & upload chart (if applicable) ────
        chart_bytes = generate_chart(
            result["columns"], result["rows"], question
        )
        if chart_bytes:
            try:
                # Upload to user's DM to avoid channel permission issues
                dm = client.conversations_open(users=[user_id])
                dm_channel = dm["channel"]["id"]

                client.files_upload_v2(
                    channel=dm_channel,
                    content=chart_bytes,
                    filename="chart.png",
                    title=f"📈 Chart: {question[:50]}",
                )
                logger.info("📊 Chart uploaded")
            except Exception as chart_err:
                logger.warning(f"⚠️ Chart upload failed: {chart_err}")

    except Exception as e:
        logger.exception(f"💥 Unexpected error: {e}")
        respond(blocks=format_error(str(e)))


# ══════════════════════════════════════════════════════════════════
#  CSV Export Button Action
# ══════════════════════════════════════════════════════════════════
@app.action("export_csv")
def handle_export_csv(ack, body, client, respond):
    """Handle the Export CSV button click."""
    ack()

    user_id = body.get("user", {}).get("id", "unknown")

    # Get the last query result for this user
    last = _last_results.get(user_id)
    if not last:
        respond(text="⚠️ No recent query found. Run `/ask-data` first!")
        return

    result = last["result"]
    question = last["question"]

    # ── Generate CSV ───────────────────────────────────────────
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(result["columns"])
    writer.writerows(result["rows"])
    csv_content = output.getvalue()

    # ── Upload to user's DM ───────────────────────────────────
    try:
        dm = client.conversations_open(users=[user_id])
        dm_channel = dm["channel"]["id"]

        client.files_upload_v2(
            channel=dm_channel,
            content=csv_content,
            filename="query_results.csv",
            title=f"📥 CSV Export: {question[:50]}",
        )
        respond(text="✅ CSV file sent to your DMs!")
        logger.info(f"📥 CSV exported for user {user_id}")
    except Exception as e:
        logger.error(f"❌ CSV upload failed: {e}")
        respond(text=f"❌ Failed to export CSV: {str(e)}")


# ══════════════════════════════════════════════════════════════════
#  Entry Point
# ══════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    logger.info("🚀 Starting Slack AI Data Bot...")
    logger.info("   Commands: /ask-data <question>")
    logger.info("   Press Ctrl+C to stop")

    handler = SocketModeHandler(app, SLACK_APP_TOKEN)
    handler.start()
