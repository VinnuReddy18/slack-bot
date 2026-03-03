# Slack AI Data Bot MVP 🤖

A Slack slash command bot that converts natural language questions into SQL, runs them on PostgreSQL, and replies with formatted results.

## Features

- **`/ask-data` command** — Ask questions in plain English
- **LangChain NL→SQL** — Powered by GPT-4o-mini
- **Formatted responses** — Results displayed as clean tables in Slack
- **CSV export** — Download results as CSV with one click
- **Chart generation** — Auto-generates charts for visual data
- **Caching** — Repeated questions are answered instantly (5-min TTL)
- **SQL safeguards** — Blocks dangerous queries (DROP, DELETE, etc.)

## Project Structure

```
slack-bot/
├── .env.example            # Environment variable template
├── requirements.txt        # Python dependencies
├── README.md
├── db/
│   ├── schema.sql          # Database schema
│   └── seed.sql            # Sample data
├── src/
│   ├── __init__.py
│   ├── app.py              # Slack Bolt app (entry point)
│   ├── config.py           # Environment config
│   ├── database.py         # Postgres connection & queries
│   ├── nl_to_sql.py        # LangChain NL→SQL + caching + safeguards
│   ├── formatter.py        # Slack Block Kit message builder
│   └── chart.py            # Matplotlib chart generation
└── tests/
    ├── test_formatter.py   # Formatter unit tests
    └── test_safeguards.py  # SQL validation tests
```

## Setup

### 1. Create a Slack App

1. Go to [api.slack.com/apps](https://api.slack.com/apps) → **Create New App** → **From Scratch**
2. Name it `Data Bot` and select your workspace
3. **OAuth & Permissions** → Add these Bot Token Scopes:
   - `chat:write`
   - `commands`
   - `files:write`
4. **Install to Workspace** → Copy the **Bot User OAuth Token** (`xoxb-...`)
5. **Basic Information** → Copy the **Signing Secret**
6. **Socket Mode** → Enable it → Generate an **App-Level Token** (`xapp-...`) with `connections:write` scope
7. **Slash Commands** → Create `/ask-data` with description "Ask a data question"

### 2. Set Up PostgreSQL

```bash
# Create the database and table
psql -U postgres -f db/schema.sql

# Seed sample data
psql -U postgres -d analytics -f db/seed.sql
```

### 3. Configure Environment

```bash
# Copy the template
cp .env.example .env

# Edit .env with your values:
# SLACK_BOT_TOKEN=xoxb-...
# SLACK_SIGNING_SECRET=...
# SLACK_APP_TOKEN=xapp-...
# DATABASE_URL=postgresql://postgres:password@localhost:5432/analytics
# OPENAI_API_KEY=sk-...
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the Bot

```bash
python -m src.app
```

## Usage

In any Slack channel where the bot is added:

```
/ask-data show revenue by region for 2025-09-01
/ask-data what category had the most orders?
/ask-data total revenue in the West region
/ask-data compare Electronics vs Grocery revenue
```

The bot will:
1. Convert your question to SQL
2. Run it on PostgreSQL
3. Reply with a formatted table + the generated SQL
4. Attach a chart image (if applicable)
5. Show an **Export CSV** button

## Running Tests

```bash
python -m pytest tests/ -v
```
