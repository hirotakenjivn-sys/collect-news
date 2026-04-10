#!/bin/bash
set -e

echo "=== CollectNews Pi Setup ==="

# System packages
sudo apt update && sudo apt install -y python3 python3-pip python3-venv sqlite3

# App setup
APP_DIR="$HOME/collect-news"
cd "$APP_DIR"
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Initialize database
mkdir -p data
python scripts/init_db.py

# Install systemd service
sudo cp deploy/collect-news.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable collect-news
sudo systemctl start collect-news

# Cron jobs
(crontab -l 2>/dev/null; echo "*/30 * * * * cd $APP_DIR && venv/bin/python scripts/collect.py >> data/collect.log 2>&1") | crontab -
(crontab -l 2>/dev/null; echo "0 * * * * cd $APP_DIR && venv/bin/python scripts/summarize.py >> data/summarize.log 2>&1") | crontab -

echo ""
echo "=== Setup complete ==="
echo "Flask running on http://localhost:5001"
echo ""
echo "Next: Set up Cloudflare Tunnel"
echo "  cloudflared tunnel login"
echo "  cloudflared tunnel create collect-news"
echo "  cloudflared tunnel route dns collect-news <subdomain>"
echo "  cloudflared tunnel run collect-news"
