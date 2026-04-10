#!/usr/bin/env python3
import sys
import os
import json
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from db.queries import get_enabled_sources, insert_article
from collectors import get_collector

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger('collect')


def main():
    sources = get_enabled_sources()
    if not sources:
        logger.info("No enabled sources found.")
        return

    total = 0
    for source in sources:
        try:
            config = json.loads(source['config_json'] or '{}')
            collector = get_collector(source['type'], source['id'], source['url'], config)
            articles = collector.collect()
            count = 0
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
                count += 1
            total += count
            logger.info(f"  {source['name']}: {count} articles")
        except Exception as e:
            logger.error(f"Failed to collect from {source['name']}: {e}")
            continue

    logger.info(f"Done. {total} articles collected.")


if __name__ == '__main__':
    main()
