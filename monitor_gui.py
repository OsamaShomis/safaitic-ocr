import cv2
import numpy as np
import csv
import time
import os
import glob

def get_latest_chunk_dir():
    dirs = glob.glob("runs/small_pretraining_v1/chunk_*")
    if not dirs:
        return None
    # Sort by creation time
    dirs.sort(key=os.path.getctime, reverse=True)
    return dirs[0]

def create_monitor():
    while True:
        latest_dir = get_latest_chunk_dir()
        if latest_dir:
            labels_path = os.path.join(latest_dir, "val_batch0_labels.jpg")
            pred_path = os.path.join(latest_dir, "val_batch0_pred.jpg")
            csv_path = os.path.join(latest_dir, "results.csv")
            
            chunk_num = os.path.basename(latest_dir).split('_')[1]
        else:
            labels_path = ""
            pred_path = ""
            csv_path = ""
            chunk_num = "?"

        # Create a blank black canvas
        canvas = np.zeros((700, 1200, 3), dtype=np.uint8)

        # 1. Load Images
        img1, img2 = None, None
        if os.path.exists(labels_path):
            img1 = cv2.imread(labels_path)
        if os.path.exists(pred_path):
            img2 = cv2.imread(pred_path)

        # 2. Resize and Place Images
        img_h, img_w = 500, 500
        margin = 50

        if img1 is not None:
            img1_resized = cv2.resize(img1, (img_w, img_h))
            canvas[margin:margin+img_h, margin:margin+img_w] = img1_resized
            cv2.putText(canvas, "Ground Truth (Labels)", (margin, margin - 15), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        else:
            cv2.putText(canvas, "Waiting for Labels...", (margin + 100, margin + img_h//2), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (150, 150, 150), 2)

        if img2 is not None:
            img2_resized = cv2.resize(img2, (img_w, img_h))
            canvas[margin:margin+img_h, margin*2+img_w:margin*2+img_w*2] = img2_resized
            cv2.putText(canvas, "Model Predictions", (margin*2+img_w, margin - 15), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        else:
            cv2.putText(canvas, "Waiting for Predictions...", (margin*2+img_w + 50, margin + img_h//2), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (150, 150, 150), 2)

        # 3. Read Metrics
        status_text = "Status: Waiting for Epoch 1 to finish..."
        metrics_text = ""
        
        if os.path.exists(csv_path):
            try:
                with open(csv_path, 'r') as f:
                    reader = csv.DictReader(f)
                    # Clean up column names as YOLO includes spaces
                    reader.fieldnames = [name.strip() for name in reader.fieldnames]
                    
                    rows = list(reader)
                    if len(rows) > 0:
                        last_row = rows[-1]
                        epoch = int(last_row.get('epoch', len(rows)))
                        map50 = float(last_row.get('metrics/mAP50(B)', 0.0))
                        map95 = float(last_row.get('metrics/mAP50-95(B)', 0.0))
                        loss = float(last_row.get('train/box_loss', 0.0))

                        status_text = f"Status: Training (Epoch {epoch})"
                        metrics_text = f"mAP@50: {map50:.4f}  |  mAP@50-95: {map95:.4f}  |  Box Loss: {loss:.4f}"
            except Exception as e:
                pass

        # 4. Draw Text
        cv2.putText(canvas, status_text, (margin, 600), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)
        cv2.putText(canvas, metrics_text, (margin, 650), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200, 200, 200), 2)

        # Save to disk instead of showing in a window
        cv2.imwrite("live_monitor.jpg", canvas)

        # Wait for 1 second
        time.sleep(1)

if __name__ == "__main__":
    print("Generating live_monitor.jpg every second in the background...")
    create_monitor()
