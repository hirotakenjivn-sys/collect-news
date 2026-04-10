import json
from flask import Blueprint, request, jsonify, render_template
from db.queries import (
    get_articles, get_article, update_article,
    get_all_sources, get_source, insert_source, update_source, delete_source,
    get_enabled_sources, insert_article,
)
from collectors import get_collector

bp = Blueprint('main', __name__)


# --- Pages ---

@bp.route('/')
def index():
    return render_template('index.html')


@bp.route('/manage')
def manage():
    return render_template('manage.html')


# --- Articles API ---

@bp.route('/api/articles')
def api_articles():
    offset = request.args.get('offset', 0, type=int)
    limit = request.args.get('limit', 20, type=int)
    source_id = request.args.get('source_id', None, type=int)
    unread_only = request.args.get('unread_only', 0, type=int)
    read_only = request.args.get('read_only', 0, type=int)
    bookmarked_only = request.args.get('bookmarked_only', 0, type=int)
    mode = request.args.get('mode', 'top')

    articles, has_more = get_articles(
        offset=offset, limit=limit,
        source_id=source_id,
        unread_only=bool(unread_only),
        read_only=bool(read_only),
        bookmarked_only=bool(bookmarked_only),
        mode=mode,
    )
    return jsonify({'articles': articles, 'has_more': has_more})


@bp.route('/api/articles/<int:article_id>', methods=['PATCH'])
def api_update_article(article_id):
    data = request.get_json()
    update_article(article_id, **data)
    return jsonify({'ok': True})


@bp.route('/api/articles/unread-count')
def api_unread_count():
    from db.queries import get_unread_count
    count = get_unread_count()
    return jsonify({'count': count})


@bp.route('/api/articles/read-count')
def api_read_count():
    from db.queries import get_read_count
    count = get_read_count()
    return jsonify({'count': count})


@bp.route('/api/articles/mark-read', methods=['POST'])
def api_mark_read_batch():
    data = request.get_json()
    ids = data.get('ids', [])
    if ids:
        from db.queries import mark_articles_read
        mark_articles_read(ids)
    return jsonify({'ok': True, 'count': len(ids)})


# --- Sources API ---

@bp.route('/api/sources')
def api_sources():
    from db.queries import get_source_article_counts
    sources = get_all_sources()
    counts = get_source_article_counts()
    result = []
    for s in sources:
        d = dict(s)
        d['article_count'] = counts.get(s['id'], 0)
        result.append(d)
    return jsonify({'sources': result})


@bp.route('/api/sources', methods=['POST'])
def api_add_source():
    data = request.get_json()
    try:
        insert_source(
            name=data['name'],
            source_type=data['type'],
            url=data['url'],
            config_json=data.get('config_json', '{}'),
        )
        return jsonify({'ok': True}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 400


@bp.route('/api/sources/<int:source_id>', methods=['PUT'])
def api_update_source(source_id):
    data = request.get_json()
    update_source(
        source_id,
        name=data['name'],
        source_type=data['type'],
        url=data['url'],
        config_json=data.get('config_json', '{}'),
        enabled=data.get('enabled', 1),
    )
    return jsonify({'ok': True})


@bp.route('/api/sources/<int:source_id>', methods=['DELETE'])
def api_delete_source(source_id):
    delete_source(source_id)
    return jsonify({'ok': True})


@bp.route('/api/sources/<int:source_id>/test', methods=['POST'])
def api_test_source(source_id):
    source = get_source(source_id)
    if not source:
        return jsonify({'error': 'Source not found'}), 404
    try:
        config = json.loads(source['config_json'] or '{}')
        collector = get_collector(source['type'], source['id'], source['url'], config)
        articles = collector.collect()[:3]
        return jsonify({'articles': [
            {'url': a.url, 'title': a.title, 'content': (a.content or '')[:200]}
            for a in articles
        ]})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@bp.route('/api/collect', methods=['POST'])
def api_collect():
    sources = get_enabled_sources()
    total = 0
    errors = []
    for source in sources:
        try:
            config = json.loads(source['config_json'] or '{}')
            collector = get_collector(source['type'], source['id'], source['url'], config)
            articles = collector.collect()
            for article in articles:
                insert_article(
                    source_id=source['id'],
                    url=article.url,
                    title=article.title,
                    content=article.content,
                    author=article.author,
                    image_url=article.image_url,
                    published_at=article.published_at,
                )
            total += len(articles)
        except Exception as e:
            errors.append({'source': source['name'], 'error': str(e)})
    return jsonify({'total': total, 'errors': errors})
