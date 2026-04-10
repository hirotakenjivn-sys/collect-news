import re
import feedparser
import requests
from datetime import datetime
from collectors.base import BaseCollector, CollectedArticle


class RSSCollector(BaseCollector):
    def collect(self) -> list[CollectedArticle]:
        max_items = self.config.get('max_items', 30)

        if self.config.get('use_requests', False):
            headers = {'User-Agent': 'CollectNews/1.0'}
            resp = requests.get(self.url, headers=headers, timeout=15)
            resp.raise_for_status()
            feed = feedparser.parse(resp.text)
        else:
            feed = feedparser.parse(self.url)
        articles = []

        for entry in feed.entries[:max_items]:
            url = entry.get('link', '')
            title = entry.get('title', '')
            if not url or not title:
                continue

            content = entry.get('summary', '') or ''
            if hasattr(entry, 'content') and entry.content:
                content = entry.content[0].get('value', content)
            content = content[:1000]

            author = entry.get('author')
            image_url = self._extract_image(entry)
            published_at = self._parse_date(entry)
            engagement_score = self._extract_engagement(entry, content)

            articles.append(CollectedArticle(
                url=url,
                title=title,
                content=content,
                author=author,
                image_url=image_url,
                published_at=published_at,
                engagement_score=engagement_score,
            ))

        # Sort by engagement score descending (highest first)
        articles.sort(key=lambda a: a.engagement_score, reverse=True)

        self.logger.info(f"Collected {len(articles)} articles from {self.url}")
        return articles

    def _extract_engagement(self, entry, content):
        score = 0

        # HN (hnrss.org): "Points: 312" and "# Comments: 207" in summary
        points_match = re.search(r'Points:\s*(\d+)', content)
        comments_match = re.search(r'# Comments:\s*(\d+)', content)
        if points_match:
            score += int(points_match.group(1))
        if comments_match:
            score += int(comments_match.group(1))

        # Reddit: upvote ratio and score sometimes in entry
        if hasattr(entry, 'score'):
            try:
                score = int(entry.score)
            except (ValueError, TypeError):
                pass

        return score

    def _extract_image(self, entry):
        if hasattr(entry, 'media_content') and entry.media_content:
            return entry.media_content[0].get('url')
        if hasattr(entry, 'media_thumbnail') and entry.media_thumbnail:
            return entry.media_thumbnail[0].get('url')
        if hasattr(entry, 'enclosures') and entry.enclosures:
            for enc in entry.enclosures:
                if enc.get('type', '').startswith('image/'):
                    return enc.get('href')
        return None

    def _parse_date(self, entry):
        if hasattr(entry, 'published_parsed') and entry.published_parsed:
            try:
                return datetime(*entry.published_parsed[:6]).isoformat()
            except Exception:
                pass
        if hasattr(entry, 'updated_parsed') and entry.updated_parsed:
            try:
                return datetime(*entry.updated_parsed[:6]).isoformat()
            except Exception:
                pass
        return datetime.now().isoformat()
