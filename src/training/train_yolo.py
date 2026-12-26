import os
import argparse
from ultralytics import YOLO

def train_safaitic_yolo(config_path, epochs=100, batch_size=16, imgsz=640):
    """
    Train a YOLOv8 model for Safaitic Character Detection.
    """
    print(f"Initializing YOLO training with config: {config_path}")
    
    # Load a pretrained YOLO model (nano size is good for OCR characters)
    model = YOLO("yolov8n.pt") 
    
    # Train the model
    results = model.train(
        data=config_path,
        epochs=epochs,
        batch=batch_size,
        imgsz=imgsz,
        project="outputs/yolo_runs",
        name="safaitic_yolo_train",
        exist_ok=True,
        device="cpu" # Change to 0 for GPU
    )
    
    print("Training complete.")
    return results

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=str, default="configs/safaitic_yolo.yaml")
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--batch", type=int, default=16)
    args = parser.parse_args()
    
    train_safaitic_yolo(args.config, epochs=args.epochs, batch_size=args.batch)
