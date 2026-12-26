import os
import shutil
import csv
import glob

def find_best_model():
    chunk_dirs = glob.glob("runs/detect/chunk_*")
    best_map = -1.0
    best_chunk = None

    for chunk_dir in chunk_dirs:
        csv_path = os.path.join(chunk_dir, "results.csv")
        if not os.path.exists(csv_path):
            continue
            
        try:
            with open(csv_path, 'r') as f:
                reader = csv.DictReader(f)
                reader.fieldnames = [name.strip() for name in reader.fieldnames]
                rows = list(reader)
                if len(rows) > 0:
                    last_row = rows[-1]
                    map95 = float(last_row.get('metrics/mAP50-95(B)', 0.0))
                    
                    if map95 > best_map:
                        best_map = map95
                        best_chunk = chunk_dir
        except Exception as e:
            print(f"Error reading {csv_path}: {e}")

    if best_chunk:
        best_pt_path = os.path.join(best_chunk, "weights", "best.pt")
        if os.path.exists(best_pt_path):
            dest_path = "best_global.pt"
            shutil.copy(best_pt_path, dest_path)
            print(f"[✓] Found best model in {os.path.basename(best_chunk)} with mAP50-95: {best_map:.4f}")
            print(f"[✓] Copied to {dest_path}")
        else:
            print(f"[!] Found best chunk {best_chunk} but best.pt is missing!")
    else:
        print("[!] No results found across chunks.")

if __name__ == "__main__":
    find_best_model()
