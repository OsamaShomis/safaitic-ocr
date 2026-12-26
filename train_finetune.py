"""
train_finetune.py
=================
Safaitic OCR YOLOv8 Small Fine-Tuning on 73 real stone images.
- Base weights: models/small_best_global.pt
- Dataset config: safaitic_finetune.yaml
- Logs written live to: runs/finetune_training.log
- Runs directory: runs/detect/safaitic_finetune/
- Final best model exported to: models/safaitic_finetuned_best.pt
"""
import sys, os, time, shutil
from pathlib import Path
from ultralytics import YOLO

BASE_DIR = Path(r"E:\مشاريع\image_prosccing_pro\safaitic_ocr")
LOG_DIR = BASE_DIR / "runs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIR / "finetune_training.log"

WEIGHTS_INIT = BASE_DIR / "models" / "small_best_global.pt"
DATA_YAML    = BASE_DIR / "safaitic_finetune.yaml"
OUTPUT_BEST  = BASE_DIR / "models" / "safaitic_finetuned_best.pt"

# Dual logger to write both to console and to file for live web monitor
class TeeLogger:
    def __init__(self, filepath):
        self.terminal = sys.stdout
        self.logfile = open(filepath, "w", encoding="utf-8", buffering=1)

    def write(self, message):
        self.terminal.write(message)
        self.logfile.write(message)

    def flush(self):
        self.terminal.flush()
        self.logfile.flush()

def main():
    # Setup live log streaming
    sys.stdout = TeeLogger(LOG_FILE)
    sys.stderr = sys.stdout

    print("=" * 65)
    print("  Safaitic YOLOv8 Fine-Tuning Session")
    print(f"  Start Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Base Model: {WEIGHTS_INIT.name}")
    print(f"  Config:     {DATA_YAML.name}")
    print(f"  Live Monitor: http://localhost:8092")
    print("=" * 65)

    if not WEIGHTS_INIT.exists():
        print(f"[!] Error: Base weights not found at {WEIGHTS_INIT}")
        sys.exit(1)

    print("[*] Loading YOLO model...")
    model = YOLO(str(WEIGHTS_INIT))
    print(f"[+] Loaded weights successfully.")

    print("\n[*] Starting Fine-Tuning on GPU (Quadro P2000)...")
    results = model.train(
        data=str(DATA_YAML),
        epochs=70,
        batch=8,
        imgsz=640,
        device=0,
        lr0=0.001,
        lrf=0.01,
        degrees=15.0,
        hsv_h=0.015,
        hsv_s=0.5,
        hsv_v=0.4,
        translate=0.1,
        scale=0.2,
        fliplr=0.5,
        flipud=0.0,
        patience=15,
        project=str(BASE_DIR / "runs" / "detect"),
        name="safaitic_finetune",
        exist_ok=True,
        plots=True,
        save=True,
        verbose=True
    )

    print("\n" + "=" * 65)
    print("  Training Completed Successfully!")
    print("=" * 65)

    best_pt = BASE_DIR / "runs" / "detect" / "safaitic_finetune" / "weights" / "best.pt"
    if best_pt.exists():
        shutil.copy2(str(best_pt), str(OUTPUT_BEST))
        print(f"[+] Exported best weights to: {OUTPUT_BEST}")
        print(f"[+] File size: {OUTPUT_BEST.stat().st_size / (1024*1024):.1f} MB")
    else:
        print("[!] Warning: best.pt was not found in run directory.")

if __name__ == "__main__":
    main()
