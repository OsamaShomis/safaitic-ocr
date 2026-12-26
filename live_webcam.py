"""
live_webcam.py
==============
عرض حي (Real-Time) لنموذج Safaitic OCR عبر كاميرا الويب.

الوظائف:
  - يلتقط الإطارات من الكاميرا في الوقت الفعلي
  - يشغّل نموذج YOLOv8 على كل إطار
  - يرسم Bounding Boxes + اسم الحرف + الثقة
  - يعرض تسلسل الحروف المكتشفة (RTL) في شريط سفلي
  - يعرض FPS وعدد الحروف المكتشفة في الوقت الفعلي

التحكم:
  q          — إنهاء البرنامج
  s          — حفظ screenshot لحظي
  + / -      — رفع/خفض عتبة الثقة (Confidence Threshold)
  c          — مسح الشاشة (clear)
  SPACE      — تجميد الإطار (freeze/resume)

الاستخدام:
  python live_webcam.py
  python live_webcam.py --weights models/small_best_global.pt --camera 0 --conf 0.3
"""

import cv2
import time
import argparse
import json
from pathlib import Path
from datetime import datetime

# ──────────────────────────────────────────────────────────────
# Configuration
# ──────────────────────────────────────────────────────────────
ROOT_DIR     = Path(__file__).resolve().parent
WEIGHTS_PATH = ROOT_DIR / "models" / "small_best_global.pt"
MANIFEST     = ROOT_DIR / "fonts" / "font_manifest.json"
SCREENSHOTS  = ROOT_DIR / "outputs" / "webcam_screenshots"

WINDOW_NAME  = "Safaitic OCR — Live Webcam"
CONF_THRESH  = 0.30
IOU_THRESH   = 0.45
CAMERA_ID    = 0
IMGSZ        = 640

# Display colours (BGR)
COL_BOX      = (0, 220, 120)    # green for bounding box
COL_TEXT     = (20,  20,  20)   # dark for label text bg
COL_LABEL    = (255, 255, 255)  # white text
COL_SEQ_BG   = (20,  20,  20)  # sequence panel bg
COL_SEQ_TXT  = (0,  210, 255)  # cyan for sequence text
COL_FPS      = (180, 255, 80)   # yellow-green for FPS
COL_WARN     = (0,   80, 220)   # orange for warnings


def draw_bounding_boxes(frame: "np.ndarray", result, class_names: list,
                        conf_threshold: float) -> list:
    """
    Draw detection boxes on frame. Returns sorted character sequence (RTL).
    """
    import numpy as np
    detections = []

    boxes = result.boxes
    if boxes is None or len(boxes) == 0:
        return []

    h, w = frame.shape[:2]

    for i in range(len(boxes)):
        conf   = float(boxes.conf[i].item())
        if conf < conf_threshold:
            continue
        cls_id = int(boxes.cls[i].item())
        name   = class_names[cls_id] if cls_id < len(class_names) else str(cls_id)
        x1, y1, x2, y2 = [int(v) for v in boxes.xyxy[i].tolist()]
        x_c    = (x1 + x2) / 2 / w

        detections.append((x_c, name, conf, x1, y1, x2, y2))

        # Box
        cv2.rectangle(frame, (x1, y1), (x2, y2), COL_BOX, 2)

        # Label background
        label = f"{name} {conf:.2f}"
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        lbl_y1 = max(y1 - th - 8, 0)
        cv2.rectangle(frame, (x1, lbl_y1), (x1 + tw + 6, y1), COL_BOX, -1)
        cv2.putText(frame, label, (x1 + 3, y1 - 4),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, COL_TEXT, 1, cv2.LINE_AA)

    # Sort RTL (right-to-left by x_center descending)
    detections.sort(key=lambda d: -d[0])
    return detections


def draw_sequence_panel(frame: "np.ndarray", detections: list, conf_thresh: float,
                        fps: float, frozen: bool):
    """
    Draw semi-transparent bottom panel with character sequence + stats.
    """
    import numpy as np
    h, w = frame.shape[:2]
    panel_h = 80
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, h - panel_h), (w, h), (15, 15, 15), -1)
    cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)

    # Character sequence line
    seq_str = " → ".join([d[1] for d in detections]) if detections else "(No detections)"
    cv2.putText(frame, seq_str, (10, h - panel_h + 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, COL_SEQ_TXT, 1, cv2.LINE_AA)

    # Stats line
    n_det    = len(detections)
    freeze_s = " | ❚❚ FROZEN" if frozen else ""
    stats    = f"FPS: {fps:.1f} | Detections: {n_det} | Conf≥{conf_thresh:.2f}{freeze_s}"
    cv2.putText(frame, stats, (10, h - panel_h + 55),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, COL_FPS, 1, cv2.LINE_AA)

    # Controls hint (top-left corner)
    hint = "q=quit  s=save  +/-=conf  SPACE=freeze"
    cv2.putText(frame, hint, (10, 22),
                cv2.FONT_HERSHEY_SIMPLEX, 0.42, (160, 160, 160), 1, cv2.LINE_AA)


def run_live(weights: Path, camera_id: int, conf: float):
    import numpy as np
    from ultralytics import YOLO

    SCREENSHOTS.mkdir(parents=True, exist_ok=True)

    # Load class names
    with open(MANIFEST, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    class_names = [c["glyph_name"] for c in manifest["class_order"]]

    print(f"\n[*] Loading model: {weights}")
    model = YOLO(str(weights))
    print(f"[*] Model loaded: {len(class_names)} classes")
    print(f"[*] Opening camera {camera_id}...")

    cap = cv2.VideoCapture(camera_id)
    if not cap.isOpened():
        print(f"[!] ERROR: Cannot open camera {camera_id}.")
        print("    Try a different --camera index (e.g. 1, 2).")
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    cap.set(cv2.CAP_PROP_FPS,          30)

    cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WINDOW_NAME, 1280, 720)

    print(f"\n[*] Live stream started. Controls:")
    print(f"    q = quit | s = save screenshot | +/- = confidence | SPACE = freeze")

    conf_thresh = conf
    frozen      = False
    frozen_frame = None
    fps         = 0.0
    frame_count = 0
    t_start     = time.time()

    while True:
        if not frozen:
            ret, frame = cap.read()
            if not ret:
                print("[!] Camera read error. Retrying...")
                time.sleep(0.05)
                continue

            # ── Run inference ──
            t0 = time.time()
            results = model(frame, imgsz=IMGSZ, conf=conf_thresh,
                            iou=IOU_THRESH, verbose=False)
            t1 = time.time()

            # FPS (rolling)
            frame_count += 1
            elapsed = t1 - t_start
            fps = frame_count / elapsed if elapsed > 0 else 0.0

            # ── Draw on frame ──
            detections = draw_bounding_boxes(frame, results[0], class_names, conf_thresh)
            draw_sequence_panel(frame, detections, conf_thresh, fps, frozen)

            frozen_frame = frame.copy()  # keep last processed frame for screenshot
        else:
            frame = frozen_frame.copy() if frozen_frame is not None else np.zeros((720, 1280, 3), np.uint8)
            draw_sequence_panel(frame, [], conf_thresh, fps, frozen)

        cv2.imshow(WINDOW_NAME, frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            print("\n[*] Quit requested. Exiting...")
            break
        elif key == ord('s'):
            ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
            path = SCREENSHOTS / f"screenshot_{ts}.jpg"
            cv2.imwrite(str(path), frozen_frame if frozen_frame is not None else frame)
            print(f"[+] Screenshot saved: {path}")
        elif key == ord('+') or key == ord('='):
            conf_thresh = min(0.95, conf_thresh + 0.05)
            print(f"[*] Confidence: {conf_thresh:.2f}")
        elif key == ord('-') or key == ord('_'):
            conf_thresh = max(0.05, conf_thresh - 0.05)
            print(f"[*] Confidence: {conf_thresh:.2f}")
        elif key == 32:  # SPACE
            frozen = not frozen
            print(f"[*] {'FROZEN' if frozen else 'RESUMED'}")

    cap.release()
    cv2.destroyAllWindows()
    print("[*] Webcam session ended.")


# ──────────────────────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Safaitic OCR — Live Webcam Demo")
    parser.add_argument("--weights", type=str, default=str(WEIGHTS_PATH),
                        help="Path to model weights (.pt)")
    parser.add_argument("--camera",  type=int, default=CAMERA_ID,
                        help="Camera device index (default: 0)")
    parser.add_argument("--conf",    type=float, default=CONF_THRESH,
                        help="Confidence threshold (default: 0.30)")
    parser.add_argument("--iou",     type=float, default=IOU_THRESH,
                        help="IoU threshold (default: 0.45)")
    args = parser.parse_args()

    IOU_THRESH = args.iou

    run_live(
        weights   = Path(args.weights),
        camera_id = args.camera,
        conf      = args.conf,
    )
