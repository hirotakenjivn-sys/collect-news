import sqlite3
import os
from contextlib import contextmanager

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'news.db')


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def get_db():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    with open(schema_path, 'r', encoding='utf-8') as f:
        schema = f.read()
    with get_db() as conn:
        conn.executescript(schema)
        _migrate(conn)


def _migrate(conn):
    columns = [row[1] for row in conn.execute("PRAGMA table_info(articles)").fetchall()]
    if 'title_ja' not in columns:
        conn.execute("ALTER TABLE articles ADD COLUMN title_ja TEXT")
        conn.commit()
    if 'engagement_rank' not in columns:
        conn.execute("ALTER TABLE articles ADD COLUMN engagement_rank INTEGER DEFAULT 0")
        conn.commit()
    if 'engagement_score' not in columns:
        conn.execute("ALTER TABLE articles ADD COLUMN engagement_score INTEGER DEFAULT 0")
        conn.commit()
    if 'read_at' not in columns:
        conn.execute("ALTER TABLE articles ADD COLUMN read_at TEXT")
        conn.commit()
