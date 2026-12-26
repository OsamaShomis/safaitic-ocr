import os
import time
import glob
from ultralytics import YOLO
import cv2

INPUT_DIR = "test_images_in"
OUTPUT_DIR = "test_images_out"
WEIGHTS_PATH = "runs/detect/train/weights/last.pt"

os.makedirs(INPUT_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

def watch_folder():
    print(f"[*] Watching folder: {INPUT_DIR}")
    print(f"[*] Put any image inside '{INPUT_DIR}' to test the model.")
    print(f"[*] The prediction will be saved to '{OUTPUT_DIR}' automatically.")
    print("Waiting for images...")

    processed = set()
    
    while True:
        # Get all images in the input folder
        images = glob.glob(os.path.join(INPUT_DIR, "*.jpg")) + glob.glob(os.path.join(INPUT_DIR, "*.png"))
        
        for img_path in images:
            if img_path not in processed:
                print(f"\n[+] New image detected: {img_path}")
                
                # Check if model has started training
                if not os.path.exists(WEIGHTS_PATH):
                    print("    -> Model weights not found yet! Wait for training to finish at least 1 epoch.")
                    time.sleep(2)
                    continue

                try:
                    # Load the latest model
                    model = YOLO(WEIGHTS_PATH)
                    
                    # Run inference
                    print("    -> Running prediction...")
                    results = model(img_path, conf=0.25)
                    
                    # Get plotted image
                    res_plotted = results[0].plot()
                    
                    # Save output
                    base_name = os.path.basename(img_path)
                    out_path = os.path.join(OUTPUT_DIR, f"pred_{base_name}")
                    cv2.imwrite(out_path, res_plotted)
                    
                    print(f"    -> Success! Result saved to: {out_path}")
                    processed.add(img_path)
                
                except Exception as e:
                    print(f"    -> Error processing image: {e}")

        time.sleep(1)

if __name__ == "__main__":
    watch_folder()
