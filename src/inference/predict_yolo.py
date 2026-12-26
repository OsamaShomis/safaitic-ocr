import os
import argparse
from ultralytics import YOLO

def predict_safaitic(model_path, image_path):
    """
    Run YOLO inference on an image and read Safaitic text right-to-left.
    """
    model = YOLO(model_path)
    
    # Run inference
    results = model(image_path)
    
    for r in results:
        boxes = r.boxes
        
        # Sort bounding boxes right-to-left (decreasing x coordinate)
        # boxes.xyxy format is [x1, y1, x2, y2]
        sorted_indices = boxes.xyxy[:, 0].argsort(descending=True)
        sorted_boxes = boxes[sorted_indices]
        
        recognized_text = []
        for box in sorted_boxes:
            class_id = int(box.cls[0].item())
            class_name = model.names[class_id]
            conf = float(box.conf[0].item())
            
            # Append the detected character
            recognized_text.append(class_name)
            
        final_text = "".join(recognized_text)
        print(f"Recognized Text (RTL): {final_text}")
        
        # Optionally, save annotated image
        r.save(filename=f"outputs/inference_{os.path.basename(image_path)}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=str, required=True, help="Path to best.pt")
    parser.add_argument("--image", type=str, required=True, help="Path to image file")
    args = parser.parse_args()
    
    predict_safaitic(args.model, args.image)
