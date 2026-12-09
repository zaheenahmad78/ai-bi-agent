"""LLM ki banayi SQL ko parse karke check karta hai (sqlglot AST).

UnsafeSQLError  -> khatarnak request, turant block, retry nahi
InvalidSQLError -> galat query (syntax, unknown table), error ke saath retry
"""
import sqlglot
from sqlglot import exp

from app.services.schema_catalog import ALL_TABLES


class UnsafeSQLError(ValueError):
    pass


class InvalidSQLError(ValueError):
    pass


WRITE_NODES = tuple(
    getattr(exp, name)
    for name in ("Insert", "Update", "Delete", "Drop", "Create", "Alter", "AlterTable",
                 "TruncateTable", "Merge", "Command", "Into", "Lock", "Set", "Copy", "Grant")
    if hasattr(exp, name)
)

RESTRICTED_TABLES = {"users", "query_history"}

# sqlglot jin functions ko nahi pehchanta (Anonymous), unmein se sirf ye allowed hain
ALLOWED_ANONYMOUS_FUNCTIONS = {
    "to_char", "date_part", "age", "make_date", "to_date", "to_timestamp",
    "trunc", "initcap", "btrim", "string_agg", "percentile_cont", "mode",
}

# Server ya session ki jaankari dene wale functions
BLOCKED_FUNCTION_NODES = tuple(
    getattr(exp, name) for name in ("CurrentUser", "CurrentSchema") if hasattr(exp, name)
)
BLOCKED_NAMES = {"current_user", "session_user", "current_schema", "current_database",
                 "current_catalog", "current_role", "user", "version"}


def _name(identifier: exp.Identifier) -> str:
    return identifier.this if identifier.quoted else identifier.this.lower()


def _visible_ctes(node: exp.Expression) -> set:
    """Sirf wahi CTE naam jo is jagah par sach mein dikhte hain."""
    visible, child = set(), node
    parent = node.parent
    while parent is not None:
        if isinstance(parent, exp.With):
            # CTE ke andar se sirf usse pehle wale CTE dikhte hain
            for cte in parent.expressions:
                if cte is child:
                    break
                visible.add(cte.alias.lower())
        else:
            with_clause = parent.args.get("with")
            if with_clause is not None and with_clause is not child:
                visible.update(c.alias.lower() for c in with_clause.expressions)
        child, parent = parent, parent.parent
    return visible


HEAVY_FUNCTIONS = {"generate_series", "repeat", "lpad", "rpad", "regexp_replace", "regexp_matches"}


def _check_functions(tree: exp.Expression):
    for cast in tree.find_all(exp.Cast):
        if str(cast.args.get("to")).lower().startswith("reg"):
            raise UnsafeSQLError("Object-name casts are not allowed.")
    for node in tree.find_all(exp.Func):
        name = node.sql_name().lower()
        if not isinstance(node, exp.Anonymous) and (name in HEAVY_FUNCTIONS or "generate_series" in name):
            raise InvalidSQLError("Function 'generate_series' is not supported." if "series" in name
                                  else f"Function '{name}' is not supported.")
    for node in tree.find_all(exp.Func):
        if isinstance(node, BLOCKED_FUNCTION_NODES):
            raise UnsafeSQLError("Server information functions are not allowed.")
        if isinstance(node, exp.Anonymous):
            name = str(node.this).lower()
            if name.startswith(("pg_", "lo_", "dblink", "set_", "query_to_", "table_to_",
                                "database_to_", "schema_to_", "cursor_to_")) \
                    or name in BLOCKED_NAMES or name == "current_setting":
                raise UnsafeSQLError(f"Function '{name}' is not allowed.")
            if name not in ALLOWED_ANONYMOUS_FUNCTIONS:
                raise InvalidSQLError(f"Function '{name}' is not supported.")

    # current_user jaise keywords kabhi column ki tarah parse hote hain
    for column in tree.find_all(exp.Column):
        if not column.table and not column.this.args.get("quoted") \
                and column.name.lower() in BLOCKED_NAMES:
            raise UnsafeSQLError("Server information is not allowed.")


def _check_tables(tree: exp.Expression, allowed: set):
    # CTE ka naam kisi asli table jaisa ho toh quoting/case ke dhoke se table chhup sakta hai
    for cte in tree.find_all(exp.CTE):
        if cte.alias.lower() in allowed | RESTRICTED_TABLES | ALL_TABLES:
            raise InvalidSQLError(f"CTE name '{cte.alias}' clashes with a table name. Use another name.")
    for table in tree.find_all(exp.Table):
        identifier = table.this
        if not isinstance(identifier, exp.Identifier):
            raise InvalidSQLError("Table functions are not allowed.")

        name = _name(identifier)
        schema = table.db.lower()

        if name.startswith("pg_") or schema in ("pg_catalog", "information_schema"):
            raise UnsafeSQLError("Access to system tables is not allowed.")
        if table.catalog or schema not in ("", "public"):
            raise UnsafeSQLError("Access to other schemas is not allowed.")
        if not schema and name in _visible_ctes(table):
            continue
        if name.lower() in RESTRICTED_TABLES:
            raise UnsafeSQLError(f"Restricted table: {name}")
        if name not in allowed:
            raise InvalidSQLError(f"Unknown table: {name}")


def _enforce_limit(tree: exp.Expression, max_rows: int) -> exp.Expression:
    limit = tree.args.get("limit")
    if isinstance(limit, exp.Limit):
        value = limit.expression
        if isinstance(value, exp.Literal) and not value.is_string and int(float(value.this)) <= max_rows:
            return tree
    return tree.limit(max_rows)


def validate_sql(sql: str, allowed_tables=ALL_TABLES, max_rows: int = 500) -> str:
    """Safe SQL return karta hai. Jo check hua wahi (regenerated) SQL execute hoti hai."""
    if not sql or not sql.strip():
        raise InvalidSQLError("Empty query generated.")

    try:
        statements = [s for s in sqlglot.parse(sql, read="postgres") if s is not None]
    except Exception as e:
        raise InvalidSQLError(f"SQL could not be parsed: {str(e)[:200]}")

    # Trailing comment sqlglot mein alag Semicolon node ban sakta hai
    statements = [s for s in statements if type(s).__name__ != "Semicolon"]

    if not statements:
        raise InvalidSQLError("Empty query generated.")
    if len(statements) > 1:
        raise UnsafeSQLError("Multiple SQL statements are not allowed.")

    tree = statements[0]
    if next(tree.find_all(*WRITE_NODES), None) is not None or isinstance(tree, WRITE_NODES):
        raise UnsafeSQLError("Only read-only SELECT queries are allowed.")
    if not isinstance(tree, (exp.Select, exp.Union, exp.Intersect, exp.Except)):
        raise UnsafeSQLError("Only SELECT queries are allowed.")
    if any(w.args.get("recursive") for w in tree.find_all(exp.With)):
        raise UnsafeSQLError("Recursive queries are not allowed.")

    _check_functions(tree)
    _check_tables(tree, set(allowed_tables))

    return _enforce_limit(tree, max_rows).sql(dialect="postgres", comments=False)
