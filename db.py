"""Small MySQL access layer. Queries use bound parameters, never interpolated input."""
from contextlib import contextmanager
import mysql.connector
from flask import current_app, g

def connection():
    if "db" not in g:
        g.db = mysql.connector.connect(**current_app.config["MYSQL"], autocommit=True, use_pure=True)
    return g.db

def close_db(_error=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()

def rows(sql, params=()):
    with connection().cursor(dictionary=True, buffered=True) as cur:
        cur.execute(sql, params)
        return cur.fetchall()

def first(sql, params=()):
    result = rows(sql, params)
    return result[0] if result else None

def write(sql, params=()):
    with connection().cursor() as cur:
        cur.execute(sql, params)
        return cur.rowcount, cur.lastrowid

@contextmanager
def transaction():
    conn = connection()
    conn.start_transaction()
    try:
        yield
    except BaseException:
        conn.rollback()
        raise
    else:
        conn.commit()
