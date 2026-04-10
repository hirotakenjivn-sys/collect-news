#!/usr/bin/env python3
import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import yaml
from db.connection import init_db
from db.queries import upsert_source


def seed_sources():
    config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config', 'feeds.yaml')
    with open(config_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)

    for source in data.get('sources', []):
        upsert_source(
            name=source['name'],
            source_type=source['type'],
            url=source['url'],
            config_json=json.dumps(source.get('config', {}), ensure_ascii=False),
        )
        print(f"  {source['name']}")


if __name__ == '__main__':
    os.makedirs(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data'), exist_ok=True)
    print("Initializing database...")
    init_db()
    print("Database initialized.")
    print("Syncing sources from feeds.yaml...")
    seed_sources()
    print("Done.")
