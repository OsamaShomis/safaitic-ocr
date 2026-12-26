"""
evaluate_v2.py
==============
نظام تقييم V2 لـ Safaitic OCR
يستخدم direction من Metadata لكل صورة

التدفق الصحيح:
    YOLO Detection
    -> Confidence Filtering
    -> قراءة direction من metadata JSON
    -> ترتيب الحروف حسب الاتجاه (RTL: x تنازلي / LTR: x تصاعدي)
    -> Predicted Sequence
    -> مقارنة مع Ground Truth (مرتّب حسب direction)
    -> CER / Exact Match / Edit Distance

المقاييس:
    YOLO: mAP@50, mAP@50-95, Precision, Recall, Confusion Matrix
    OCR (كل): CER avg/median, Exact Match, Edit Distance
    OCR (RTL فقط): نفس المقاييس
    OCR (LTR فقط): نفس المقاييس
    OCR (per Level): A / B / C منفصلة
"""

import os
import sys
import json
import csv
import argparse
import time
import statistics
from pathlib import Path
from datetime import datetime
from collections import defaultdict

import cv2
import numpy as np
from ultralytics import YOLO

# ──────────────────────────────────────────────────────────────
# UTF-8 console
# ──────────────────────────────────────────────────────────────
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ('utf-8', 'utf8'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

# ──────────────────────────────────────────────────────────────
# Paths
# ──────────────────────────────────────────────────────────────
ROOT_DIR     = Path(__file__).resolve().parent
WEIGHTS_PATH = ROOT_DIR / "models" / "small_best_global.pt"
TEST_DIR     = ROOT_DIR / "fixed_test_set_v2"
RESULTS_DIR  = ROOT_DIR / "outputs" / "evaluation_v2"
MANIFEST     = ROOT_DIR / "fonts" / "font_manifest.json"

CONF_THRESH  = 0.25
IOU_THRESH   = 0.45
MAX_SAMPLES  = 150    # annotated sample images to save


# ──────────────────────────────────────────────────────────────
# Levenshtein distance
# ──────────────────────────────────────────────────────────────
def levenshtein(a: list, b: list) -> int:
    la, lb = len(a), len(b)
    if la == 0: return lb
    if lb == 0: return la
    dp = list(range(lb + 1))
    for i in range(1, la + 1):
        prev = dp[:]
        dp[0] = i
        for j in range(1, lb + 1):
            cost = 0 if a[i-1] == b[j-1] else 1
            dp[j] = min(dp[j]+1, dp[j-1]+1, prev[j-1]+cost)
    return dp[lb]


def cer(pred: list, gt: list) -> float:
    """CER = levenshtein(pred, gt) / len(gt)"""
    if len(gt) == 0:
        return 0.0 if len(pred) == 0 else 1.0
    return levenshtein(pred, gt) / len(gt)


# ──────────────────────────────────────────────────────────────
# Direction-aware sequence extraction
# ──────────────────────────────────────────────────────────────
def sort_by_direction(entries: list, direction: str) -> list:
    """
    entries: list of (xc, class_name) — normalized x-center
    direction: 'RTL' or 'LTR'
    Returns sorted list of class_names.
    """
    if direction == 'RTL':
        entries.sort(key=lambda e: -e[0])   # right-to-left
    else:  # LTR
        entries.sort(key=lambda e: e[0])     # left-to-right
    return [e[1] for e in entries]


def load_gt_sequence(gt_path: Path) -> tuple:
    """
    Load ground truth sequence from ground_truth/tv2_XXXXXX.json.
    Returns (sequence: list[str], direction: str)
    """
    if not gt_path.exists():
        return [], 'RTL'
    data = json.loads(gt_path.read_text(encoding='utf-8'))
    return data.get('sequence', []), data.get('direction', 'RTL')


def load_metadata(meta_path: Path) -> dict:
    if not meta_path.exists():
        return {}
    return json.loads(meta_path.read_text(encoding='utf-8'))


def extract_predicted_sequence(result, class_names: list, direction: str) -> list:
    """
    Extract predicted character sequence from YOLO result,
    sorted according to direction.
    """
    boxes = result.boxes
    if boxes is None or len(boxes) == 0:
        return []
    entries = []
    for i in range(len(boxes)):
        cls_id = int(boxes.cls[i].item())
        xc     = boxes.xywhn[i][0].item()   # normalized x-center
        if cls_id < len(class_names):
            entries.append((xc, class_names[cls_id]))
    return sort_by_direction(entries, direction)


# ──────────────────────────────────────────────────────────────
# Confusion matrix
# ──────────────────────────────────────────────────────────────
def update_confusion_matrix(cm, result, lbl_path: Path, nc: int, iou_thresh=0.45):
    if result.boxes is None or not lbl_path.exists():
        return
    pred_boxes = result.boxes.xyxyn.cpu().numpy()
    pred_cls   = result.boxes.cls.cpu().numpy().astype(int)

    gt_entries = []
    for line in lbl_path.read_text(encoding='utf-8').splitlines():
        parts = line.strip().split()
        if len(parts) < 5:
            continue
        ci, xc, yc, bw, bh = int(parts[0]), float(parts[1]), float(parts[2]), float(parts[3]), float(parts[4])
        gt_entries.append((ci, xc-bw/2, yc-bh/2, xc+bw/2, yc+bh/2))

    matched_gt = set()
    for pi, (px1, py1, px2, py2) in enumerate(pred_boxes):
        best_iou, best_gi = 0.0, -1
        for gi, (gci, gx1, gy1, gx2, gy2) in enumerate(gt_entries):
            if gi in matched_gt:
                continue
            ix1 = max(px1, gx1); iy1 = max(py1, gy1)
            ix2 = min(px2, gx2); iy2 = min(py2, gy2)
            inter = max(0, ix2-ix1) * max(0, iy2-iy1)
            union = (px2-px1)*(py2-py1) + (gx2-gx1)*(gy2-gy1) - inter
            iou   = inter / union if union > 0 else 0.0
            if iou > best_iou:
                best_iou, best_gi = iou, gi
        if best_iou >= iou_thresh and best_gi >= 0:
            cm[gt_entries[best_gi][0], pred_cls[pi]] += 1
            matched_gt.add(best_gi)


# ──────────────────────────────────────────────────────────────
# Visualization
# ──────────────────────────────────────────────────────────────
def save_confusion_matrix_png(cm, class_names, path):
    n      = len(class_names)
    cell   = 28
    margin = 120
    size   = n * cell + margin
    img    = np.ones((size, size, 3), dtype=np.uint8) * 30
    row_sum = cm.sum(axis=1, keepdims=True).astype(float)
    row_sum[row_sum == 0] = 1
    cm_norm = (cm / row_sum * 255).astype(np.uint8)
    font = cv2.FONT_HERSHEY_SIMPLEX
    for i in range(n):
        for j in range(n):
            val   = cm_norm[i, j]
            color = (int(val*0.1), int(val*0.6), int(val))
            cv2.rectangle(img, (margin+j*cell, margin+i*cell),
                          (margin+j*cell+cell-1, margin+i*cell+cell-1), color, -1)
    for i, name in enumerate(class_names):
        cv2.putText(img, name[:4], (2, margin+i*cell+cell//2+4), font, 0.28, (220,220,220), 1)
        cv2.putText(img, name[:4], (margin+i*cell+2, margin-4), font, 0.28, (220,220,220), 1)
    cv2.putText(img, "Predicted ->", (margin, margin-20), font, 0.5, (200,200,80), 1)
    cv2.putText(img, "GT v",         (2, margin-20),      font, 0.45,(200,200,80), 1)
    cv2.imwrite(str(path), img)


def save_per_class_bar(per_class, path):
    names  = list(per_class.keys())
    ap50s  = [per_class[n].get('ap50', 0.0) for n in names]
    n      = len(names)
    bar_h, margin, img_w = 22, 100, 500
    img_h  = n * bar_h + margin
    img    = np.ones((img_h, img_w, 3), dtype=np.uint8) * 25
    max_v  = max(ap50s) if any(ap50s) else 1.0
    font   = cv2.FONT_HERSHEY_SIMPLEX
    for i, (name, val) in enumerate(zip(names, ap50s)):
        y       = margin + i * bar_h
        bar_len = int((val / max_v) * (img_w - margin - 60))
        hue     = int(val * 60)
        color   = (20, 180-hue, 40+hue)
        cv2.rectangle(img, (margin, y), (margin+bar_len, y+bar_h-3), color, -1)
        cv2.putText(img, name, (2, y+bar_h-7), font, 0.38, (200,200,200), 1)
        cv2.putText(img, f"{val:.3f}", (margin+bar_len+4, y+bar_h-7), font, 0.38, (200,200,200), 1)
    cv2.putText(img, "Per-Class AP@50 (V2)", (10, 20), font, 0.55, (80,200,200), 1)
    cv2.imwrite(str(path), img)


# ──────────────────────────────────────────────────────────────
# OCR metrics helper
# ──────────────────────────────────────────────────────────────
def compute_ocr_metrics(records: list) -> dict:
    """
    records: list of {'cer': float, 'edit': int, 'exact': bool}
    """
    if not records:
        return {}
    cers   = [r['cer']   for r in records]
    edits  = [r['edit']  for r in records]
    exacts = [r['exact'] for r in records]
    return {
        'n':            len(records),
        'cer_mean':     float(np.mean(cers)),
        'cer_median':   float(np.median(cers)),
        'cer_worst':    float(np.max(cers)),
        'edit_mean':    float(np.mean(edits)),
        'edit_median':  float(np.median(edits)),
        'exact_count':  sum(exacts),
        'exact_acc':    sum(exacts) / len(exacts),
    }


# ──────────────────────────────────────────────────────────────
# Main evaluation
# ──────────────────────────────────────────────────────────────
def run_evaluation(weights: Path, test_dir: Path, results_dir: Path,
                   conf: float, iou: float):
    results_dir.mkdir(parents=True, exist_ok=True)
    (results_dir / "annotated_samples").mkdir(exist_ok=True)

    print("\n" + "="*60)
    print("  Safaitic OCR — Evaluation V2")
    print(f"  Model   : {weights}")
    print(f"  Test set: {test_dir}")
    print(f"  Output  : {results_dir}")
    print(f"  Conf    : {conf}  IoU: {iou}")
    print("="*60)

    # ── Load resources ──────────────────────────────────────────
    with open(MANIFEST, 'r', encoding='utf-8') as f:
        manifest = json.load(f)
    class_names = [c['glyph_name'] for c in manifest['class_order']]
    nc = len(class_names)

    model = YOLO(str(weights))

    # ── 1. YOLO validation (mAP, P, R) ─────────────────────────
    print("\n[1/4] Running YOLO validation pass...")
    dataset_yaml = test_dir / "dataset.yaml"
    # Ensure yaml has required keys for Ultralytics
    yaml_txt = (
        f"path: {test_dir.as_posix()}\n"
        f"train: images\nval: images\ntest: images\n"
        f"nc: {nc}\nnames: {class_names}\n"
    )
    dataset_yaml.write_text(yaml_txt, encoding='utf-8')

    val_res = model.val(
        data     = str(dataset_yaml),
        split    = "val",
        imgsz    = 640,
        batch    = 16,
        conf     = conf,
        iou      = iou,
        plots    = True,
        project  = str(results_dir),
        name     = "yolo_val",
        exist_ok = True,
    )

    map50    = float(val_res.box.map50) if val_res.box.map50 is not None else 0.0
    map5095  = float(val_res.box.map)   if val_res.box.map   is not None else 0.0
    prec_all = float(val_res.box.mp)    if val_res.box.mp    is not None else 0.0
    rec_all  = float(val_res.box.mr)    if val_res.box.mr    is not None else 0.0

    per_class_metrics = {}
    try:
        for i, ci in enumerate(val_res.box.ap_class_index):
            name = class_names[int(ci)]
            per_class_metrics[name] = {
                'ap50':      float(val_res.box.ap50[i]),
                'ap50_95':   float(val_res.box.ap[i]),
                'precision': float(val_res.box.p[i]),
                'recall':    float(val_res.box.r[i]),
            }
    except Exception as e:
        print(f"  [!] Per-class metrics error: {e}")

    print(f"  mAP@50      : {map50:.4f}")
    print(f"  mAP@50-95   : {map5095:.4f}")
    print(f"  Precision   : {prec_all:.4f}")
    print(f"  Recall      : {rec_all:.4f}")

    # ── 2. OCR metrics (direction-aware) ────────────────────────
    print("\n[2/4] Computing direction-aware OCR metrics...")

    img_dir  = test_dir / "images"
    lbl_dir  = test_dir / "labels"
    meta_dir = test_dir / "metadata"
    gt_dir   = test_dir / "ground_truth"

    image_paths = sorted(img_dir.glob("*.jpg"))
    total       = len(image_paths)
    print(f"  Images found: {total}")

    cm = np.zeros((nc, nc), dtype=np.int64)

    # Accumulators
    all_records  = []
    rtl_records  = []
    ltr_records  = []
    level_records = defaultdict(list)

    sample_saved = 0
    t0 = time.time()

    batch_size = 32
    for batch_start in range(0, total, batch_size):
        batch_paths = image_paths[batch_start: batch_start + batch_size]

        batch_results = model(
            [str(p) for p in batch_paths],
            conf    = conf,
            iou     = iou,
            imgsz   = 640,
            verbose = False,
        )

        for img_path, result in zip(batch_paths, batch_results):
            stem     = img_path.stem   # e.g. tv2_000001
            lbl_path  = lbl_dir  / f"{stem}.txt"
            meta_path = meta_dir / f"{stem}.json"
            gt_path   = gt_dir   / f"{stem}.json"

            # Load direction from metadata (NOT from raw YOLO output)
            meta      = load_metadata(meta_path)
            direction = meta.get('direction', 'RTL')
            level     = meta.get('level', 'B')

            # Ground truth sequence (sorted by direction)
            gt_seq, _ = load_gt_sequence(gt_path)

            # Predicted sequence — sorted by direction from metadata
            pred_seq = extract_predicted_sequence(result, class_names, direction)

            # OCR metrics
            edit_d    = levenshtein(pred_seq, gt_seq)
            cer_score = cer(pred_seq, gt_seq)
            exact     = (pred_seq == gt_seq)

            rec = {'cer': cer_score, 'edit': edit_d, 'exact': exact}
            all_records.append(rec)
            level_records[level].append(rec)
            if direction == 'RTL':
                rtl_records.append(rec)
            else:
                ltr_records.append(rec)

            # Confusion matrix
            update_confusion_matrix(cm, result, lbl_path, nc, iou)

            # Annotated sample
            if sample_saved < MAX_SAMPLES:
                ann = result.plot()
                cv2.imwrite(str(results_dir / "annotated_samples" / img_path.name), ann)
                sample_saved += 1

        done = min(batch_start + batch_size, total)
        print(f"  Processed {done}/{total}  [{time.time()-t0:.1f}s]")

    # ── 3. Aggregate metrics ────────────────────────────────────
    print("\n[3/4] Aggregating metrics...")

    metrics_all = compute_ocr_metrics(all_records)
    metrics_rtl = compute_ocr_metrics(rtl_records)
    metrics_ltr = compute_ocr_metrics(ltr_records)
    metrics_lvl = {lvl: compute_ocr_metrics(recs) for lvl, recs in level_records.items()}

    def print_ocr(label, m):
        if not m:
            print(f"  {label}: no data")
            return
        print(f"  {label} (n={m['n']}):")
        print(f"    CER avg={m['cer_mean']*100:.2f}%  median={m['cer_median']*100:.2f}%  worst={m['cer_worst']*100:.2f}%")
        print(f"    Exact Match: {m['exact_count']}/{m['n']} = {m['exact_acc']*100:.2f}%")
        print(f"    Edit Distance avg={m['edit_mean']:.2f}  median={m['edit_median']:.2f}")

    print()
    print_ocr("ALL", metrics_all)
    print_ocr("RTL", metrics_rtl)
    print_ocr("LTR", metrics_ltr)
    for lvl in ['A','B','C']:
        if lvl in metrics_lvl:
            print_ocr(f"Level {lvl}", metrics_lvl[lvl])

    # ── 4. Save outputs ─────────────────────────────────────────
    print("\n[4/4] Saving outputs...")

    # Confusion matrix
    save_confusion_matrix_png(cm, class_names, results_dir/"confusion_matrix.png")
    print("[+] confusion_matrix.png saved")

    # Per-class bar chart
    if per_class_metrics:
        save_per_class_bar(per_class_metrics, results_dir/"pr_summary.png")
        print("[+] pr_summary.png saved")

    # Per-class CSV
    csv_path = results_dir / "per_class_metrics.csv"
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['class','ap50','ap50_95','precision','recall'])
        writer.writeheader()
        for name, m in per_class_metrics.items():
            writer.writerow({'class': name, **m})
    print(f"[+] per_class_metrics.csv saved")

    # Full metrics JSON
    full_metrics = {
        'model':      str(weights),
        'test_dir':   str(test_dir),
        'timestamp':  datetime.now().isoformat(),
        'conf':       conf,
        'iou':        iou,
        'total_images': total,
        'yolo': {
            'map50':     map50,
            'map50_95':  map5095,
            'precision': prec_all,
            'recall':    rec_all,
        },
        'ocr_all':    metrics_all,
        'ocr_rtl':    metrics_rtl,
        'ocr_ltr':    metrics_ltr,
        'ocr_levels': metrics_lvl,
    }
    (results_dir / "full_metrics.json").write_text(
        json.dumps(full_metrics, indent=2, ensure_ascii=False), encoding='utf-8')
    print("[+] full_metrics.json saved")

    # ── Markdown Report ─────────────────────────────────────────
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    report = f"""# Safaitic OCR — Evaluation V2 Report
Generated: {now}
Model: `{weights}`
Test set: `{test_dir}` ({total} images)
Conf threshold: {conf}  |  IoU threshold: {iou}

---

## YOLO Detection Metrics
| Metric | Value |
|---|---|
| **mAP@50** | **{map50:.4f}** ({map50*100:.2f}%) |
| **mAP@50-95** | **{map5095:.4f}** ({map5095*100:.2f}%) |
| Precision | {prec_all:.4f} ({prec_all*100:.2f}%) |
| Recall | {rec_all:.4f} ({rec_all*100:.2f}%) |

---

## OCR Sequence Metrics (Direction-Aware)

### All Images (n={metrics_all.get('n',0)})
| Metric | Value |
|---|---|
| CER (mean) | **{metrics_all.get('cer_mean',0)*100:.2f}%** |
| CER (median) | {metrics_all.get('cer_median',0)*100:.2f}% |
| CER (worst) | {metrics_all.get('cer_worst',0)*100:.2f}% |
| Exact Match | **{metrics_all.get('exact_acc',0)*100:.2f}%** ({metrics_all.get('exact_count',0)}/{metrics_all.get('n',0)}) |
| Edit Distance (mean) | {metrics_all.get('edit_mean',0):.2f} |

### RTL Images (n={metrics_rtl.get('n',0)})
| Metric | Value |
|---|---|
| CER (mean) | **{metrics_rtl.get('cer_mean',0)*100:.2f}%** |
| Exact Match | **{metrics_rtl.get('exact_acc',0)*100:.2f}%** |

### LTR Images (n={metrics_ltr.get('n',0)})
| Metric | Value |
|---|---|
| CER (mean) | **{metrics_ltr.get('cer_mean',0)*100:.2f}%** |
| Exact Match | **{metrics_ltr.get('exact_acc',0)*100:.2f}%** |

"""
    for lvl in ['A','B','C']:
        m = metrics_lvl.get(lvl, {})
        if m:
            report += f"""### Level {lvl} (n={m.get('n',0)})
| CER | Exact Match | Edit Distance |
|---|---|---|
| {m.get('cer_mean',0)*100:.2f}% | {m.get('exact_acc',0)*100:.2f}% | {m.get('edit_mean',0):.2f} |

"""

    report += f"""---

## Files
- `confusion_matrix.png`
- `pr_summary.png`
- `per_class_metrics.csv`
- `full_metrics.json`
- `annotated_samples/` ({sample_saved} images)

## Methodology Notes
- Ground Truth sorted by **direction from metadata** (not YOLO order)
- Predicted sequence sorted by **direction from metadata**
- RTL: x_center descending | LTR: x_center ascending
- CER = Levenshtein(pred, gt) / len(gt)
- Exact Match = (pred_sequence == gt_sequence) after direction-sorting
"""
    (results_dir / "full_report.md").write_text(report, encoding='utf-8')
    print("[+] full_report.md saved")

    # ── Final summary ───────────────────────────────────────────
    print("\n" + "="*60)
    print("  EVALUATION V2 COMPLETE")
    print("="*60)
    print(f"  mAP@50        : {map50:.4f}  ({map50*100:.2f}%)")
    print(f"  mAP@50-95     : {map5095:.4f}  ({map5095*100:.2f}%)")
    print(f"  Precision     : {prec_all:.4f}")
    print(f"  Recall        : {rec_all:.4f}")
    print(f"  CER (all)     : {metrics_all.get('cer_mean',0)*100:.2f}%")
    print(f"  CER (RTL)     : {metrics_rtl.get('cer_mean',0)*100:.2f}%")
    print(f"  CER (LTR)     : {metrics_ltr.get('cer_mean',0)*100:.2f}%")
    print(f"  Exact Match   : {metrics_all.get('exact_acc',0)*100:.2f}%")
    print(f"  Edit Distance : {metrics_all.get('edit_mean',0):.2f}")
    print(f"  Results in    : {results_dir}")
    print("="*60)


# ──────────────────────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Safaitic OCR Evaluation V2")
    parser.add_argument("--weights",  default=str(WEIGHTS_PATH))
    parser.add_argument("--test-dir", default=str(TEST_DIR))
    parser.add_argument("--conf",     type=float, default=CONF_THRESH)
    parser.add_argument("--iou",      type=float, default=IOU_THRESH)
    args = parser.parse_args()

    run_evaluation(
        weights     = Path(args.weights),
        test_dir    = Path(args.test_dir),
        results_dir = RESULTS_DIR,
        conf        = args.conf,
        iou         = args.iou,
    )
