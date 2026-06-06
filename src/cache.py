import sqlite3
import json
import time
from config import CACHE_DB_FILE, CACHE_TTL_SECONDS


def _get_connection():
    conn = sqlite3.connect(CACHE_DB_FILE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS profile_cache (
            username TEXT PRIMARY KEY,
            data TEXT,
            fetched_at REAL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS connections_cache (
            username TEXT PRIMARY KEY,
            data TEXT,
            fetched_at REAL
        )
    """)
    conn.commit()
    return conn


def get_cached_profile(username):
    conn = _get_connection()
    row = conn.execute(
        "SELECT data, fetched_at FROM profile_cache WHERE username = ?",
        (username,)
    ).fetchone()
    conn.close()

    if row is None:
        return None

    fetched_at = row[1]
    if time.time() - fetched_at > CACHE_TTL_SECONDS:
        return None

    return json.loads(row[0])


def set_cached_profile(username, data):
    conn = _get_connection()
    conn.execute(
        "INSERT OR REPLACE INTO profile_cache (username, data, fetched_at) VALUES (?, ?, ?)",
        (username, json.dumps(data, ensure_ascii=False), time.time())
    )
    conn.commit()
    conn.close()


def get_cached_connections(username):
    conn = _get_connection()
    row = conn.execute(
        "SELECT data, fetched_at FROM connections_cache WHERE username = ?",
        (username,)
    ).fetchone()
    conn.close()

    if row is None:
        return None

    fetched_at = row[1]
    if time.time() - fetched_at > CACHE_TTL_SECONDS:
        return None

    return json.loads(row[0])


def set_cached_connections(username, data):
    conn = _get_connection()
    conn.execute(
        "INSERT OR REPLACE INTO connections_cache (username, data, fetched_at) VALUES (?, ?, ?)",
        (username, json.dumps(data, ensure_ascii=False), time.time())
    )
    conn.commit()
    conn.close()


def clear_cache():
    conn = _get_connection()
    conn.execute("DELETE FROM profile_cache")
    conn.execute("DELETE FROM connections_cache")
    conn.commit()
    conn.close()
