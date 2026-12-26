from __future__ import annotations

import csv
import hashlib
import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE = 'https://ociana.osu.edu'
ROOT = Path('/home/ubuntu/safaitic_ocr')
INPUT = ROOT / 'data/raw/ocianna_corpus/current_results_page5.csv'
OUT = ROOT / 'data/organized/current_ocianna_page5'
OUT.mkdir(parents=True, exist_ok=True)
HEADERS = {'User-Agent': 'Safaitic-OCR-research/0.1 (academic dataset preparation)'}
META_FIELDS = ['filename','copyright','inscription_siglum','provenance','editio_princeps','field_collector','reference_sigla','short_citations','transliteration','translation','commentary','commentary_author','site','ociana_link']

def safe_name(value: str) -> str:
    value = re.sub(r'\s+', ' ', value.strip())
    value = value.replace('/', '__').replace('\\', '__')
    value = re.sub(r'[<>:"|?*\x00-\x1f]', '_', value)
    return value.rstrip('. ') or 'UNKNOWN'

def details(soup: BeautifulSoup) -> dict[str, str]:
    out = {}
    for dt in soup.select('dt'):
        dd = dt.find_next_sibling('dd')
        if dd:
            out[' '.join(dt.get_text(' ', strip=True).split()).lower()] = ' '.join(dd.get_text(' ', strip=True).split())
    return out

session = requests.Session(); session.headers.update(HEADERS)
with INPUT.open(encoding='utf-8', newline='') as f:
    records = list(csv.DictReader(f))
summary = {'records': 0, 'images': 0, 'errors': 0}
for n, row in enumerate(records, 1):
    siglum = row['siglum']
    folder = OUT / safe_name(siglum)
    images_dir = folder / 'images'; images_dir.mkdir(parents=True, exist_ok=True)
    metadata_rows = []
    try:
        r = session.get(row['record_url'], timeout=60); r.raise_for_status()
        soup = BeautifulSoup(r.text, 'html.parser')
        d = details(soup)
        urls = []
        for img in soup.find_all('img'):
            src = img.get('src')
            if src and '/uploads/inscription_image/' in src and 'fullsize_' in src:
                u = urljoin(row['record_url'], src)
                if u not in urls: urls.append(u)
        if not urls:
            for img in soup.find_all('img'):
                src = img.get('src')
                if src and '/uploads/inscription_image/' in src:
                    u = urljoin(row['record_url'], src)
                    if u not in urls: urls.append(u)
        for i, u in enumerate(urls, 1):
            ir = session.get(u, timeout=90); ir.raise_for_status()
            ext = Path(u.split('?',1)[0]).suffix.lower() or '.jpg'
            filename = f'{n:04d}_{safe_name(siglum).replace(" ", "_")}_{i:02d}{ext}'
            target = images_dir / filename; target.write_bytes(ir.content)
            metadata_rows.append({'filename':filename,'copyright':'OCIANA CC BY','inscription_siglum':siglum,'provenance':d.get('provenance',''),'editio_princeps':'OCIANA','field_collector':'','reference_sigla':'','short_citations':'','transliteration':d.get('transliteration',''),'translation':d.get('translation',''),'commentary':'','commentary_author':'','site':d.get('site',''),'ociana_link':row['record_url']})
        with (folder/'metadata.csv').open('w',encoding='utf-8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=META_FIELDS); w.writeheader(); w.writerows(metadata_rows)
        (folder/'metadata.json').write_text(json.dumps({'inscription_siglum':siglum,'image_count':len(metadata_rows),'images':metadata_rows,'transliteration':d.get('transliteration',''),'translation':d.get('translation',''),'provenance':d.get('provenance',''),'ociana_link':row['record_url'],'native_text':'','native_text_status':'needs_expert_transcription'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        summary['records'] += 1; summary['images'] += len(metadata_rows)
        print(f'{n}/{len(records)} {siglum}: {len(metadata_rows)} images')
    except Exception as exc:
        summary['errors'] += 1; print(f'{n}/{len(records)} {siglum}: ERROR {exc}')
    time.sleep(0.1)
(OUT/'COLLECTION_REPORT.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(summary)
