CREATE TABLE IF NOT EXISTS sources (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    type        TEXT NOT NULL CHECK(type IN ('rss', 'scraper', 'api')),
    url         TEXT NOT NULL,
    config_json TEXT DEFAULT '{}',
    enabled     INTEGER DEFAULT 1,
    created_at  TEXT DEFAULT (datetime('now')),
    updated_at  TEXT DEFAULT (datetime('now'))
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_sources_url ON sources(url);

CREATE TABLE IF NOT EXISTS articles (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id     INTEGER NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
    url           TEXT NOT NULL,
    title         TEXT NOT NULL,
    title_ja      TEXT,
    author        TEXT,
    content       TEXT,
    summary       TEXT,
    image_url     TEXT,
    published_at  TEXT,
    collected_at  TEXT DEFAULT (datetime('now')),
    is_read       INTEGER DEFAULT 0,
    is_bookmarked INTEGER DEFAULT 0,
    engagement_rank INTEGER DEFAULT 0,
    engagement_score INTEGER DEFAULT 0,
    read_at       TEXT
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_articles_url ON articles(url);
CREATE INDEX IF NOT EXISTS idx_articles_published ON articles(published_at DESC);
CREATE INDEX IF NOT EXISTS idx_articles_source ON articles(source_id);
