import json
from db.connection import get_db


# --- Sources ---

def get_all_sources():
    with get_db() as conn:
        return conn.execute("SELECT * FROM sources ORDER BY name").fetchall()


def get_source_article_counts():
    with get_db() as conn:
        rows = conn.execute(
            "SELECT source_id, COUNT(*) as c FROM articles GROUP BY source_id"
        ).fetchall()
        return {row['source_id']: row['c'] for row in rows}


def get_enabled_sources():
    with get_db() as conn:
        return conn.execute("SELECT * FROM sources WHERE enabled = 1 ORDER BY name").fetchall()


def get_source(source_id):
    with get_db() as conn:
        return conn.execute("SELECT * FROM sources WHERE id = ?", (source_id,)).fetchone()


def insert_source(name, source_type, url, config_json="{}"):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO sources (name, type, url, config_json) VALUES (?, ?, ?, ?)",
            (name, source_type, url, config_json)
        )


def update_source(source_id, name, source_type, url, config_json, enabled):
    with get_db() as conn:
        conn.execute(
            """UPDATE sources SET name=?, type=?, url=?, config_json=?, enabled=?,
               updated_at=datetime('now') WHERE id=?""",
            (name, source_type, url, config_json, enabled, source_id)
        )


def delete_source(source_id):
    with get_db() as conn:
        conn.execute("DELETE FROM sources WHERE id = ?", (source_id,))


def source_exists(url):
    with get_db() as conn:
        row = conn.execute("SELECT 1 FROM sources WHERE url = ?", (url,)).fetchone()
        return row is not None


def upsert_source(name, source_type, url, config_json="{}"):
    with get_db() as conn:
        existing = conn.execute("SELECT id FROM sources WHERE url = ?", (url,)).fetchone()
        if existing:
            conn.execute(
                "UPDATE sources SET name=?, type=?, config_json=?, updated_at=datetime('now') WHERE url=?",
                (name, source_type, config_json, url)
            )
        else:
            conn.execute(
                "INSERT INTO sources (name, type, url, config_json) VALUES (?, ?, ?, ?)",
                (name, source_type, url, config_json)
            )


# --- Articles ---


def article_url_exists(url):
    with get_db() as conn:
        row = conn.execute("SELECT 1 FROM articles WHERE url = ?", (url,)).fetchone()
        return row is not None

def get_articles(offset=0, limit=20, source_id=None, unread_only=False, read_only=False, bookmarked_only=False, mode='top'):
    """
    mode='top': 各ソースから24時間以内のスコア最高未読1件（デフォルト）
    mode='all': 従来の全記事表示
    """
    if mode == 'top':
        return _get_top_articles(offset, limit, source_id, unread_only, bookmarked_only)
    return _get_all_articles(offset, limit, source_id, unread_only, read_only, bookmarked_only)


def _get_top_articles(offset, limit, source_id, unread_only, bookmarked_only):
    # 24時間以内の未読記事を重要度スコア順に表示
    query = """
        SELECT a.*, s.name as source_name
        FROM articles a
        JOIN sources s ON a.source_id = s.id
        WHERE a.collected_at >= datetime('now', '-24 hours')
          AND a.is_read = 0
          AND a.engagement_score > 0
    """
    conditions = []
    params = []

    if source_id:
        conditions.append("a.source_id = ?")
        params.append(source_id)
    if bookmarked_only:
        conditions.append("a.is_bookmarked = 1")

    if conditions:
        query += " AND " + " AND ".join(conditions)

    query += " ORDER BY a.engagement_score DESC, a.collected_at DESC LIMIT ? OFFSET ?"
    params.extend([limit + 1, offset])

    with get_db() as conn:
        rows = conn.execute(query, params).fetchall()

    has_more = len(rows) > limit
    articles = [dict(r) for r in rows[:limit]]
    return articles, has_more


def _get_all_articles(offset, limit, source_id, unread_only, read_only, bookmarked_only):
    query = "SELECT a.*, s.name as source_name FROM articles a JOIN sources s ON a.source_id = s.id"
    conditions = []
    params = []

    if source_id:
        conditions.append("a.source_id = ?")
        params.append(source_id)
    if unread_only:
        conditions.append("a.is_read = 0")
    if read_only:
        conditions.append("a.is_read = 1")
    if bookmarked_only:
        conditions.append("a.is_bookmarked = 1")

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    if read_only:
        query += " ORDER BY a.read_at DESC LIMIT ? OFFSET ?"
    else:
        query += " ORDER BY a.collected_at DESC LIMIT ? OFFSET ?"
    params.extend([limit + 1, offset])

    with get_db() as conn:
        rows = conn.execute(query, params).fetchall()

    has_more = len(rows) > limit
    articles = [dict(r) for r in rows[:limit]]
    return articles, has_more


def get_unread_count():
    with get_db() as conn:
        row = conn.execute(
            """SELECT COUNT(*) as c FROM articles
               WHERE collected_at >= datetime('now', '-24 hours')
                 AND is_read = 0 AND engagement_score > 0"""
        ).fetchone()
        return row['c']


def get_article(article_id):
    with get_db() as conn:
        return conn.execute(
            "SELECT a.*, s.name as source_name FROM articles a JOIN sources s ON a.source_id = s.id WHERE a.id = ?",
            (article_id,)
        ).fetchone()


def insert_article(source_id, url, title, content=None, author=None, image_url=None, published_at=None, engagement_rank=0, engagement_score=0):
    with get_db() as conn:
        conn.execute(
            """INSERT OR IGNORE INTO articles (source_id, url, title, content, author, image_url, published_at, engagement_rank, engagement_score)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (source_id, url, title, content, author, image_url, published_at, engagement_rank, engagement_score)
        )


def update_article(article_id, **kwargs):
    allowed = {'is_read', 'is_bookmarked'}
    fields = {k: v for k, v in kwargs.items() if k in allowed}
    if not fields:
        return
    set_clause = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [article_id]
    with get_db() as conn:
        conn.execute(f"UPDATE articles SET {set_clause} WHERE id = ?", values)


def mark_articles_read(ids):
    if not ids:
        return
    with get_db() as conn:
        for i, aid in enumerate(ids):
            conn.execute(
                "UPDATE articles SET is_read = 1, read_at = datetime('now', ?) WHERE id = ?",
                (f'+{i} seconds', aid)
            )


def get_read_count():
    with get_db() as conn:
        row = conn.execute("SELECT COUNT(*) as c FROM articles WHERE is_read = 1").fetchone()
        return row['c']


def get_untranslated_articles(limit=20):
    with get_db() as conn:
        return conn.execute(
            """SELECT id, title, content FROM articles
               WHERE summary IS NULL
                 AND content IS NOT NULL AND content != ''
               ORDER BY collected_at DESC LIMIT ?""",
            (limit,)
        ).fetchall()


def update_article_summary_and_title(article_id, summary, title_ja, engagement_score=0):
    with get_db() as conn:
        conn.execute(
            "UPDATE articles SET summary = ?, title_ja = ?, engagement_score = ? WHERE id = ?",
            (summary, title_ja, engagement_score, article_id)
        )
