import os
import cv2
import numpy as np
from backend.forensic_engine.image import analyze_image_file

def scan_dir(directory, log_file):
    if not os.path.exists(directory):
        log_file.write(f"Directory {directory} does not exist.\\n")
        return

    log_file.write(f"\\nScanning {directory}...\\n")
    for f in os.listdir(directory):
        path = os.path.join(directory, f)
        if os.path.isfile(path) and (f.endswith('.jpg') or f.endswith('.png') or f.endswith('.webp') or f.endswith('.bmp')):
            # Only process image files to avoid errors
            try:
                res = analyze_image_file(path)
                log_file.write(f"File: {f} | Score: {res['score']} | Feature (avg_hf): {res['features'].get('avg_high_freq', 'N/A')}\\n")
            except Exception as e:
                log_file.write(f"Error processing {f}: {e}\\n")

if __name__ == "__main__":
    with open("debug_log.txt", "w") as f:
        scan_dir("uploads", f)
        scan_dir("dataset/images", f)
    print("Debug scan complete. Check debug_log.txt")
