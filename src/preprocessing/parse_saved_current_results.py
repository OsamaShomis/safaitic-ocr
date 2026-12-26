from __future__ import annotations

import csv
import re
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup

PATH = Path('/home/ubuntu/upload/ociana.osu.edu_inscriptions_per_page_48_page_5_search_5Bscript_5D_1_1786824659701.html')
BASE = 'https://ociana.osu.edu'
soup = BeautifulSoup(PATH.read_text(encoding='utf-8', errors='ignore'), 'html.parser')
rows = []
for card in soup.select('.inscription-card'):
    h = card.select_one('h2.h3')
    link = card.select_one('a[href*="/inscriptions/"]')
    image = card.select_one('.list-image')
    if not h or not link:
        continue
    style = image.get('style', '') if image else ''
    match = re.search(r'url\(([^)]+)\)', style)
    thumb = urljoin(BASE, match.group(1).strip('"\' ')) if match else ''
    rows.append({
        'siglum': ' '.join(h.get_text(' ', strip=True).split()),
        'record_url': urljoin(BASE, link['href']),
        'thumbnail_url': thumb,
    })
out = Path('/home/ubuntu/safaitic_ocr/data/raw/ocianna_corpus/current_results_page5.csv')
out.parent.mkdir(parents=True, exist_ok=True)
with out.open('w', encoding='utf-8', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=['siglum','record_url','thumbnail_url'])
    writer.writeheader(); writer.writerows(rows)
print({'rows': len(rows), 'first': rows[:3], 'last': rows[-3:], 'output': str(out)})
