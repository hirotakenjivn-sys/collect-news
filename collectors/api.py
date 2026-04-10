import os
import re
import requests
from collectors.base import BaseCollector, CollectedArticle


class APICollector(BaseCollector):
    def collect(self) -> list[CollectedArticle]:
        method = self.config.get('method', 'GET').upper()
        headers = self.config.get('headers', {})
        params = self._resolve_env_vars(self.config.get('params', {}))
        timeout = self.config.get('timeout', 15)
        max_items = self.config.get('max_items', 30)

        resp = requests.request(method, self.url, headers=headers, params=params, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()

        items_path = self.config.get('items_path', '')
        items = self._extract_path(data, items_path)
        if not isinstance(items, list):
            self.logger.error(f"items_path '{items_path}' did not resolve to a list")
            return []

        mappings = self.config.get('mappings', {})
        articles = []
        for item in items[:max_items]:
            url = self._get_mapped(item, mappings.get('url', 'url'))
            title = self._get_mapped(item, mappings.get('title', 'title'))
            if not url or not title:
                continue

            articles.append(CollectedArticle(
                url=url,
                title=title,
                content=self._get_mapped(item, mappings.get('content', 'content'), '')[:1000],
                author=self._get_mapped(item, mappings.get('author', 'author'), ''),
                image_url=self._get_mapped(item, mappings.get('image_url', 'image_url'), None),
                published_at=self._get_mapped(item, mappings.get('published_at', 'published_at'), None),
            ))

        self.logger.info(f"API collected {len(articles)} articles from {self.url}")
        return articles

    def _extract_path(self, data, path):
        if not path:
            return data
        for key in path.split('.'):
            if isinstance(data, dict):
                data = data.get(key, {})
            else:
                return {}
        return data

    def _get_mapped(self, item, key, default=None):
        if not key:
            return default
        for part in key.split('.'):
            if isinstance(item, dict):
                item = item.get(part)
            else:
                return default
            if item is None:
                return default
        return item or default

    def _resolve_env_vars(self, params):
        resolved = {}
        for k, v in params.items():
            if isinstance(v, str) and v.startswith('${') and v.endswith('}'):
                env_name = v[2:-1]
                resolved[k] = os.environ.get(env_name, '')
            else:
                resolved[k] = v
        return resolved
