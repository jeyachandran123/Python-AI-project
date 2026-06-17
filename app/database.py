from typing import Any

try:
    import pyodbc
except ImportError:  # pragma: no cover - exercised only without DB driver installed
    pyodbc = None

from app.config import settings

DBRow = dict[str, Any]


def get_connection():
    if pyodbc is None:
        raise RuntimeError("pyodbc is not installed. Run pip install -r requirements.txt.")

    missing = [
        name
        for name, value in {
            "DB_SERVER": settings.db_server,
            "DB_NAME": settings.db_name,
            "DB_USER": settings.db_user,
            "DB_PASSWORD": settings.db_password,
        }.items()
        if value is None
    ]
    if missing:
        raise RuntimeError(f"Missing database settings: {', '.join(missing)}")

    password = settings.db_password.get_secret_value()
    conn_str = (
        f"DRIVER={{{settings.db_driver}}};"
        f"SERVER={settings.db_server};"
        f"DATABASE={settings.db_name};"
        f"UID={settings.db_user};"
        f"PWD={password};"
        f"TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str)


def query(sql: str, params: tuple = ()) -> list[DBRow]:
    """Run a SELECT query and return typed row dictionaries."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        columns = [col[0] for col in cursor.description]
        rows = cursor.fetchall()
        return [dict(zip(columns, row)) for row in rows]
    finally:
        conn.close()


def execute(sql: str, params: tuple = ()) -> int:
    """Run INSERT / UPDATE / DELETE and return rows affected."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        conn.commit()
        return cursor.rowcount
    finally:
        conn.close()


def test_connection() -> bool:
    try:
        conn = get_connection()
        conn.close()
        return True
    except Exception:
        return False
