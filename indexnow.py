#!/usr/bin/env python3
"""Повідомляє Bing та інші пошуковики (IndexNow) про нові сторінки: python3 indexnow.py [--all]
Ключ відкритий: він лежить на сайті файлом <ключ>.txt і лише підтверджує, що сторінки наші."""
import json
import re
import sys
import urllib.request
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).parent
KEY = next(p.stem for p in ROOT.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", p.stem))
since = (date.today() - timedelta(days=8)).isoformat()
rows = re.findall(r"<loc>([^<]+)</loc>(?:<lastmod>([^<]*)</lastmod>)?", (ROOT / "sitemap.xml").read_text(encoding="utf-8"))
urls = [u for u, d in rows if "--all" in sys.argv or not d or d >= since]
req = urllib.request.Request("https://api.indexnow.org/indexnow", method="POST", headers={"Content-Type": "application/json; charset=utf-8"},
                             data=json.dumps({"host": "guildia.od.ua", "key": KEY, "keyLocation": f"https://guildia.od.ua/{KEY}.txt", "urlList": urls}).encode())
with urllib.request.urlopen(req, timeout=30) as r:
    print("IndexNow", r.status, "сторінок:", len(urls))
