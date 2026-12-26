"""
evaluate_model.py
=================
نظام التقييم الشامل لنموذج Safaitic OCR (YOLOv8)

المقاييس المدعومة:
  ─── YOLO Detection ───
  • mAP@50
  • mAP@50-95
  • Precision
  • Recall
  • Confusion Matrix
  • Precision-Recall Curves

  ─── OCR Sequence ───
  • CER  (Character Error Rate)
  • Exact Match Accuracy
  • Average Edit Distance (Levenshtein)

المخرجات:
  outputs/evaluation_results/
  ├── confusion_matrix.png
  ├── pr_curve.png
  ├── per_class_metrics.csv
  ├── sequence_metrics.json
  ├── full_report.md
  └── annotated_samples/  (100 random annotated images)
"""

import os
import json
import csv
import shutil
import argparse
import time
from pathlib import Path
from datetime import datetime

import cv2
import numpy as np
from ultralytics import YOLO

# ──────────────────────────────────────────────────────────────
# Paths
# ──────────────────────────────────────────────────────────────
ROOT_DIR     = Path(__file__).resolve().parent
WEIGHTS_PATH = ROOT_DIR / "models" / "small_best_global.pt"
TEST_DIR     = ROOT_DIR / "full_test_set"
RESULTS_DIR  = ROOT_DIR / "outputs" / "evaluation_results"
MANIFEST     = ROOT_DIR / "fonts" / "font_manifest.json"
CONF_THRESH  = 0.25
IOU_THRESH   = 0.45
MAX_SAMPLES  = 100       # annotated samples to save


# ──────────────────────────────────────────────────────────────
# Levenshtein (edit) distance — pure Python, no deps
# ──────────────────────────────────────────────────────────────
def levenshtein(a: list, b: list) -> int:
    """Compute edit distance between two lists of tokens."""
    la, lb = len(a), len(b)
    if la == 0: return lb
    if lb == 0: return la
    dp = list(range(lb + 1))
    for i in range(1, la + 1):
        prev = dp[:]
        dp[0] = i
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev[j - 1] + cost)
    return dp[lb]


def cer(pred: list, gt: list) -> float:
    """Character Error Rate = edit_distance / len(gt)."""
    if len(gt) == 0:
        return 0.0 if len(pred) == 0 else 1.0
    return levenshtein(pred, gt) / len(gt)


# ──────────────────────────────────────────────────────────────
# Ground-truth loader
# ──────────────────────────────────────────────────────────────
def load_ground_truth_sequence(label_path: Path, class_names: list) -> list:
    """
    Read YOLO label file and return the character sequence sorted
    left-to-right by x-center (RTL scripts read right-to-left,
    but we evaluate the detection order as rendered).
    Returns list of class names (strings).
    """
    if not label_path.exists():
        return []
    entries = []
    for line in label_path.read_text(encoding="utf-8").splitlines():
        parts = line.strip().split()
        if len(parts) < 5:
            continue
        cls_id = int(parts[0])
        x_c    = float(parts[1])
        entries.append((x_c, class_names[cls_id]))
    # Sort right-to-left (Safaitic is RTL)
    entries.sort(key=lambda e: -e[0])
    return [e[1] for e in entries]


def load_predicted_sequence(result, class_names: list) -> list:
    """
    Extract detected characters sorted right-to-left by x-center.
    result: ultralytics Results object for one image.
    """
    boxes = result.boxes
    if boxes is None or len(boxes) == 0:
        return []
    entries = []
    for i in range(len(boxes)):
        cls_id = int(boxes.cls[i].item())
        x_c    = boxes.xywhn[i][0].item()  # normalized x-center
        entries.append((x_c, class_names[cls_id]))
    entries.sort(key=lambda e: -e[0])
    return [e[1] for e in entries]


# ──────────────────────────────────────────────────────────────
# Plotting helpers
# ──────────────────────────────────────────────────────────────
def save_confusion_matrix_image(cm: np.ndarray, class_names: list, path: Path):
    """Render and save confusion matrix as PNG using OpenCV (no matplotlib dep)."""
    n      = len(class_names)
    cell   = 28
    margin = 120
    size   = n * cell + margin
    img    = np.ones((size, size, 3), dtype=np.uint8) * 30  # dark bg

    # Normalise per row
    row_sum = cm.sum(axis=1, keepdims=True).astype(float)
    row_sum[row_sum == 0] = 1
    cm_norm = (cm / row_sum * 255).astype(np.uint8)

    for i in range(n):
        for j in range(n):
            val   = cm_norm[i, j]
            color = (int(val * 0.1), int(val * 0.6), int(val))  # blue-ish heat
            y1    = margin + i * cell
            x1    = margin + j * cell
            cv2.rectangle(img, (x1, y1), (x1 + cell - 1, y1 + cell - 1), color, -1)

    # Class labels — tiny font
    font  = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.28
    for i, name in enumerate(class_names):
        y = margin + i * cell + cell // 2 + 4
        cv2.putText(img, name[:4], (2, y), font, scale, (220, 220, 220), 1)
        x = margin + i * cell + 2
        cv2.putText(img, name[:4], (x, margin - 4), font, scale, (220, 220, 220), 1,
                    cv2.LINE_AA)

    cv2.putText(img, "Predicted →", (margin, margin - 20), font, 0.5, (200, 200, 80), 1)
    cv2.putText(img, "GT ↓", (2, margin - 20), font, 0.45, (200, 200, 80), 1)

    cv2.imwrite(str(path), img)
    print(f"[+] Confusion matrix saved: {path}")


def save_pr_summary_image(per_class: dict, path: Path):
    """Save a horizontal bar chart of per-class AP as PNG."""
    names  = list(per_class.keys())
    ap50s  = [per_class[n].get("ap50", 0.0) for n in names]
    n      = len(names)
    bar_h  = 22
    margin = 100
    img_w  = 500
    img_h  = n * bar_h + margin
    img    = np.ones((img_h, img_w, 3), dtype=np.uint8) * 25

    max_v  = max(ap50s) if max(ap50s) > 0 else 1.0
    font   = cv2.FONT_HERSHEY_SIMPLEX

    for i, (name, val) in enumerate(zip(names, ap50s)):
        y       = margin + i * bar_h
        bar_len = int((val / max_v) * (img_w - margin - 60))
        hue     = int(val * 60)                  # green → red
        color   = (20, 180 - hue, 40 + hue)      # BGR
        cv2.rectangle(img, (margin, y), (margin + bar_len, y + bar_h - 3), color, -1)
        cv2.putText(img, name, (2, y + bar_h - 7), font, 0.38, (200, 200, 200), 1)
        cv2.putText(img, f"{val:.3f}", (margin + bar_len + 4, y + bar_h - 7),
                    font, 0.38, (200, 200, 200), 1)

    cv2.putText(img, "Per-Class AP@50", (margin, 20), font, 0.6, (80, 200, 200), 1)
    cv2.imwrite(str(path), img)
    print(f"[+] PR summary chart saved: {path}")


# ──────────────────────────────────────────────────────────────
# Main evaluation
# ──────────────────────────────────────────────────────────────
def run_evaluation(weights: Path, test_dir: Path, results_dir: Path):
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "annotated_samples").mkdir(exist_ok=True)

    print("\n" + "=" * 60)
    print("  Safaitic OCR — Model Evaluation")
    print(f"  Model   : {weights}")
    print(f"  Test set: {test_dir}")
    print(f"  Output  : {results_dir}")
    print("=" * 60)

    # Load class names
    with open(MANIFEST, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    class_names = [c["glyph_name"] for c in manifest["class_order"]]
    nc = len(class_names)

    # ── 1. YOLO validation pass (mAP, P, R) ──────────────────
    print("\n[1/4] Running YOLO validation (mAP, P, R)...")
    model = YOLO(str(weights))

    dataset_yaml = test_dir / "dataset.yaml"
    # Ultralytics requires 'train' and 'val' keys even when using split='test'.
    # We point both train and val to the test images as a workaround.
    yaml_txt = (
        f"path: {test_dir.as_posix()}\n"
        f"train: images/test\n"
        f"val: images/test\n"
        f"test: images/test\n"
        f"nc: {nc}\n"
        f"names: {class_names}\n"
    )
    dataset_yaml.write_text(yaml_txt, encoding="utf-8")

    val_results = model.val(
        data   = str(dataset_yaml),
        split  = "val",          # points to images/test via yaml
        imgsz  = 640,
        batch  = 16,
        conf   = CONF_THRESH,
        iou    = IOU_THRESH,
        save_json  = False,
        plots  = True,
        project= str(results_dir),
        name   = "yolo_val",
        exist_ok = True,
    )

    map50    = float(val_results.box.map50)   if val_results.box.map50   is not None else 0.0
    map5095  = float(val_results.box.map)     if val_results.box.map     is not None else 0.0
    prec_all = float(val_results.box.mp)      if val_results.box.mp      is not None else 0.0
    rec_all  = float(val_results.box.mr)      if val_results.box.mr      is not None else 0.0

    # Per-class AP50 from ap_class_index + ap50 arrays
    per_class_metrics = {}
    try:
        ap50_per  = val_results.box.ap50
        ap_per    = val_results.box.ap
        cls_idx   = val_results.box.ap_class_index
        p_per     = val_results.box.p
        r_per     = val_results.box.r
        for i, ci in enumerate(cls_idx):
            name = class_names[int(ci)]
            per_class_metrics[name] = {
                "ap50"     : float(ap50_per[i]),
                "ap50_95"  : float(ap_per[i]),
                "precision": float(p_per[i]),
                "recall"   : float(r_per[i]),
            }
    except Exception as e:
        print(f"  [!] Could not extract per-class metrics: {e}")

    print(f"  mAP@50      : {map50:.4f}")
    print(f"  mAP@50-95   : {map5095:.4f}")
    print(f"  Precision   : {prec_all:.4f}")
    print(f"  Recall      : {rec_all:.4f}")

    # ── 2. Confusion matrix & OCR metrics ────────────────────
    print("\n[2/4] Computing Confusion Matrix & OCR sequence metrics...")

    test_img_dir  = test_dir / "images" / "test"
    test_lbl_dir  = test_dir / "labels" / "test"
    image_paths   = sorted(list(test_img_dir.glob("*.jpg")) + list(test_img_dir.glob("*.png")))

    if not image_paths:
        print(f"  [!] No test images found in {test_img_dir}")
        return

    # Confusion matrix (nc × nc)
    cm = np.zeros((nc, nc), dtype=np.int64)

    # OCR metrics accumulators
    cer_scores     = []
    exact_matches  = 0
    edit_distances = []
    total_images   = len(image_paths)

    sample_saved   = 0
    t0             = time.time()

    batch_size = 32
    for batch_start in range(0, total_images, batch_size):
        batch_paths = image_paths[batch_start: batch_start + batch_size]
        batch_str   = [str(p) for p in batch_paths]

        batch_results = model(
            batch_str,
            conf    = CONF_THRESH,
            iou     = IOU_THRESH,
            imgsz   = 640,
            verbose = False,
        )

        for img_path, result in zip(batch_paths, batch_results):
            lbl_path = test_lbl_dir / img_path.with_suffix(".txt").name

            gt_seq   = load_ground_truth_sequence(lbl_path, class_names)
            pred_seq = load_predicted_sequence(result, class_names)

            # OCR metrics
            edit_d = levenshtein(pred_seq, gt_seq)
            edit_distances.append(edit_d)
            cer_scores.append(cer(pred_seq, gt_seq))
            if pred_seq == gt_seq:
                exact_matches += 1

            # Confusion matrix — match predicted classes to GT by IoU
            if result.boxes is not None and lbl_path.exists():
                img_h, img_w = result.orig_shape
                pred_boxes  = result.boxes.xyxyn.cpu().numpy()  # normalized
                pred_cls    = result.boxes.cls.cpu().numpy().astype(int)

                gt_entries = []
                for line in lbl_path.read_text(encoding="utf-8").splitlines():
                    parts = line.strip().split()
                    if len(parts) < 5:
                        continue
                    ci, xc, yc, bw, bh = int(parts[0]), float(parts[1]), float(parts[2]), float(parts[3]), float(parts[4])
                    x1 = xc - bw / 2; y1 = yc - bh / 2
                    x2 = xc + bw / 2; y2 = yc + bh / 2
                    gt_entries.append((ci, x1, y1, x2, y2))

                matched_gt = set()
                for pi, (px1, py1, px2, py2) in enumerate(pred_boxes):
                    best_iou, best_gi = 0.0, -1
                    for gi, (gci, gx1, gy1, gx2, gy2) in enumerate(gt_entries):
                        if gi in matched_gt:
                            continue
                        ix1 = max(px1, gx1); iy1 = max(py1, gy1)
                        ix2 = min(px2, gx2); iy2 = min(py2, gy2)
                        iw  = max(0, ix2 - ix1)
                        ih  = max(0, iy2 - iy1)
                        inter = iw * ih
                        union = (px2-px1)*(py2-py1) + (gx2-gx1)*(gy2-gy1) - inter
                        iou   = inter / union if union > 0 else 0.0
                        if iou > best_iou:
                            best_iou = iou
                            best_gi  = gi
                    if best_iou >= 0.45 and best_gi >= 0:
                        gt_ci = gt_entries[best_gi][0]
                        pr_ci = pred_cls[pi]
                        cm[gt_ci, pr_ci] += 1
                        matched_gt.add(best_gi)

            # Save annotated samples
            if sample_saved < MAX_SAMPLES:
                ann_img = result.plot()
                out_p   = results_dir / "annotated_samples" / img_path.name
                cv2.imwrite(str(out_p), ann_img)
                sample_saved += 1

        elapsed = time.time() - t0
        done    = min(batch_start + batch_size, total_images)
        print(f"  Processed {done}/{total_images} images  [{elapsed:.1f}s]")

    # ── 3. Aggregate OCR metrics ──────────────────────────────
    mean_cer   = float(np.mean(cer_scores))   if cer_scores   else 0.0
    mean_edit  = float(np.mean(edit_distances)) if edit_distances else 0.0
    exact_acc  = exact_matches / total_images if total_images > 0 else 0.0

    print(f"\n  CER (avg)              : {mean_cer:.4f}  ({mean_cer*100:.2f}%)")
    print(f"  Exact Match Accuracy   : {exact_acc:.4f}  ({exact_acc*100:.2f}%)")
    print(f"  Avg Edit Distance      : {mean_edit:.2f}")
    print(f"  Total images evaluated : {total_images}")

    # ── 4. Save outputs ───────────────────────────────────────
    print("\n[3/4] Saving outputs...")

    # Confusion matrix PNG
    cm_path = results_dir / "confusion_matrix.png"
    save_confusion_matrix_image(cm, class_names, cm_path)

    # PR summary chart
    if per_class_metrics:
        pr_path = results_dir / "pr_curve_summary.png"
        save_pr_summary_image(per_class_metrics, pr_path)

    # Per-class CSV
    csv_path = results_dir / "per_class_metrics.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["class", "ap50", "ap50_95", "precision", "recall"])
        writer.writeheader()
        for name, m in per_class_metrics.items():
            writer.writerow({"class": name, **m})
    print(f"[+] Per-class CSV saved: {csv_path}")

    # Sequence metrics JSON
    seq_metrics = {
        "cer"               : mean_cer,
        "exact_match_acc"   : exact_acc,
        "avg_edit_distance" : mean_edit,
        "total_images"      : total_images,
        "exact_matches"     : exact_matches,
    }
    seq_path = results_dir / "sequence_metrics.json"
    seq_path.write_text(json.dumps(seq_metrics, indent=2), encoding="utf-8")
    print(f"[+] Sequence metrics saved: {seq_path}")

    # ── Full Markdown Report ──────────────────────────────────
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    report = f"""# Safaitic OCR — Evaluation Report
Generated: {now}

## Model
- Weights: `{weights}`

## Test Set
- Total images: **{total_images}**
- Distribution: A (30%) · B (50%) · C (20%)

## Detection Metrics (YOLO)
| Metric | Value |
|---|---|
| mAP@50 | **{map50:.4f}** |
| mAP@50-95 | **{map5095:.4f}** |
| Precision | {prec_all:.4f} |
| Recall | {rec_all:.4f} |

## OCR Sequence Metrics
| Metric | Value |
|---|---|
| CER (Character Error Rate) | **{mean_cer*100:.2f}%** |
| Exact Match Accuracy | **{exact_acc*100:.2f}%** |
| Avg Edit Distance | {mean_edit:.2f} |

## Per-Class AP@50 (Top 5 best)
"""
    if per_class_metrics:
        sorted_cls = sorted(per_class_metrics.items(), key=lambda x: -x[1]["ap50"])
        report += "| Class | AP@50 | AP@50-95 | P | R |\n|---|---|---|---|---|\n"
        for name, m in sorted_cls[:10]:
            report += f"| {name} | {m['ap50']:.3f} | {m['ap50_95']:.3f} | {m['precision']:.3f} | {m['recall']:.3f} |\n"

    report += f"""
## Output Files
- `confusion_matrix.png` — Confusion matrix
- `pr_curve_summary.png` — Per-class AP@50 bar chart
- `per_class_metrics.csv` — Full per-class table
- `sequence_metrics.json` — OCR metrics
- `annotated_samples/` — {sample_saved} annotated sample images
"""
    rpt_path = results_dir / "full_report.md"
    rpt_path.write_text(report, encoding="utf-8")
    print(f"[+] Full report saved: {rpt_path}")

    print("\n[4/4] Done! ✓")
    print("=" * 60)
    print(f"  mAP@50        : {map50:.4f}")
    print(f"  mAP@50-95     : {map5095:.4f}")
    print(f"  CER           : {mean_cer*100:.2f}%")
    print(f"  Exact Match   : {exact_acc*100:.2f}%")
    print(f"  Edit Distance : {mean_edit:.2f}")
    print("=" * 60)
    print(f"  Results in: {results_dir}")


# ──────────────────────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate Safaitic OCR model comprehensively")
    parser.add_argument("--weights",  type=str, default=str(WEIGHTS_PATH),
                        help="Path to model weights (.pt)")
    parser.add_argument("--test-dir", type=str, default=str(TEST_DIR),
                        help="Path to test dataset directory")
    parser.add_argument("--conf",     type=float, default=CONF_THRESH,
                        help="Confidence threshold (default: 0.25)")
    parser.add_argument("--iou",      type=float, default=IOU_THRESH,
                        help="IoU threshold (default: 0.45)")
    args = parser.parse_args()

    CONF_THRESH = args.conf
    IOU_THRESH  = args.iou

    run_evaluation(
        weights     = Path(args.weights),
        test_dir    = Path(args.test_dir),
        results_dir = RESULTS_DIR,
    )
