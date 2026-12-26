from __future__ import annotations

import csv
import hashlib
import json
import time
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

ROOT = Path('/home/ubuntu/safaitic_ocr')
IN_CSV = ROOT / 'data/organized/inscriptions.csv'
OUT_DIR = ROOT / 'data/organized/current_page_images'
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_CSV = ROOT / 'data/organized/current_page_images.csv'
REPORT = ROOT / 'data/organized/current_image_collection_report.json'
HEADERS = {'User-Agent': 'Safaitic-OCR-research/0.1 (academic dataset preparation)'}

with IN_CSV.open(encoding='utf-8', newline='') as handle:
    records = list(csv.DictReader(handle))

session = requests.Session()
session.headers.update(HEADERS)
rows = []
seen_hashes: dict[str, str] = {}
for index, record in enumerate(records, start=1):
    page_url = record['source_url']
    status = 'page_error'
    image_count = 0
    try:
        response = session.get(page_url, timeout=60)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        candidates = []
        for tag in soup.find_all(['img', 'a']):
            href = tag.get('src') or tag.get('href')
            if not href:
                continue
            absolute = urljoin(page_url, href)
            low = absolute.lower().split('?', 1)[0]
            if low.endswith(('.jpg', '.jpeg', '.png', '.tif', '.tiff')) and 'logo' not in low:
                if absolute not in candidates:
                    candidates.append(absolute)
        for image_index, image_url in enumerate(candidates, start=1):
            image_response = session.get(image_url, timeout=90)
            image_response.raise_for_status()
            content = image_response.content
            digest = hashlib.sha256(content).hexdigest()
            suffix = Path(image_url.split('?', 1)[0]).suffix.lower() or '.jpg'
            filename = f"{record['inscription_id']}_current_{image_index:02d}{suffix}"
            target = OUT_DIR / filename
            if digest in seen_hashes:
                filename = seen_hashes[digest]
                duplicate = True
            else:
                target.write_bytes(content)
                seen_hashes[digest] = filename
                duplicate = False
            rows.append({
                'inscription_id': record['inscription_id'],
                'siglum': record['siglum'],
                'image_url': image_url,
                'local_path': str(target.relative_to(ROOT)) if not duplicate else str((OUT_DIR / filename).relative_to(ROOT)),
                'sha256': digest,
                'duplicate': str(duplicate).lower(),
                'image_type': 'source_image',
                'source_page': page_url,
            })
            image_count += 1
        status = 'images_found' if image_count else 'no_image_found'
    except Exception as exc:
        rows.append({
            'inscription_id': record['inscription_id'],
            'siglum': record['siglum'],
            'image_url': '',
            'local_path': '',
            'sha256': '',
            'duplicate': '',
            'image_type': '',
            'source_page': page_url,
            'error': str(exc),
        })
    print(f'{index}/{len(records)} {record["inscription_id"]}: {status} ({image_count})')
    time.sleep(0.15)

fields = ['inscription_id', 'siglum', 'image_url', 'local_path', 'sha256', 'duplicate', 'image_type', 'source_page', 'error']
with OUT_CSV.open('w', encoding='utf-8', newline='') as handle:
    writer = csv.DictWriter(handle, fieldnames=fields)
    writer.writeheader()
    writer.writerows({field: row.get(field, '') for field in fields} for row in rows)

report = {
    'records_checked': len(records),
    'image_rows': len(rows),
    'unique_downloaded_images': len(seen_hashes),
    'output_csv': str(OUT_CSV),
    'output_dir': str(OUT_DIR),
}
REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(report)
