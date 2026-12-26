from __future__ import annotations

import csv
import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

ROOT = Path('/home/ubuntu/safaitic_ocr')
INPUT = ROOT / 'data/raw/ocianna_corpus/current_results_page2.csv'
OUT = ROOT / 'data/organized/current_ocianna_page2'
HEADERS = {'User-Agent': 'Safaitic-OCR-research/0.1 (academic dataset preparation)'}

def safe_name(value: str) -> str:
    value = re.sub(r'\s+', ' ', value.strip()).replace('/', '__').replace('\\', '__')
    return re.sub(r'[<>:"|?*\x00-\x1f]', '_', value).rstrip('. ') or 'UNKNOWN'

def get_details(soup):
    out={}
    for dt in soup.select('dt'):
        dd=dt.find_next_sibling('dd')
        if dd: out[' '.join(dt.get_text(' ',strip=True).split()).lower()]=' '.join(dd.get_text(' ',strip=True).split())
    return out

wanted={'AAEK 66','AAEK 71'}
rows=[r for r in csv.DictReader(INPUT.open(encoding='utf-8',newline='')) if r['siglum'] in wanted]
s=requests.Session(); s.headers.update(HEADERS)
for row in rows:
    siglum=row['siglum']; folder=OUT/safe_name(siglum); images=folder/'images'; images.mkdir(parents=True,exist_ok=True)
    ok=False
    for attempt in range(1,4):
        try:
            r=s.get(row['record_url'],timeout=120); r.raise_for_status(); soup=BeautifulSoup(r.text,'html.parser'); d=get_details(soup)
            urls=[]
            for img in soup.find_all('img'):
                src=img.get('src','')
                if '/uploads/inscription_image/' in src and 'fullsize_' in src:
                    u=urljoin(row['record_url'],src)
                    if u not in urls: urls.append(u)
            metadata=[]
            for i,u in enumerate(urls,1):
                ir=s.get(u,timeout=180); ir.raise_for_status(); ext=Path(u.split('?',1)[0]).suffix.lower() or '.jpg'; fn=f'{safe_name(siglum).replace(" ","_")}_{i:02d}{ext}'; (images/fn).write_bytes(ir.content); metadata.append({'filename':fn,'copyright':'OCIANA CC BY','inscription_siglum':siglum,'provenance':d.get('provenance',''),'editio_princeps':'OCIANA','field_collector':'','reference_sigla':'','short_citations':'','transliteration':d.get('transliteration',''),'translation':d.get('translation',''),'commentary':'','commentary_author':'','site':d.get('site',''),'ociana_link':row['record_url']})
            fields=list(metadata[0]) if metadata else ['filename','inscription_siglum']
            with (folder/'metadata.csv').open('w',encoding='utf-8',newline='') as f:
                w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(metadata)
            (folder/'metadata.json').write_text(json.dumps({'inscription_siglum':siglum,'image_count':len(metadata),'images':metadata,'transliteration':d.get('transliteration',''),'translation':d.get('translation',''),'provenance':d.get('provenance',''),'ociana_link':row['record_url'],'native_text':'','native_text_status':'needs_expert_transcription'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            print(siglum,'OK',len(metadata),'images'); ok=True; break
        except Exception as e:
            print(siglum,'attempt',attempt,'ERROR',repr(e)); time.sleep(3*attempt)
    if not ok: print(siglum,'FAILED')
