#!/usr/bin/env python3
"""毎朝4時にcronで実行: 収集 → スコアリング"""
import sys
import os
import subprocess
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger('daily')

SCRIPTS_DIR = os.path.dirname(__file__)


def run_script(name):
    path = os.path.join(SCRIPTS_DIR, name)
    logger.info(f"Running {name}...")
    result = subprocess.run(
        [sys.executable, path],
        capture_output=True, text=True, encoding='utf-8'
    )
    if result.stdout:
        for line in result.stdout.strip().split('\n'):
            logger.info(f"  {line}")
    if result.returncode != 0 and result.stderr:
        for line in result.stderr.strip().split('\n'):
            logger.error(f"  {line}")
    return result.returncode


def main():
    logger.info("=== Daily news update started ===")

    # 1. Collect articles from all sources
    run_script('collect.py')

    # 2. Summarize + score (run multiple times to process all)
    for i in range(10):
        code = run_script('summarize.py')
        if code != 0:
            break
        # Check if there are more to process
        from db.queries import get_untranslated_articles
        remaining = get_untranslated_articles(limit=1)
        if not remaining:
            break

    logger.info("=== Daily news update complete ===")


if __name__ == '__main__':
    main()
