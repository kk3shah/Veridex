import cv2
import numpy as np
import os
import glob
from scipy.stats import kurtosis

# --- V5 PARAMETERS ---
SPECTRAL_THRESHOLD = 12.0
SPECTRAL_SLOPE = 0.5
SPECTRAL_MAX_PENALTY = 7

def calculate_peakiness(gray):
    f = np.fft.fft2(gray)
    fshift = np.fft.fftshift(f)
    magnitude_spectrum = np.abs(fshift)
    
    mag_flat = magnitude_spectrum.flatten()
    max_val = np.max(mag_flat)
    mean_val = np.mean(mag_flat)
    
    if mean_val == 0: return 0
    return max_val / mean_val

def analyze(path):
    try:
        img = cv2.imread(path)
        if img is None: return None
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # 1. Noise
        denoised = cv2.medianBlur(gray, 3)
        noise_img = cv2.absdiff(gray, denoised)
        noise_flat = noise_img.flatten()
        variance = np.var(noise_flat)
        kurt = kurtosis(noise_flat)
        
        s_nvar = 10 - min(max((variance - 50)/45, 0), 9)
        current_kurt = max(1.0, kurt)
        s_nkur = 10 - min(max((np.log10(current_kurt) - 0.47)*6, 0), 9)
        noise_weight = s_nvar * 0.4 + s_nkur * 0.6
        
        # 2. Spectral (V5 Logic)
        raw_peakiness = calculate_peakiness(gray)
        
        # UPDATE V5: Cap raised to 100
        js_peakiness_output = min(raw_peakiness / 80, 100)
        
        # UPDATE V5: Threshold 12.0
        s_fft = 10 - min(max((js_peakiness_output - 12.0) * 0.5, 0), 7)
        
        # 3. Structural
        lap = cv2.Laplacian(gray, cv2.CV_64F)
        lapVar = lap.var()
        s_lap = min(max(lapVar / 300, 1), 10)
        
        # Final
        final = noise_weight * 0.25 + s_fft * 0.40 + s_lap * 0.35
        
        return {
            "file": os.path.basename(path),
            "score": round(final, 1),
            "noise": round(noise_weight, 1),
            "spectral": round(s_fft, 1),
            "struct": round(s_lap, 1),
            "js_pk": round(js_peakiness_output, 1)
        }
    except Exception as e:
        return {"file": os.path.basename(path), "error": str(e)}

files = glob.glob("uploads/*")
print(f"{'FILE':<40} | {'SCORE':<5} | {'NOISE':<5} | {'SPEC':<5} | {'STRUC':<5} | {'JS_PK':<5}")
print("-" * 90)
for f in files:
    res = analyze(f)
    if res and "score" in res:
        print(f"{res['file']:<40} | {res['score']:<5} | {res['noise']:<5} | {res['spectral']:<5} | {res['struct']:<5} | {res['js_pk']:<5}")
