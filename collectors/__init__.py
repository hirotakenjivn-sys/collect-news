from collectors.rss import RSSCollector
from collectors.scraper import ScraperCollector
from collectors.api import APICollector

COLLECTOR_TYPES = {
    'rss': RSSCollector,
    'scraper': ScraperCollector,
    'api': APICollector,
}


def get_collector(source_type, source_id, url, config):
    cls = COLLECTOR_TYPES.get(source_type)
    if not cls:
        raise ValueError(f"Unknown source type: {source_type}")
    return cls(source_id, url, config)
