"""
Tests for SQL safeguard validation.
"""

from src.safeguards import validate_sql


def test_valid_select():
    """Valid SELECT queries should pass."""
    valid, msg = validate_sql("SELECT * FROM public.sales_daily;")
    assert valid is True
    assert msg == ""


def test_valid_select_with_where():
    """SELECT with WHERE should pass."""
    valid, msg = validate_sql("SELECT region, SUM(revenue) FROM public.sales_daily WHERE date = '2025-09-01' GROUP BY region;")
    assert valid is True


def test_valid_aggregate():
    """Aggregate queries should pass."""
    valid, msg = validate_sql("SELECT COUNT(*), AVG(revenue) FROM public.sales_daily;")
    assert valid is True


def test_reject_drop():
    """DROP statements should be rejected."""
    valid, msg = validate_sql("DROP TABLE public.sales_daily;")
    assert valid is False
    assert "DROP" in msg


def test_reject_delete():
    """DELETE statements should be rejected."""
    valid, msg = validate_sql("DELETE FROM public.sales_daily;")
    assert valid is False
    assert "DELETE" in msg


def test_reject_insert():
    """INSERT statements should be rejected."""
    valid, msg = validate_sql("INSERT INTO public.sales_daily VALUES ('2025-09-03', 'North', 'Electronics', 100, 10);")
    assert valid is False


def test_reject_update():
    """UPDATE statements should be rejected."""
    valid, msg = validate_sql("UPDATE public.sales_daily SET revenue = 0;")
    assert valid is False
    assert "UPDATE" in msg


def test_reject_alter():
    """ALTER statements should be rejected."""
    valid, msg = validate_sql("ALTER TABLE public.sales_daily ADD COLUMN foo TEXT;")
    assert valid is False


def test_reject_truncate():
    """TRUNCATE statements should be rejected."""
    valid, msg = validate_sql("TRUNCATE public.sales_daily;")
    assert valid is False


def test_reject_select_with_drop():
    """SELECT containing DROP should be rejected."""
    valid, msg = validate_sql("SELECT * FROM public.sales_daily; DROP TABLE public.sales_daily;")
    assert valid is False
    assert "DROP" in msg


def test_reject_non_select():
    """Non-SELECT queries should be rejected."""
    valid, msg = validate_sql("GRANT ALL ON public.sales_daily TO public;")
    assert valid is False
    assert "SELECT" in msg
