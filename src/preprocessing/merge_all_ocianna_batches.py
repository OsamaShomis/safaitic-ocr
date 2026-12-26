from __future__ import annotations

import json
import shutil
from pathlib import Path
from collections import defaultdict

ROOT = Path('/home/ubuntu/safaitic_ocr')
FINAL_DIR = ROOT / 'data/organized/safaitic_final_dataset'
BATCHES = [
    ROOT / 'data/organized/aaek9_style_batch500',
    ROOT / 'data/organized/current_ocianna_page1',
    ROOT / 'data/organized/current_ocianna_page2',
    ROOT / 'data/organized/current_ocianna_page3',
    ROOT / 'data/organized/current_ocianna_page4',
    ROOT / 'data/organized/current_ocianna_page5',
]

if FINAL_DIR.exists():
    shutil.rmtree(FINAL_DIR)
FINAL_DIR.mkdir(parents=True, exist_ok=True)

summary = {'total_inscriptions': 0, 'total_images': 0, 'merged_duplicates': 0}
seen_sigla = {}

for batch in BATCHES:
    if not batch.exists():
        print(f'Batch not found: {batch}')
        continue
    for folder in sorted(batch.iterdir()):
        if not folder.is_dir(): continue
        siglum = folder.name
        target = FINAL_DIR / siglum
        if siglum in seen_sigla:
            # Merge images into existing folder
            images_dir = target / 'images'
            images_dir.mkdir(parents=True, exist_ok=True)
            for img in (folder / 'images').glob('*'):
                if not (images_dir / img.name).exists():
                    shutil.copy2(img, images_dir)
                    summary['total_images'] += 1
            summary['merged_duplicates'] += 1
        else:
            shutil.copytree(folder, target)
            seen_sigla[siglum] = target
            summary['total_inscriptions'] += 1
            summary['total_images'] += len(list((target / 'images').glob('*')))

report_path = FINAL_DIR / 'DATASET_SUMMARY.json'
report_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(summary)
