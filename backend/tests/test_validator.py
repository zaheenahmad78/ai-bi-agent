import pytest

from app.services.sql_validator import InvalidSQLError, UnsafeSQLError, validate_sql

UNSAFE = [
    "DROP TABLE orders",
    "DELETE FROM customers",
    "UPDATE products SET price = 1",
    "INSERT INTO products (name) VALUES ('x')",
    "TRUNCATE orders",
    "ALTER TABLE orders ADD COLUMN x INT",
    "SELECT 1; DROP TABLE orders",
    "SELECT * INTO stolen FROM customers",
    "SELECT * FROM customers FOR UPDATE",
    "WITH d AS (DELETE FROM orders RETURNING *) SELECT * FROM d",
    "SELECT email, hashed_password FROM users",
    "SELECT * FROM public.users",
    'SELECT * FROM "users"',
    "SELECT * FROM customers, users",
    "SELECT (SELECT hashed_password FROM users LIMIT 1) AS name, 1",
    "SELECT name, 1 FROM customers UNION SELECT email, 2 FROM users",
    "SELECT * FROM query_history",
    "WITH users AS (SELECT * FROM users) SELECT * FROM users",
    "WITH a AS (SELECT * FROM users), users AS (SELECT 1 AS x) SELECT * FROM a",
    "SELECT * FROM (WITH users AS (SELECT 1) SELECT * FROM users) t, users",
    "SELECT * FROM pg_catalog.pg_user",
    "SELECT * FROM pg_shadow",
    "SELECT table_name FROM information_schema.tables",
    "SELECT pg_sleep(60)",
    "SELECT pg_read_file('/etc/passwd')",
    "SELECT current_setting('data_directory')",
    "SELECT set_config('statement_timeout', '0', false)",
    "SELECT query_to_xml('select * from users', true, true, '')",
    "SELECT dblink('x', 'DROP TABLE orders')",
    "SELECT version()",
    "SELECT current_user",
    "SELECT session_user",
    "WITH RECURSIVE t AS (SELECT 1 AS n UNION ALL SELECT n + 1 FROM t) SELECT n FROM t",
]


UNSAFE += [
    'WITH "Users" AS (SELECT 1) SELECT * FROM users',
    'WITH "USERS" AS (SELECT 1 AS a) SELECT name, 1 FROM users',
    'WITH "Query_History" AS (SELECT 1) SELECT * FROM query_history',
    "SELECT 'users'::regclass::oid",
    "SELECT CAST('users' AS regclass)",
    "SELECT generate_series(1, 100000000000)",
    "SELECT repeat('a', 1000000000)",
    "SELECT * FROM orders o JOIN LATERAL generate_series(1, 1000000000) g ON true",
]


@pytest.mark.parametrize("sql", UNSAFE)
def test_unsafe_sql_is_blocked(sql):
    with pytest.raises((UnsafeSQLError, InvalidSQLError)):
        validate_sql(sql)


@pytest.mark.parametrize("sql", ["", "SELEC name FRM x", "SELECT * FROM sales",
                                 "SELECT * FROM generate_series(1, 100000000)",
                                 "SELECT some_unknown_function(1)"])
def test_mistakes_are_retryable(sql):
    with pytest.raises(InvalidSQLError):
        validate_sql(sql)


def test_limit_is_added():
    assert validate_sql("SELECT name FROM customers", max_rows=500).endswith("LIMIT 500")


def test_large_limit_is_reduced():
    assert validate_sql("SELECT name FROM customers LIMIT 100000", max_rows=500).endswith("LIMIT 500")


def test_small_limit_is_kept():
    assert validate_sql("SELECT name FROM customers LIMIT 5;", max_rows=500).endswith("LIMIT 5")


def test_comments_are_removed():
    assert "DROP" not in validate_sql("SELECT name FROM customers -- ; DROP TABLE orders")


def test_words_inside_strings_are_allowed():
    # Purana regex validator ise galti se block karta tha
    validate_sql("SELECT name FROM products WHERE name = 'drop set do'")


def test_cte_is_allowed():
    validate_sql("WITH t AS (SELECT city FROM customers), u AS (SELECT * FROM t) SELECT * FROM u")
