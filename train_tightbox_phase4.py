"""
train_tightbox_phase4.py
========================
Phase 4: Tight-Box Fine-Tuning with 5x Epigraphic Augmentations
- 315 Train images (photometric epigraphic augmentations)
- 10 Unseen Real Validation Stones
- Initial Weights: models/safaitic_phase2_best_SAFE_FROZEN.pt
- Tight Box Loss: box=12.0, dfl=2.5
- Refined LR: lr0=0.0002
- Output: models/safaitic_tightbox_phase4_best.pt
"""
import sys, os, time, shutil
from pathlib import Path
from ultralytics import YOLO

BASE_DIR = Path(r"E:\مشاريع\image_prosccing_pro\safaitic_ocr")
LOG_DIR = BASE_DIR / "runs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIR / "tightbox_training_phase4.log"

WEIGHTS_INIT = BASE_DIR / "models" / "safaitic_phase2_best_SAFE_FROZEN.pt"
DATA_YAML    = BASE_DIR / "safaitic_epigraphic_aug.yaml"
OUTPUT_BEST  = BASE_DIR / "models" / "safaitic_tightbox_phase4_best.pt"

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
    print("  Safaitic YOLOv8 Phase 4: Tight-Box Epigraphic Fine-Tuning")
    print(f"  Start Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Base Model: {WEIGHTS_INIT.name}")
    print(f"  Dataset: 315 Train (5x Aug), 10 Val Stones")
    print(f"  Tight Box Settings: box=12.0, dfl=2.5, lr0=0.0002")
    print("=" * 65)

    if not WEIGHTS_INIT.exists():
        print(f"[!] Error: Base weights not found at {WEIGHTS_INIT}")
        sys.exit(1)

    print("[*] Loading Base Model...")
    model = YOLO(str(WEIGHTS_INIT))

    print("\n[*] Launching Phase 4 Tight-Box Training on GPU (Quadro P2000)...")
    results = model.train(
        data=str(DATA_YAML),
        epochs=30,
        batch=8,
        imgsz=640,
        device=0,
        box=12.0,
        dfl=2.5,
        cls=0.6,
        lr0=0.0002,
        lrf=0.01,
        degrees=10.0,
        hsv_h=0.015,
        hsv_s=0.3,
        hsv_v=0.3,
        translate=0.08,
        scale=0.1,
        fliplr=0.5,
        flipud=0.0,
        patience=15,
        project=str(BASE_DIR / "runs" / "detect"),
        name="safaitic_tightbox_phase4",
        exist_ok=True,
        plots=True,
        save=True,
        verbose=True
    )

    print("\n" + "=" * 65)
    print("  Phase 4 Tight-Box Training Completed!")
    print("=" * 65)

    best_pt = BASE_DIR / "runs" / "detect" / "safaitic_tightbox_phase4" / "weights" / "best.pt"
    if best_pt.exists():
        shutil.copy2(str(best_pt), str(OUTPUT_BEST))
        print(f"[+] Exported Phase 4 best weights to: {OUTPUT_BEST}")
        print(f"[+] File size: {OUTPUT_BEST.stat().st_size / (1024*1024):.1f} MB")
    else:
        print("[!] Warning: best.pt was not found in run directory.")

if __name__ == "__main__":
    main()
