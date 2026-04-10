#!/usr/bin/env python3
import sys
import os
import json
import re
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env'))

import yaml
import anthropic
from db.queries import get_untranslated_articles, update_article_summary_and_title

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger('summarize')


def load_settings():
    config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config', 'settings.yaml')
    with open(config_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def build_prompt(articles, max_content_length):
    parts = []
    for i, article in enumerate(articles, 1):
        content = (article['content'] or '')[:max_content_length]
        parts.append(f"Article {i}: {article['title']}\n{content}")
    articles_text = "\n\n".join(parts)
    return f"""以下の各記事について処理してください:

■ ルール:
- スポーツニュース（サッカー、野球、バスケ、格闘技、eスポーツ等）は score を 0 にする
- 広告・宣伝・セール告知は score を 0 にする

■ 各記事について:
1. タイトルを日本語に翻訳（既に日本語の場合はそのまま）
2. 記事の要点を日本語で3行の箇条書きにまとめる（各行は短く簡潔に、「・」で始める）
3. 重要度スコアを1-100で評価（全記事を相対的に比較、スポーツ/広告は0）

重要度の基準:
- 0: スポーツ、広告、宣伝、求人（表示しない）
- 1-20: 定型的・ニッチ（プレスリリース、人事、学会案内）
- 21-40: 業界向け（特定分野の関係者のみ関心）
- 41-60: 一般的ニュース（幅広い関心だが影響は限定的）
- 61-80: 注目ニュース（多くの人に影響、話題性が高い）
- 81-100: 重大ニュース（社会全体に影響、歴史的意義）

以下のJSON配列のみを返してください。他のテキストは不要です。
[
  {{"title_ja": "日本語タイトル", "summary": "・要点1\n・要点2\n・要点3", "score": 65}},
  ...
]

{articles_text}"""


def main():
    settings = load_settings()
    summarization = settings.get('summarization', {})
    if not summarization.get('enabled', True):
        logger.info("Summarization disabled.")
        return

    model = summarization.get('model', 'claude-haiku-4-5-20251001')
    batch_size = summarization.get('batch_size', 20)
    max_content_length = summarization.get('max_content_length', 500)

    articles = get_untranslated_articles(limit=batch_size)
    if not articles:
        logger.info("No articles to process.")
        return

    articles = [dict(a) for a in articles]
    logger.info(f"Processing {len(articles)} articles with {model}...")

    client = anthropic.Anthropic()
    prompt = build_prompt(articles, max_content_length)

    response = client.messages.create(
        model=model,
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )

    response_text = response.content[0].text.strip()
    if response_text.startswith('['):
        results = json.loads(response_text)
    else:
        match = re.search(r'\[.*\]', response_text, re.DOTALL)
        if match:
            results = json.loads(match.group())
        else:
            logger.error(f"Could not parse response: {response_text[:200]}")
            return

    for article, result in zip(articles, results):
        title_ja = result.get('title_ja', article['title'])
        summary = result.get('summary', '')
        score = result.get('score', 0)
        try:
            score = int(score)
        except (ValueError, TypeError):
            score = 0
        update_article_summary_and_title(article['id'], summary, title_ja, score)
        logger.info(f"  [{score}] {title_ja[:50]}")

    logger.info(f"Complete. {len(results)} articles processed.")


if __name__ == '__main__':
    main()
