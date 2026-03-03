"""
Tests for the formatter module.
"""

from src.formatter import format_results, format_results_with_csv_button, format_error


def test_format_results_basic():
    """Test that format_results returns valid Slack Block Kit blocks."""
    result = {
        "columns": ["region", "revenue"],
        "rows": [["North", 125000.50], ["South", 54000.00]],
        "row_count": 2,
    }
    blocks = format_results("show revenue by region", "SELECT region, revenue FROM public.sales_daily;", result)

    assert isinstance(blocks, list)
    assert len(blocks) > 0

    # Check header block
    assert blocks[0]["type"] == "header"
    assert "Query Results" in blocks[0]["text"]["text"]

    # Check question is included
    question_block = blocks[1]
    assert "show revenue by region" in question_block["text"]["text"]

    # Check SQL block
    sql_block = blocks[2]
    assert "SELECT" in sql_block["text"]["text"]

    # Check row count context
    context_block = blocks[-1]
    assert context_block["type"] == "context"
    assert "2 rows" in context_block["elements"][0]["text"]


def test_format_results_single_row():
    """Test singular 'row' text for single result."""
    result = {
        "columns": ["total"],
        "rows": [[42]],
        "row_count": 1,
    }
    blocks = format_results("count something", "SELECT 42;", result)
    context = blocks[-1]
    assert "1 row " in context["elements"][0]["text"]


def test_format_results_with_csv_button():
    """Test that the CSV export button is added."""
    result = {
        "columns": ["region", "revenue"],
        "rows": [["North", 100]],
        "row_count": 1,
    }
    blocks = format_results_with_csv_button("test", "SELECT 1;", result)

    # Last block should be an actions block with the CSV button
    actions_block = blocks[-1]
    assert actions_block["type"] == "actions"
    assert actions_block["elements"][0]["action_id"] == "export_csv"


def test_format_results_cached_badge():
    """Test that cached results show the cache badge."""
    result = {
        "columns": ["x"],
        "rows": [[1]],
        "row_count": 1,
    }
    blocks = format_results("test", "SELECT 1;", result, cached=True)
    question_block = blocks[1]
    assert "cached" in question_block["text"]["text"]


def test_format_results_truncation():
    """Test that large result sets show truncation notice."""
    result = {
        "columns": ["id"],
        "rows": [[i] for i in range(25)],
        "row_count": 25,
    }
    blocks = format_results("test", "SELECT 1;", result)
    # The results block should mention "Showing 10 of 25"
    results_text = blocks[4]["text"]["text"]
    assert "10" in results_text
    assert "25" in results_text


def test_format_error():
    """Test error formatting."""
    blocks = format_error("relation does not exist")

    assert isinstance(blocks, list)
    assert blocks[0]["type"] == "header"
    assert "Failed" in blocks[0]["text"]["text"]
    assert "relation does not exist" in blocks[1]["text"]["text"]
