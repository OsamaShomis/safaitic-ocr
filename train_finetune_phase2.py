"""
train_finetune_phase2.py
========================
Continued Fine-Tuning (Phase 2) on Safaitic Real Stone Dataset.
- Starting from: models/safaitic_finetuned_best.pt (mAP50: 47.2%)
- Epochs: 60
- Refined Learning Rate: lr0=0.0005, lrf=0.01 (cosine decay)
- Output run: runs/detect/safaitic_finetune_phase2
- Output best model: models/safaitic_finetuned_phase2_best.pt
"""
import sys, os, time, shutil
from pathlib import Path
from ultralytics import YOLO

BASE_DIR = Path(r"E:\مشاريع\image_prosccing_pro\safaitic_ocr")
LOG_DIR = BASE_DIR / "runs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIR / "finetune_training_phase2.log"

WEIGHTS_INIT = BASE_DIR / "models" / "safaitic_finetuned_best.pt"
DATA_YAML    = BASE_DIR / "safaitic_finetune.yaml"
OUTPUT_BEST  = BASE_DIR / "models" / "safaitic_finetuned_phase2_best.pt"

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
    print("  Safaitic YOLOv8 Continued Fine-Tuning (Phase 2)")
    print(f"  Start Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Base Model: {WEIGHTS_INIT.name} (Previous mAP50: 47.2%)")
    print(f"  Refined LR: 0.0005")
    print("=" * 65)

    if not WEIGHTS_INIT.exists():
        print(f"[!] Error: Base weights not found at {WEIGHTS_INIT}")
        sys.exit(1)

    print("[*] Loading Model...")
    model = YOLO(str(WEIGHTS_INIT))

    print("\n[*] Launching Continued Fine-Tuning on GPU (Quadro P2000)...")
    results = model.train(
        data=str(DATA_YAML),
        epochs=60,
        batch=8,
        imgsz=640,
        device=0,
        lr0=0.0005,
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
        name="safaitic_finetune_phase2",
        exist_ok=True,
        plots=True,
        save=True,
        verbose=True
    )

    print("\n" + "=" * 65)
    print("  Phase 2 Training Completed!")
    print("=" * 65)

    best_pt = BASE_DIR / "runs" / "detect" / "safaitic_finetune_phase2" / "weights" / "best.pt"
    if best_pt.exists():
        shutil.copy2(str(best_pt), str(OUTPUT_BEST))
        print(f"[+] Exported Phase 2 best weights to: {OUTPUT_BEST}")
        print(f"[+] File size: {OUTPUT_BEST.stat().st_size / (1024*1024):.1f} MB")
    else:
        print("[!] Warning: best.pt was not found in run directory.")

if __name__ == "__main__":
    main()
