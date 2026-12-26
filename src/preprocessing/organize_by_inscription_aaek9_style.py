from __future__ import annotations

import csv
import json
import re
import shutil
from pathlib import Path
from collections import defaultdict

ROOT = Path('/home/ubuntu/safaitic_ocr')
BATCH = ROOT / 'data/raw/ocianna_corpus/batch_500_current'
OUT = ROOT / 'data/organized/aaek9_style_batch500'
MEDIA_ROOT = ROOT
IMAGES_CSV = BATCH / 'images.csv'
RECORDS_CSV = ROOT / 'data/raw/ocianna_corpus/safaitic_records_full.csv'

# These columns mirror the supplied AAEK9 metadata.csv and keep one row per image.
META_FIELDS = [
    'filename', 'copyright', 'inscription_siglum', 'provenance',
    'editio_princeps', 'field_collector', 'reference_sigla',
    'short_citations', 'transliteration', 'translation', 'commentary',
    'commentary_author', 'site', 'ociana_link'
]


def safe_name(value: str) -> str:
    """Preserve the official OCIANA siglum while replacing only unsafe path separators."""
    value = value.strip().replace('/', '__').replace('\\', '__')
    value = re.sub(r'[<>:"|?*\x00-\x1f]', '_', value)
    value = re.sub(r'\s+', ' ', value).strip()
    return value.rstrip('. ') or 'UNKNOWN'


def load_records() -> dict[str, dict[str, str]]:
    """Load corpus-level text metadata keyed by exact siglum."""
    out: dict[str, dict[str, str]] = {}
    if not RECORDS_CSV.exists():
        return out
    with RECORDS_CSV.open(encoding='utf-8', newline='') as handle:
        for row in csv.DictReader(handle):
            siglum = (row.get('siglum') or '').strip()
            if siglum and siglum not in out:
                out[siglum] = row
    return out


def copy_media(local_path: str, destination: Path) -> str:
    """Copy a downloaded media file into the inscription folder and return its filename."""
    source = ROOT / local_path
    if not source.exists():
        return ''
    destination.mkdir(parents=True, exist_ok=True)
    target = destination / source.name
    if not target.exists():
        shutil.copy2(source, target)
    return target.name


records = load_records()
groups: dict[str, list[dict[str, str]]] = defaultdict(list)
with IMAGES_CSV.open(encoding='utf-8', newline='') as handle:
    for row in csv.DictReader(handle):
        if row.get('media_type') == 'none' or not row.get('local_path'):
            continue
        groups[row.get('siglum', 'UNKNOWN').strip()].append(row)

if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True, exist_ok=True)
summary = {'inscriptions': 0, 'metadata_rows': 0, 'image_files': 0, 'missing_files': 0}

for siglum, rows in sorted(groups.items()):
    inscription_dir = OUT / safe_name(siglum)
    images_dir = inscription_dir / 'images'
    images_dir.mkdir(parents=True, exist_ok=True)
    source_meta = records.get(siglum, {})
    metadata_rows = []
    seen_in_folder: set[str] = set()

    for index, row in enumerate(rows, start=1):
        filename = copy_media(row.get('local_path', ''), images_dir)
        if not filename:
            summary['missing_files'] += 1
            continue
        # The same content may be linked more than once; keep one physical copy per folder.
        if filename in seen_in_folder:
            continue
        seen_in_folder.add(filename)
        metadata_rows.append({
            'filename': filename,
            'copyright': 'OCIANA CC BY',
            'inscription_siglum': siglum,
            'provenance': source_meta.get('provenance', ''),
            'editio_princeps': 'OCIANA',
            'field_collector': '',
            'reference_sigla': '',
            'short_citations': '',
            'transliteration': source_meta.get('transliteration', ''),
            'translation': source_meta.get('translation', ''),
            'commentary': '',
            'commentary_author': '',
            'site': source_meta.get('provenance', ''),
            'ociana_link': row.get('record_url', ''),
        })

    with (inscription_dir / 'metadata.csv').open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=META_FIELDS)
        writer.writeheader()
        writer.writerows(metadata_rows)

    canonical = {
        'inscription_siglum': siglum,
        'image_count': len(metadata_rows),
        'images': metadata_rows,
        'transliteration': source_meta.get('transliteration', ''),
        'translation': source_meta.get('translation', ''),
        'provenance': source_meta.get('provenance', ''),
        'ociana_link': metadata_rows[0]['ociana_link'] if metadata_rows else '',
        'native_text': '',
        'native_text_status': 'needs_expert_transcription',
    }
    (inscription_dir / 'metadata.json').write_text(
        json.dumps(canonical, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'
    )
    summary['inscriptions'] += 1
    summary['metadata_rows'] += len(metadata_rows)
    summary['image_files'] += len(metadata_rows)

(OUT / 'DATASET_README.md').write_text(
    '# AAEK9-style organization\n\n'
    'Each inscription has its own directory. Its `images/` folder contains all linked media, '
    '`metadata.csv` mirrors the supplied AAEK9 format with one row per image, and '
    '`metadata.json` stores one canonical inscription-level record. `native_text` remains empty '
    'until expert-verified Safaitic Unicode transcription is available.\n',
    encoding='utf-8'
)
(OUT / 'ORGANIZATION_REPORT.json').write_text(
    json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'
)
print(json.dumps(summary, ensure_ascii=False))
