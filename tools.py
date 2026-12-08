import sqlite3
import logging
from pathlib import Path
from contextlib import closing

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

from database import DB_PATH


# Store execution logs independently of the working directory.
LOG_DIR = Path(__file__).resolve().parent / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    filename=LOG_DIR / "agent.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    encoding="utf-8"
)

logger = logging.getLogger(__name__)


def get_database_schema() -> str:
    """Return the current database schema, including tables and columns."""

    logger.info("Tool called: get_database_schema")

    # Retrieve the current schema dynamically instead of hardcoding it.
    with closing(sqlite3.connect(
        f"{DB_PATH.as_uri()}?mode=ro",
        uri=True
    )) as conn:

        tables = conn.execute("""
            SELECT sql
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """).fetchall()

        logger.info("Schema retrieved: %s tables", len(tables))

        return "\n\n".join(table[0] for table in tables)


def validate_sql(query: str) -> None:
    # Parse SQL structurally instead of relying on keyword matching.
    try:
        statements = sqlglot.parse(query, read="sqlite")
    except ParseError as error:
        raise ValueError("Invalid SQL syntax.") from error

    # Prevent multiple SQL statements in a single request.
    if len(statements) != 1:
        raise ValueError("Only one SQL statement is allowed.")

    statement = statements[0]

    # Allow read-only SELECT queries instead of blocking individual commands.
    if not isinstance(statement, exp.Select):
        raise ValueError("Only SELECT queries are allowed.")

    forbidden = (
        exp.Delete,
        exp.Update,
        exp.Insert,
        exp.Drop,
        exp.Alter,
        exp.Create,
        exp.Command,
        exp.Into
    )

    if any(isinstance(node, forbidden) for node in statement.walk()):
        raise ValueError("Database modifications are not allowed.")


def authorize_sql(action, arg1, arg2, database, source):
    # SQLite independently enforces read-only operations.
    if action in (
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_RECURSIVE
    ):
        return sqlite3.SQLITE_OK

    if action == sqlite3.SQLITE_FUNCTION:
        if (arg2 or "").lower() == "load_extension":
            return sqlite3.SQLITE_DENY

        return sqlite3.SQLITE_OK

    return sqlite3.SQLITE_DENY


def execute_sql(query: str) -> dict:
    """Validate and execute a read-only SQL query."""

    logger.info("Tool called: execute_sql")
    logger.info("Generated SQL: %r", query)

    # Record validation outcomes before any database execution.
    try:
        validate_sql(query)
        logger.info("SQL validation: PASSED")

    except ValueError as error:
        logger.warning("SQL validation: REJECTED | %s", error)

        return {
            "status": "rejected",
            "error": str(error)
        }

    try:
        # Defense in depth: validation and database-level restrictions.
        with closing(sqlite3.connect(
            f"{DB_PATH.as_uri()}?mode=ro",
            uri=True
        )) as conn:

            conn.execute("PRAGMA query_only = ON")
            conn.set_authorizer(authorize_sql)
            conn.row_factory = sqlite3.Row

            cursor = conn.execute(query)

            # Limit the amount of data returned to the LLM.
            rows = cursor.fetchmany(501)

            result = {
                "status": "success",
                "rows": [dict(row) for row in rows[:500]],
                "truncated": len(rows) > 500
            }

            # Log execution metadata without exposing individual records.
            logger.info(
                "SQL execution: SUCCESS | Rows: %s | Truncated: %s",
                len(result["rows"]),
                result["truncated"]
            )

            return result

    except sqlite3.Error as error:
        logger.error("SQL execution: FAILED | %s", error)

        return {
            "status": "error",
            "error": str(error)
        }