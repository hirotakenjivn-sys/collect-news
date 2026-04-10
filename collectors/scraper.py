import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from collectors.base import BaseCollector, CollectedArticle


class ScraperCollector(BaseCollector):
    def collect(self) -> list[CollectedArticle]:
        headers = self.config.get('headers', {})
        headers.setdefault('User-Agent', 'CollectNews/1.0')
        timeout = self.config.get('timeout', 15)

        resp = requests.get(self.url, headers=headers, timeout=timeout)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, 'html.parser')

        article_selector = self.config.get('article_selector', 'article')
        title_selector = self.config.get('title_selector', 'h2 a')
        link_selector = self.config.get('link_selector', 'h2 a')
        content_selector = self.config.get('content_selector', 'p')
        image_selector = self.config.get('image_selector', 'img')
        max_items = self.config.get('max_items', 30)

        articles = []
        for el in soup.select(article_selector)[:max_items]:
            title_el = el.select_one(title_selector)
            if not title_el:
                continue
            title = title_el.get_text(strip=True)

            link_el = el.select_one(link_selector)
            url = ''
            if link_el:
                url = link_el.get('href', '')
                url = urljoin(self.url, url)
            if not url or not title:
                continue

            content = ''
            content_el = el.select_one(content_selector)
            if content_el:
                content = content_el.get_text(strip=True)[:1000]

            image_url = None
            img_el = el.select_one(image_selector)
            if img_el:
                image_url = img_el.get('src') or img_el.get('data-src')
                if image_url:
                    image_url = urljoin(self.url, image_url)

            articles.append(CollectedArticle(
                url=url,
                title=title,
                content=content,
                image_url=image_url,
            ))

        self.logger.info(f"Scraped {len(articles)} articles from {self.url}")
        return articles
