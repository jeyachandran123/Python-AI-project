"""
Database access layer.

Two backends are supported, controlled by settings.db_type:

- "sqlite" (default): uses the bundled sample database at
  sample_db/sample.db. This requires no setup and lets the whole
  API run out-of-the-box for local development, demos, and tests.

- "mssql": connects to a real SQL Server instance using the
  DB_SERVER / DB_NAME / DB_USER / DB_PASSWORD settings.

All feature routes call query()/execute() and get back the same
list[dict] / int shapes regardless of backend, so switching from the
sample DB to a production MSSQL instance requires no route changes —
only a .env update (DB_TYPE=mssql plus credentials).

Note: the sample SQLite schema uses "?" placeholders and a column/table
layout that mirrors the MSSQL TODOs in the route files (Products,
Inventory, Orders, OrderItems, Customers, PurchaseOrders, FormPatterns).
A handful of SQL Server-only functions (TOP, GETDATE, DATEDIFF, DATEADD,
ISNULL, MONTH, YEAR) are translated automatically for SQLite so the
existing queries work unchanged against the sample data.
"""

from __future__ import annotations

import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import TYPE_CHECKING, Any

from fastapi.concurrency import run_in_threadpool

from app.config import settings
from app.logging_config import logger
from app.shared.exceptions import DatabaseException

if TYPE_CHECKING:
    import pyodbc


# ── SQLite helpers ──────────────────────────────────────────────
def _sqlite_path() -> str:
    path = settings.sqlite_path
    if not os.path.isabs(path):
        # Resolve relative to the project root (repo root)
        root = Path(__file__).resolve().parent.parent
        path = str(root / path)
    return path


def _translate_sql_for_sqlite(sql: str, params: tuple) -> tuple[str, tuple]:
    """Translate a handful of SQL Server-isms to SQLite equivalents.

    This keeps the feature routes (written for MSSQL) working unchanged
    against the bundled sample SQLite database.
    """
    translated = sql
    limit_param: int | None = None

    if "TOP" in translated.upper():
        m = re.search(r"TOP\s*\(\s*\?\s*\)", translated, re.IGNORECASE)
        if m:
            # TOP (?) -> consumes the first positional param as the limit
            translated = re.sub(
                r"TOP\s*\(\s*\?\s*\)\s*", "", translated, flags=re.IGNORECASE
            )
            if params:
                limit_param = int(params[0])
                params = params[1:]
        else:
            m2 = re.search(r"TOP\s+(\d+)\s*", translated, re.IGNORECASE)
            if m2:
                limit_param = int(m2.group(1))
                translated = re.sub(
                    r"TOP\s+\d+\s*", "", translated, flags=re.IGNORECASE
                )

    # GETDATE() -> CURRENT_TIMESTAMP
    translated = re.sub(
        r"GETDATE\s*\(\s*\)", "CURRENT_TIMESTAMP", translated, flags=re.IGNORECASE
    )

    # ISNULL(a, b) -> COALESCE(a, b)
    translated = re.sub(r"ISNULL\s*\(", "COALESCE(", translated, flags=re.IGNORECASE)

    # DATEDIFF(unit, a, b) -> CAST(julianday(b) - julianday(a) AS INTEGER)
    def _datediff(m: re.Match) -> str:
        start, end = m.group(2).strip(), m.group(3).strip()
        end = end.replace("CURRENT_TIMESTAMP", "'now'")
        start = start.replace("CURRENT_TIMESTAMP", "'now'")
        return f"CAST(julianday({end}) - julianday({start}) AS INTEGER)"

    translated = re.sub(
        r"DATEDIFF\s*\(\s*(\w+)\s*,\s*([^,]+),\s*([^)]+)\)",
        _datediff,
        translated,
        flags=re.IGNORECASE,
    )

    # DATEADD(unit, -n, GETDATE()) -> date('now', '-n months')
    # The amount may be a literal (-6) or a "?" placeholder bound to an
    # int param (e.g. DATEADD(month, -?, GETDATE())) — in the latter case
    # the placeholder is resolved using its positional index among all
    # remaining "?" marks and inlined directly, since SQLite date()
    # modifiers must be string literals, not bind parameters. The
    # consumed param is then removed from `params`.
    consumed_param_indices: list[int] = []

    def _dateadd(m: re.Match) -> str:
        unit, amount = m.group(1).strip(), m.group(2).strip()
        unit_map = {"month": "months", "day": "days", "year": "years"}
        sqlite_unit = unit_map.get(unit.lower(), "days")

        if "?" in amount:
            sign = "-" if amount.lstrip().startswith("-") else "+"
            # Position of this "?" among all "?" placeholders that appear
            # before it in the (current) translated string.
            preceding_text = translated[: m.start()]
            placeholder_index = preceding_text.count("?")
            value = int(params[placeholder_index])
            consumed_param_indices.append(placeholder_index)
            amount = f"{sign}{abs(value)}"
        else:
            amount = amount.lstrip("+")

        return f"date('now', '{amount} {sqlite_unit}')"

    translated = re.sub(
        r"DATEADD\s*\(\s*(\w+)\s*,\s*([^,]+),\s*([^)]+)\)",
        _dateadd,
        translated,
        flags=re.IGNORECASE,
    )

    if consumed_param_indices:
        params = tuple(
            p for i, p in enumerate(params) if i not in consumed_param_indices
        )

    # MONTH(x) -> CAST(strftime('%m', x) AS INTEGER)
    translated = re.sub(
        r"\bMONTH\s*\(\s*([^)]+)\)",
        r"CAST(strftime('%m', \1) AS INTEGER)",
        translated,
        flags=re.IGNORECASE,
    )
    # YEAR(x) -> CAST(strftime('%Y', x) AS INTEGER)
    translated = re.sub(
        r"\bYEAR\s*\(\s*([^)]+)\)",
        r"CAST(strftime('%Y', \1) AS INTEGER)",
        translated,
        flags=re.IGNORECASE,
    )

    if limit_param is not None:
        translated = translated.rstrip().rstrip(";")
        translated += f" LIMIT {limit_param}"

    return translated, params


def _sqlite_query(sql: str, params: tuple) -> list[dict[str, Any]]:
    sql, params = _translate_sql_for_sqlite(sql, params)
    with closing(
        sqlite3.connect(
            _sqlite_path(), timeout=float(settings.db_connect_timeout_seconds)
        )
    ) as conn:
        conn.row_factory = sqlite3.Row
        with closing(conn.cursor()) as cursor:
            cursor.execute(sql, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]


def _sqlite_execute(sql: str, params: tuple) -> int:
    sql, params = _translate_sql_for_sqlite(sql, params)
    with (
        closing(
            sqlite3.connect(
                _sqlite_path(), timeout=float(settings.db_connect_timeout_seconds)
            )
        ) as conn,
        closing(conn.cursor()) as cursor,
    ):
        try:
            cursor.execute(sql, params)
            conn.commit()
            return cursor.rowcount
        except Exception:
            conn.rollback()
            raise


# ── MSSQL helpers ────────────────────────────────────────────────
def get_connection() -> pyodbc.Connection:
    """Open a connection to the configured MSSQL database."""
    import pyodbc

    conn_str = (
        f"DRIVER={{{settings.db_driver}}};"
        f"SERVER={settings.db_server};"
        f"DATABASE={settings.db_name};"
        f"UID={settings.db_user};"
        f"PWD={settings.db_password.get_secret_value()};"
        f"Encrypt={'yes' if settings.db_encrypt else 'no'};"
        "TrustServerCertificate="
        f"{'yes' if settings.db_trust_server_certificate else 'no'};"
    )
    return pyodbc.connect(conn_str, timeout=settings.db_connect_timeout_seconds)


def _mssql_query(sql: str, params: tuple) -> list[dict[str, Any]]:
    with closing(get_connection()) as conn, closing(conn.cursor()) as cursor:
        cursor.execute(sql, params)
        columns = [col[0] for col in cursor.description]
        rows = cursor.fetchall()
        return [dict(zip(columns, row, strict=False)) for row in rows]


def _mssql_execute(sql: str, params: tuple) -> int:
    with closing(get_connection()) as conn, closing(conn.cursor()) as cursor:
        try:
            cursor.execute(sql, params)
            conn.commit()
            return int(cursor.rowcount)
        except Exception:
            conn.rollback()
            raise


# ── Public API (backend-agnostic) ──────────────────────────────
def build_in_clause(values: list[Any]) -> tuple[str, tuple]:
    """Build a parameterized "(?, ?, ...)" fragment for a SQL IN clause.

    Returns the placeholder fragment (including parentheses) and the
    values as a tuple, ready to be appended to a query's param tuple:

        placeholders, in_params = build_in_clause(product_ids)
        rows = query(
            f"SELECT * FROM Products WHERE ID IN {placeholders}",
            in_params,
        )

    This is centralized here (rather than each route building its own
    f"{','.join('?' * len(x))}" fragment inline) so the one place in the
    codebase that interpolates into a SQL string is reviewed, tested,
    and documented once. Only the *placeholder characters* ("?, ?, ...")
    are interpolated — every value is still passed through the
    parameterized `params` tuple to query()/execute(), so this does not
    introduce a SQL injection vector regardless of what `values` contains.

    Raises ValueError if `values` is empty, since `IN ()` is invalid SQL
    in both SQLite and MSSQL — callers should check for an empty list
    before calling this and skip the query/filter entirely.
    """
    if not values:
        raise ValueError("build_in_clause() requires at least one value")

    placeholders = "(" + ",".join(["?"] * len(values)) + ")"
    return placeholders, tuple(values)


def query(sql: str, params: tuple = ()) -> list[dict[str, Any]]:
    """Run a SELECT query — returns a list of dicts, regardless of backend."""
    try:
        if settings.db_type == "sqlite":
            return _sqlite_query(sql, params)
        return _mssql_query(sql, params)
    except Exception as exc:
        logger.bind(event="database_query_failed", db_type=settings.db_type).exception(
            "Database query failed"
        )
        raise DatabaseException() from exc


def execute(sql: str, params: tuple = ()) -> int:
    """Run INSERT / UPDATE / DELETE — returns rows affected."""
    try:
        if settings.db_type == "sqlite":
            return _sqlite_execute(sql, params)
        return _mssql_execute(sql, params)
    except Exception as exc:
        logger.bind(
            event="database_execute_failed", db_type=settings.db_type
        ).exception("Database execute failed")
        raise DatabaseException() from exc


async def query_async(sql: str, params: tuple = ()) -> list[dict[str, Any]]:
    """Run a synchronous database query without blocking FastAPI's event loop."""
    return await run_in_threadpool(query, sql, params)


async def execute_async(sql: str, params: tuple = ()) -> int:
    """Run a synchronous database write without blocking FastAPI's event loop."""
    return await run_in_threadpool(execute, sql, params)


def test_connection() -> bool:
    """Check the configured database backend is reachable."""
    try:
        if settings.db_type == "sqlite":
            with closing(
                sqlite3.connect(
                    _sqlite_path(),
                    timeout=float(settings.db_connect_timeout_seconds),
                )
            ) as conn:
                conn.execute("SELECT 1")
            return True
        with closing(get_connection()):
            pass
        return True
    except Exception:
        logger.bind(
            event="database_healthcheck_failed", db_type=settings.db_type
        ).warning("Database connection check failed")
        return False


async def test_connection_async() -> bool:
    """Check database readiness without blocking FastAPI's event loop."""
    return await run_in_threadpool(test_connection)
