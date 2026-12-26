import os
import sys
import shutil
import random
import glob
import re
import traceback
from ultralytics import YOLO

# Add root to sys.path to import our custom generator
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from src.data.yolo_synthetic_generator import SafaiticYoloGeneratorV4

def clean_directory(dir_path):
    """Remove everything in the directory but keep the directory itself."""
    if os.path.exists(dir_path):
        for f in os.listdir(dir_path):
            p = os.path.join(dir_path, f)
            if os.path.isfile(p):
                os.remove(p)
            elif os.path.isdir(p):
                shutil.rmtree(p)
    else:
        os.makedirs(dir_path, exist_ok=True)

def generate_static_validation(gen, val_images_dir, val_labels_dir, count=200):
    """Generate the static validation set once."""
    # Check if validation already exists (don't regenerate)
    existing = glob.glob(os.path.join(val_images_dir, "*.jpg"))
    if len(existing) >= count:
        print(f"[INFO] Static validation set already exists ({len(existing)} images). Skipping generation.")
        return
        
    print(f"[INFO] Generating {count} static validation images...")
    clean_directory(val_images_dir)
    clean_directory(val_labels_dir)
    
    for i in range(1, count + 1):
        img, yolo_labels, _, _ = gen.generate_single()
        base_name = f"val_{i:04d}"
        
        img.save(os.path.join(val_images_dir, f"{base_name}.jpg"), quality=95)
        with open(os.path.join(val_labels_dir, f"{base_name}.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(yolo_labels))
            
    print("[INFO] Validation set generated successfully.")

def get_latest_chunk_info(base_dir="runs/detect/outputs/chunked_runs", fallback_weights="yolov8n.pt"):
    """Finds the highest completed chunk number and its last weights."""
    if not os.path.exists(base_dir):
        return 1, fallback_weights
    
    chunks = []
    for d in os.listdir(base_dir):
        match = re.match(r'chunk_(\d+)', d)
        if match:
            chunk_num = int(match.group(1))
            weights_path = os.path.join(base_dir, d, "weights", "last.pt")
            if os.path.exists(weights_path):
                chunks.append((chunk_num, weights_path))
    
    if not chunks:
        return 1, fallback_weights
        
    latest = max(chunks, key=lambda x: x[0])
    print(f"[INFO] Found previous training. Resuming after chunk {latest[0]}")
    return latest[0] + 1, latest[1]

def run_chunked_pipeline():
    # =============================================
    # SETTINGS - 50,000 images target
    # =============================================
    TOTAL_IMAGES = 50000
    IMAGES_PER_CHUNK = 500
    CHUNKS = TOTAL_IMAGES // IMAGES_PER_CHUNK  # = 100 chunks
    VAL_IMAGES = 200  # Larger validation for 50K
    EPOCHS_PER_CHUNK = 3  # Fewer epochs per chunk since we have 100 chunks
    BUFFER_SIZE = int(IMAGES_PER_CHUNK * 0.15)  # 15% replay buffer (75 images)
    
    # Dynamically find the start chunk and weights
    # We check in runs/detect/outputs/chunked_runs because project="outputs/chunked_runs" saves there
    START_CHUNK, LAST_WEIGHTS = get_latest_chunk_info(base_dir="runs/detect/outputs/chunked_runs", fallback_weights="yolov8n.pt")
    
    if START_CHUNK > CHUNKS:
        print("[INFO] Training is already complete!")
        return
    
    # GPU settings - Quadro P2000 has 4GB VRAM
    DEVICE = 0        # Use GPU (change to "cpu" if GPU fails)
    BATCH_SIZE = 8     # Reduced for 4GB VRAM safety
    
    base_dir = "data/synthetic/chunked_temp"
    train_images_dir = os.path.join(base_dir, "images", "train")
    train_labels_dir = os.path.join(base_dir, "labels", "train")
    val_images_dir = os.path.join(base_dir, "images", "val")
    val_labels_dir = os.path.join(base_dir, "labels", "val")
    
    # Ensure dirs exist
    for d in [train_images_dir, train_labels_dir, val_images_dir, val_labels_dir]:
        os.makedirs(d, exist_ok=True)
        
    gen = SafaiticYoloGeneratorV4()
    
    # Step 1: Generate static validation set (only if not already present)
    generate_static_validation(gen, val_images_dir, val_labels_dir, count=VAL_IMAGES)
    
    last_weights = LAST_WEIGHTS
    
    try:
        for chunk_idx in range(START_CHUNK, CHUNKS + 1):
            total_images_so_far = chunk_idx * IMAGES_PER_CHUNK
            print(f"\n{'='*60}")
            print(f"[CHUNK {chunk_idx}/{CHUNKS}] | Images so far: ~{total_images_so_far:,}/{TOTAL_IMAGES:,}")
            print(f"{'='*60}")
            
            # Determine which images to KEEP for Replay Buffer
            all_existing_imgs = glob.glob(os.path.join(train_images_dir, "*.jpg"))
            buffer_imgs = []
            if all_existing_imgs:
                buffer_imgs = random.sample(all_existing_imgs, min(BUFFER_SIZE, len(all_existing_imgs)))
            
            buffer_basenames = [os.path.basename(p).replace(".jpg", "") for p in buffer_imgs]
            
            print(f"[INFO] Cleaning up old images, retaining {len(buffer_imgs)} in Replay Buffer...")
            
            # Manual cleanup (keep buffer)
            for f in os.listdir(train_images_dir):
                if f.replace(".jpg", "") not in buffer_basenames:
                    os.remove(os.path.join(train_images_dir, f))
                    
            for f in os.listdir(train_labels_dir):
                if f.replace(".txt", "") not in buffer_basenames:
                    os.remove(os.path.join(train_labels_dir, f))
                    
            # Clean YOLO cache file so it recalculates dataset
            for cache_name in ["train.cache", ".cache"]:
                cache_file = os.path.join(train_labels_dir, cache_name)
                if os.path.exists(cache_file):
                    os.remove(cache_file)
                
            print(f"[INFO] Generating {IMAGES_PER_CHUNK} new training images...")
            for i in range(1, IMAGES_PER_CHUNK + 1):
                img, yolo_labels, _, _ = gen.generate_single()
                base_name = f"chunk_{chunk_idx}_train_{i:04d}"
                
                img.save(os.path.join(train_images_dir, f"{base_name}.jpg"), quality=95)
                with open(os.path.join(train_labels_dir, f"{base_name}.txt"), "w", encoding="utf-8") as f:
                    f.write("\n".join(yolo_labels))
                    
            # Load Model
            print(f"[INFO] Loading model weights from: {last_weights}")
            model = YOLO(last_weights)
            
            # Train on GPU
            print(f"[INFO] Training for {EPOCHS_PER_CHUNK} epochs on chunk {chunk_idx} (GPU)...")
            results = model.train(
                data="configs/safaitic_chunked.yaml",
                epochs=EPOCHS_PER_CHUNK,
                batch=BATCH_SIZE,
                imgsz=640,
                project="outputs/chunked_runs",
                name=f"chunk_{chunk_idx}",
                exist_ok=True,
                device=DEVICE,
            )
            
            # Update last weights for the next iteration
            last_weights = f"runs/detect/outputs/chunked_runs/chunk_{chunk_idx}/weights/last.pt"
            
            print(f"[INFO] Chunk {chunk_idx} completed successfully.")
            
        print(f"\n[SUCCESS] Chunked On-the-Fly training pipeline finished! Total: {TOTAL_IMAGES:,} images.")
    except KeyboardInterrupt:
        print("\n[WARNING] Training interrupted by user. State is saved safely.")
    except Exception as e:
        print(f"\n[ERROR] Training failed with exception: {str(e)}")
        traceback.print_exc()
        print("[INFO] You can safely restart the script, it will resume from the last completed chunk.")

if __name__ == "__main__":
    run_chunked_pipeline()
