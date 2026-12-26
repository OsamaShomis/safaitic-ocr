"""
train_phase2.py
===============
Phase 2: YOLOv8 Small Pretraining (Chunks 1-30)
- Curriculum Learning: A (1-9), B (10-24), C (25-30)
- Replay Buffer: 15% from previous chunk
- Fixed Validation Set for all chunks to ensure fair comparison
"""

import os
import sys
import argparse
import subprocess
import json
import sqlite3
import shutil
from pathlib import Path
from ultralytics import YOLO

# Project structure
ROOT_DIR = Path(__file__).resolve().parent
RUNS_DIR = ROOT_DIR / "runs" / "small_pretraining_v1"
DB_PATH = ROOT_DIR / "runs" / "training_logs.db"
MODELS_DIR = ROOT_DIR / "models"
FIXED_VAL_DIR = ROOT_DIR / "fixed_val_set"

# Hyperparameters
IMG_SIZE = 640
BATCH_SIZE = 8
EPOCHS_PER_CHUNK = 10
WORKERS = 4
IMAGES_PER_CHUNK = 500

def get_level_for_chunk(chunk_id):
    if chunk_id <= 9: return 'A'
    if chunk_id <= 24: return 'B'
    return 'C'

def setup_database():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS phase2_chunks (
            chunk_id INTEGER PRIMARY KEY,
            level TEXT,
            num_images INTEGER,
            epochs INTEGER,
            status TEXT,
            map50_95 REAL
        )
    ''')
    conn.commit()
    conn.close()

def log_chunk_start(chunk_id, level, num_images):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        INSERT OR REPLACE INTO phase2_chunks 
        (chunk_id, level, num_images, epochs, status, map50_95)
        VALUES (?, ?, ?, ?, 'in_progress', NULL)
    ''', (chunk_id, level, num_images, EPOCHS_PER_CHUNK))
    conn.commit()
    conn.close()

def log_chunk_end(chunk_id, map50_95):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        UPDATE phase2_chunks 
        SET status = 'completed', map50_95 = ?
        WHERE chunk_id = ?
    ''', (map50_95, chunk_id))
    conn.commit()
    conn.close()

def generate_chunk_data(chunk_id, level):
    chunk_dir = RUNS_DIR / f"chunk_{chunk_id:02d}"
    dataset_dir = chunk_dir / "dataset"
    
    # Calculate starting ID to avoid name collisions
    start_id = (chunk_id - 1) * IMAGES_PER_CHUNK
    
    replay_args = []
    if chunk_id > 1:
        prev_chunk_dir = RUNS_DIR / f"chunk_{(chunk_id - 1):02d}" / "dataset"
        if prev_chunk_dir.exists():
            replay_args = ["--replay-dir", str(prev_chunk_dir)]
    
    print(f"\n[+] Generating Dataset for Chunk {chunk_id} (Level {level})")
    cmd = [
        sys.executable, "generator_v5.py",
        "--mode", "train",
        "--count", str(IMAGES_PER_CHUNK),
        "--level", level,
        "--start-id", str(start_id),
        "--output-dir", str(dataset_dir)
    ] + replay_args
    
    # Run generation
    subprocess.run(cmd, check=True)
    
    # REWRITE dataset.yaml to use FIXED VALIDATION SET
    with open('fonts/font_manifest.json', 'r', encoding='utf-8') as f:
        manifest = json.load(f)
    classes = manifest['class_order']
    
    yaml_content = (
        f"path: {os.path.abspath(dataset_dir)}\n"
        f"train: images/train\n"
        f"val: {os.path.abspath(FIXED_VAL_DIR / 'images' / 'val')}\n"
        f"nc: {len(classes)}\n"
        f"names: {[c['glyph_name'] for c in classes]}\n"
    )
    with open(dataset_dir / "dataset.yaml", "w", encoding='utf-8') as f:
        f.write(yaml_content)
        
    return dataset_dir / "dataset.yaml"

def get_base_model(chunk_id):
    if chunk_id == 1:
        return "yolov8s.pt"
    
    prev_last = RUNS_DIR / f"chunk_{(chunk_id - 1):02d}" / "weights" / "last.pt"
    if prev_last.exists():
        return str(prev_last)
    else:
        raise FileNotFoundError(f"Missing previous weights: {prev_last}")

def check_global_best(chunk_id, chunk_map):
    best_global_path = MODELS_DIR / "small_best_global.pt"
    global_meta_path = MODELS_DIR / "small_best_global.json"
    
    chunk_best = RUNS_DIR / f"chunk_{chunk_id:02d}" / "weights" / "best.pt"
    
    current_best_map = 0.0
    if global_meta_path.exists():
        try:
            with open(global_meta_path, 'r') as f:
                meta = json.load(f)
                current_best_map = meta.get('map50_95', 0.0)
        except:
            pass
            
    if chunk_map > current_best_map:
        print(f"\n[!!!] NEW GLOBAL BEST! {current_best_map:.4f} -> {chunk_map:.4f}")
        shutil.copy(chunk_best, best_global_path)
        with open(global_meta_path, 'w') as f:
            json.dump({'chunk_id': chunk_id, 'map50_95': chunk_map}, f)
        print(f"[+] Saved to {best_global_path}")
    else:
        print(f"\n[-] No improvement over global best ({current_best_map:.4f})")
        
    # Always save the last checkpoint
    chunk_last = RUNS_DIR / f"chunk_{chunk_id:02d}" / "weights" / "last.pt"
    shutil.copy(chunk_last, MODELS_DIR / "small_last_checkpoint.pt")

def train_chunk(chunk_id):
    level = get_level_for_chunk(chunk_id)
    print(f"\n{'='*50}\nSTARTING CHUNK {chunk_id:02d} | LEVEL: {level}\n{'='*50}")
    
    # 1. Ensure output directory
    chunk_dir = RUNS_DIR / f"chunk_{chunk_id:02d}"
    os.makedirs(chunk_dir, exist_ok=True)
    
    # 2. Database log
    log_chunk_start(chunk_id, level, IMAGES_PER_CHUNK)
    
    # 3. Generate data
    yaml_path = generate_chunk_data(chunk_id, level)
    
    # 4. Find base model
    base_model = get_base_model(chunk_id)
    print(f"[+] Using weights: {base_model}")
    
    # 5. Train
    model = YOLO(base_model)
    results = model.train(
        data=str(yaml_path),
        epochs=EPOCHS_PER_CHUNK,
        imgsz=IMG_SIZE,
        batch=BATCH_SIZE,
        workers=WORKERS,
        project=str(RUNS_DIR),
        name=f"chunk_{chunk_id:02d}",
        exist_ok=True,    # Force into exact dir
        save=True,        # Save weights
        val=True,         # Validate on fixed set
        cache=False       # Don't cache into RAM (save memory)
    )
    
    # 6. Extract metrics
    results_csv = chunk_dir / "results.csv"
    map50_95 = 0.0
    if results_csv.exists():
        import csv
        try:
            with open(results_csv, 'r') as f:
                reader = csv.DictReader(f)
                # YOLOv8 column name usually has spaces, e.g., '       metrics/mAP50-95(B)'
                # Find the correct column key
                map_key = None
                for k in reader.fieldnames:
                    if 'mAP50-95' in k:
                        map_key = k
                        break
                if map_key:
                    last_row = list(reader)[-1]
                    map50_95 = float(last_row[map_key])
        except Exception as e:
            print(f"[-] Error reading metrics: {e}")
            
    print(f"[+] Chunk {chunk_id} Finished. mAP50-95 = {map50_95:.4f}")
    
    # 7. Update DB & Global Best
    log_chunk_end(chunk_id, map50_95)
    check_global_best(chunk_id, map50_95)
    
if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--start', type=int, default=1, help='Start chunk (1-30)')
    parser.add_argument('--end', type=int, default=30, help='End chunk (1-30)')
    args = parser.parse_args()
    
    setup_database()
    os.makedirs(MODELS_DIR, exist_ok=True)
    
    for c in range(args.start, args.end + 1):
        train_chunk(c)
