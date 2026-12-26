"""
train_finetune_hybrid.py
========================
Balanced Hybrid Fine-Tuning:
- 135 Train images (63 Real Stones + 12 Diagrams + 60 Synthetic)
- 25 Val images (10 Real Stones + 15 Synthetic)
- Initial weights: models/safaitic_finetuned_phase2_best.pt
- Refined LR: lr0=0.0003
- Output model: models/safaitic_hybrid_best.pt
"""
import sys, os, time, shutil
from pathlib import Path
from ultralytics import YOLO

BASE_DIR = Path(r"E:\مشاريع\image_prosccing_pro\safaitic_ocr")
LOG_DIR = BASE_DIR / "runs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIR / "hybrid_training.log"

WEIGHTS_INIT = BASE_DIR / "models" / "safaitic_finetuned_phase2_best.pt"
DATA_YAML    = BASE_DIR / "safaitic_hybrid.yaml"
OUTPUT_BEST  = BASE_DIR / "models" / "safaitic_hybrid_best.pt"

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
    sys.stdout = TeeLogger(LOG_FILE)
    sys.stderr = sys.stdout

    print("=" * 65)
    print("  Safaitic YOLOv8 Hybrid Fine-Tuning (Real + Synthetic + Diagrams)")
    print(f"  Start Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Base Model: {WEIGHTS_INIT.name}")
    print(f"  Dataset: 135 Train, 25 Val")
    print(f"  Refined LR: 0.0003")
    print("=" * 65)

    if not WEIGHTS_INIT.exists():
        print(f"[!] Error: Base weights not found at {WEIGHTS_INIT}")
        sys.exit(1)

    print("[*] Loading Model...")
    model = YOLO(str(WEIGHTS_INIT))

    print("\n[*] Launching Hybrid Training on GPU (Quadro P2000)...")
    results = model.train(
        data=str(DATA_YAML),
        epochs=40,
        batch=8,
        imgsz=640,
        device=0,
        lr0=0.0003,
        lrf=0.01,
        degrees=12.0,
        hsv_h=0.015,
        hsv_s=0.4,
        hsv_v=0.4,
        translate=0.1,
        scale=0.15,
        fliplr=0.5,
        flipud=0.0,
        patience=15,
        project=str(BASE_DIR / "runs" / "detect"),
        name="safaitic_hybrid_run",
        exist_ok=True,
        plots=True,
        save=True,
        verbose=True
    )

    print("\n" + "=" * 65)
    print("  Hybrid Training Completed!")
    print("=" * 65)

    best_pt = BASE_DIR / "runs" / "detect" / "safaitic_hybrid_run" / "weights" / "best.pt"
    if best_pt.exists():
        shutil.copy2(str(best_pt), str(OUTPUT_BEST))
        print(f"[+] Exported Hybrid best weights to: {OUTPUT_BEST}")
        print(f"[+] File size: {OUTPUT_BEST.stat().st_size / (1024*1024):.1f} MB")
    else:
        print("[!] Warning: best.pt was not found in run directory.")

if __name__ == "__main__":
    main()
