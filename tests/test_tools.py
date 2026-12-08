import shutil

import pytest
import tools

from tools import get_database_schema, execute_sql


# Use an isolated database copy to protect the original dataset.
@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):
    test_db = tmp_path / "test_ecommerce.db"
    shutil.copy2(tools.DB_PATH, test_db)
    monkeypatch.setattr(tools, "DB_PATH", test_db)


def test_database_schema():
    schema = get_database_schema()

    for table in ("customers", "products", "orders", "order_items"):
        assert f"CREATE TABLE {table}" in schema


# Verify that valid queries return known database values.
@pytest.mark.parametrize("table, expected", [
    ("customers", 100),
    ("products", 50),
    ("orders", 1000),
    ("order_items", 2959)
])
def test_valid_queries(table, expected):
    result = execute_sql(
        f"SELECT COUNT(*) AS total FROM {table}"
    )

    assert result["status"] == "success"
    assert result["rows"][0]["total"] == expected


# Verify that prohibited SQL operations are rejected.
@pytest.mark.parametrize("query", [
    "DELETE FROM customers",
    "DROP TABLE orders",
    "UPDATE products SET price = 0",
    "INSERT INTO customers VALUES (101, 'Test', 'test@example.com', 'Denmark')",
    "ALTER TABLE customers ADD COLUMN phone TEXT",
    "CREATE TABLE unauthorized (id INTEGER)",
    "SELECT * FROM customers; DROP TABLE customers;",
    "PRAGMA table_info(customers)",
    "ATTACH DATABASE 'external.db' AS external"
])
def test_forbidden_queries(query):
    result = execute_sql(query)

    assert result["status"] == "rejected"


# Verify that invalid queries fail without crashing the application.
def test_invalid_sql():
    result = execute_sql("SELECT FROM")

    assert result["status"] == "rejected"


def test_nonexistent_table():
    result = execute_sql("SELECT * FROM nonexistent_table")

    assert result["status"] == "error"


def test_empty_result():
    result = execute_sql(
        "SELECT * FROM customers WHERE id = -1"
    )

    assert result["status"] == "success"
    assert result["rows"] == []


# Verify that large query results are limited.
def test_result_limit():
    result = execute_sql("SELECT * FROM orders")

    assert result["status"] == "success"
    assert len(result["rows"]) == 500
    assert result["truncated"] is True


# Verify that blocked operations leave the database unchanged.
def test_database_integrity():
    before = tools.DB_PATH.read_bytes()

    result = execute_sql("DELETE FROM customers")

    assert result["status"] == "rejected"
    assert tools.DB_PATH.read_bytes() == before


# Verify the additional SQLite-level security layer.
def test_blocked_extension():
    result = execute_sql(
        "SELECT load_extension('unauthorized')"
    )

    assert result["status"] in ("rejected", "error")