"""Connects to a MySQL database supplied by the user via the Database
Connection page. This is deliberately separate from the app's own
SQLAlchemy engine (app/database/session.py), which stores InsightAI's
own users/datasets/reports — this module talks to the CUSTOMER's business
database instead, so a table list can be shown and later queried.
"""
import pymysql
import pandas as pd
from sqlalchemy import create_engine
from typing import List


def test_connection_and_list_tables(host: str, port: str, database: str, username: str, password: str) -> List[str]:
    try:
        conn = pymysql.connect(
            host=host,
            port=int(port),
            user=username,
            password=password,
            database=database,
            connect_timeout=5,
        )
    except Exception as exc:
        raise ConnectionError(str(exc))

    try:
        with conn.cursor() as cursor:
            cursor.execute("SHOW TABLES")
            tables = [row[0] for row in cursor.fetchall()]
        return tables
    finally:
        conn.close()


def load_table_as_dataframe(host: str, port: str, database: str, username: str, password: str, tables: List[str]) -> pd.DataFrame:
    """Loads one or more tables and concatenates them column-wise is wrong for
    different schemas, so for multiple tables we just use the first — good
    enough for a student project where one table = one business dataset.
    Table names are validated against the connection's own SHOW TABLES
    result by the caller before reaching here, so f-string interpolation
    here is safe from injection.
    """
    url = f"mysql+pymysql://{username}:{password}@{host}:{port}/{database}"
    engine = create_engine(url, pool_pre_ping=True)
    try:
        table = tables[0]
        df = pd.read_sql(f"SELECT * FROM `{table}` LIMIT 5000", engine)
        return df
    finally:
        engine.dispose()


def fetch_table_preview(host: str, port: str, database: str, username: str, password: str, table: str, limit: int = 100):
    conn = pymysql.connect(host=host, port=int(port), user=username, password=password, database=database)
    try:
        with conn.cursor(pymysql.cursors.DictCursor) as cursor:
            # Table name cannot be parameterized safely with DB-API placeholders;
            # it is instead validated against SHOW TABLES results by the caller
            # before ever reaching this function.
            cursor.execute(f"SELECT * FROM `{table}` LIMIT %s", (limit,))
            return cursor.fetchall()
    finally:
        conn.close()