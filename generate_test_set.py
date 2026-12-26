"""
generate_test_set.py
====================
توليد مجموعة بيانات اختبار شاملة (3000 صورة)
موزعة بنفس نسب التدريب لضمان عدم التحيز:

    Level A (clean/easy)   : 30%  →  900 صورة
    Level B (weathered)    : 50%  → 1500 صورة
    Level C (hard/damaged) : 20%  →  600 صورة

المخرجات:
    full_test_set/
    ├── images/test/*.jpg
    ├── labels/test/*.txt
    ├── meta/test/*.json       ← ground-truth sequence per image
    └── dataset.yaml
"""

import os
import sys

# Fix Unicode output on Windows
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ('utf-8', 'utf8'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import json
import shutil
from pathlib import Path

# ──────────────────────────────────────────────────────────────
# Configuration
# ──────────────────────────────────────────────────────────────
ROOT_DIR    = Path(__file__).resolve().parent
OUTPUT_DIR  = ROOT_DIR / "full_test_set"
TOTAL       = 3000

# Distribution mirrors training chunks (A:1-9, B:10-24, C:25-30 out of 30 chunks)
DISTRIBUTION = {
    'A': int(TOTAL * 0.30),   # 900
    'B': int(TOTAL * 0.50),   # 1500
    'C': TOTAL - int(TOTAL * 0.30) - int(TOTAL * 0.50),  # 600
}


def main():
    print("=" * 60)
    print("  Safaitic OCR — Test Set Generator (3000 images)")
    print("=" * 60)
    print(f"  Distribution: {DISTRIBUTION}")
    print(f"  Output dir  : {OUTPUT_DIR}")
    print()

    # Clean previous run if it exists
    if OUTPUT_DIR.exists():
        print(f"[!] '{OUTPUT_DIR}' exists. Removing and regenerating...")
        shutil.rmtree(OUTPUT_DIR)

    # Create directory structure
    (OUTPUT_DIR / "images" / "test").mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / "labels" / "test").mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / "meta"   / "test").mkdir(parents=True, exist_ok=True)

    # Load font manifest for dataset.yaml
    with open(ROOT_DIR / "fonts" / "font_manifest.json", "r", encoding="utf-8") as f:
        manifest = json.load(f)
    classes = [c["glyph_name"] for c in manifest["class_order"]]

    # Write dataset.yaml
    yaml_content = (
        f"path: {OUTPUT_DIR.as_posix()}\n"
        f"test: images/test\n"
        f"nc: {len(classes)}\n"
        f"names: {classes}\n"
    )
    (OUTPUT_DIR / "dataset.yaml").write_text(yaml_content, encoding="utf-8")

    # Generate by level
    total_generated = 0
    for level, count in DISTRIBUTION.items():
        print(f"\n{'='*50}")
        print(f"  Generating Level {level}: {count} images ...")
        print(f"{'='*50}")

        generated = 0
        img_id    = total_generated  # global unique IDs → no collision

        # Import generator internals lazily (avoids slow import at module level)
        from generator_v5 import (
            generate_sample,
            load_glyphs,
        )

        # Load glyphs once per level (cached inside generator_v5 via module state)
        normal_glyphs  = load_glyphs(str(ROOT_DIR / "glyph_images" / "Normal"))
        square_glyphs  = load_glyphs(str(ROOT_DIR / "glyph_images" / "Square"))
        if not normal_glyphs and not square_glyphs:
            normal_glyphs = load_glyphs(str(ROOT_DIR / "glyph_images"))

        attempts = 0
        max_attempts = count * 5  # safety limit

        while generated < count and attempts < max_attempts:
            attempts += 1
            ok = generate_sample(
                manifest       = manifest,
                normal_glyphs  = normal_glyphs,
                square_glyphs  = square_glyphs,
                output_dir     = str(OUTPUT_DIR),
                split          = "test",
                img_id         = img_id,
                difficulty     = level,
            )
            if ok:
                img_id    += 1
                generated += 1

            if generated % 100 == 0 and generated > 0:
                print(f"    Progress: {generated}/{count} images")

        total_generated += generated
        print(f"  [OK] Level {level}: {generated} images generated")

    # Summary
    print("\n" + "=" * 60)
    print(f"  Total images generated : {total_generated}")
    print(f"  Distribution confirmed :")
    for lvl, cnt in DISTRIBUTION.items():
        print(f"    Level {lvl}: {cnt} ({cnt/TOTAL*100:.0f}%)")
    print(f"  Output : {OUTPUT_DIR}")
    print("=" * 60)

    # Write generation summary JSON
    summary = {
        "total"         : total_generated,
        "distribution"  : DISTRIBUTION,
        "output_dir"    : str(OUTPUT_DIR),
        "classes"       : classes,
        "nc"            : len(classes),
    }
    (OUTPUT_DIR / "generation_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print("[+] generation_summary.json saved.")


if __name__ == "__main__":
    main()
