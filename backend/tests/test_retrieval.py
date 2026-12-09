import pytest
from sqlglot import exp, parse_one

from app.services.schema_catalog import ALL_TABLES, render_schema, retrieve_tables
from tests.conftest import QUESTIONS


@pytest.mark.parametrize("item", QUESTIONS, ids=lambda i: f"q{i['id']}")
def test_retrieval_finds_needed_tables(item):
    needed = {t.name for t in parse_one(item["gold_sql"], read="postgres").find_all(exp.Table)}
    assert needed <= set(retrieve_tables(item["question"], ALL_TABLES))


def test_retrieval_narrows_the_schema():
    assert retrieve_tables("How many support tickets are open?", ALL_TABLES) == ["customers", "support_tickets"]


def test_unrelated_question_gets_full_schema():
    assert set(retrieve_tables("hello there", ALL_TABLES)) == ALL_TABLES


def test_missing_tables_are_never_offered():
    assert retrieve_tables("total refunds", {"customers", "orders", "products"}) \
        == ["customers", "orders", "products"]


def test_render_schema_lists_foreign_keys():
    assert "orders.customer_id -> customers.id" in render_schema(["customers", "orders"])
