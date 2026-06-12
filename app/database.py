import pyodbc
from app.config import settings


def get_connection():
    conn_str = (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={settings.db_server};"
        f"DATABASE={settings.db_name};"
        f"UID={settings.db_user};"
        f"PWD={settings.db_password};"
        f"TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str)


def query(sql: str, params: tuple = ()) -> list[dict]:
    """Run a SELECT query — returns list of dicts."""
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
    """Run INSERT / UPDATE / DELETE — returns rows affected."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        conn.commit()
        return cursor.rowcount
    finally:
        conn.close()


def test_connection() -> bool:
    """Check DB is reachable. Returns True / False."""
    try:
        conn = get_connection()
        conn.close()
        return True
    except Exception:
        return False
