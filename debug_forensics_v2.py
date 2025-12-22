import os
import cv2
import numpy as np

def get_laplacian_var(path):
    img = cv2.imread(path)
    if img is None: return 0.0
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return cv2.Laplacian(gray, cv2.CV_64F).var()

def scan_dir(directory, log_file):
    if not os.path.exists(directory):
        log_file.write(f"Directory {directory} does not exist.\\n")
        return

    log_file.write(f"\\nScanning {directory}...\\n")
    for f in os.listdir(directory):
        path = os.path.join(directory, f)
        if os.path.isfile(path):
            try:
                # Calculate Laplacian Variance
                lap_var = get_laplacian_var(path)
                
                # Calculate FFT feature manually to verify
                img = cv2.imread(path)
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                f = np.fft.fft2(gray)
                fshift = np.fft.fftshift(f)
                mag = 20 * np.log(np.abs(fshift) + 1e-8)
                rows, cols = gray.shape
                crow, ccol = rows//2 , cols//2
                mask_size = 30
                mag[crow-mask_size:crow+mask_size, ccol-mask_size:ccol+mask_size] = 0
                avg_hf = np.mean(mag)

                log_file.write(f"File: {f} | LapVar: {lap_var:.2f} | AvgHF: {avg_hf:.2f}\\n")
            except Exception as e:
                log_file.write(f"Error processing {f}: {e}\\n")

if __name__ == "__main__":
    with open("debug_log_v2.txt", "w") as f:
        scan_dir("uploads", f)
