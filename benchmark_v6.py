import cv2
import numpy as np
import os
import glob
from scipy.stats import kurtosis

# --- V9 TUNED PARAMETERS ---
SPECTRAL_THRESHOLD = 80.0
SPECTRAL_CAP = 100
SPECTRAL_MAX_PENALTY = 7

DIRS = {
    "REAL": "uploads2/real",
    "AI": "uploads2/ai"
}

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
        
        # Penalize Waxy/Smooth (AI)
        if variance < 50:
             s_nvar = min(variance / 5, 10)
        else:
             s_nvar = 10 - min(max((variance - 50)/45, 0), 9)

        current_kurt = max(1.0, kurt)
        s_nkur = 10 - min(max((np.log10(current_kurt) - 0.47)*6, 0), 9)
        noise_weight = s_nvar * 0.4 + s_nkur * 0.6
        
        # 2. Spectral (V9 Logic)
        f = np.fft.fft2(gray)
        fshift = np.fft.fftshift(f)
        magnitude_spectrum = np.abs(fshift)
        mag_flat = magnitude_spectrum.flatten()
        
        if np.mean(mag_flat) == 0:
            raw_peakiness = 0
        else:
            raw_peakiness = np.max(mag_flat) / np.mean(mag_flat)
            
        js_peakiness_output = min(raw_peakiness / 80, SPECTRAL_CAP)
        # Optimized: Threshold 80
        s_fft = 10 - min(max((js_peakiness_output - SPECTRAL_THRESHOLD) * 0.2, 0), SPECTRAL_MAX_PENALTY)
        
        # 3. Structural
        lap = cv2.Laplacian(gray, cv2.CV_64F)
        lapVar = lap.var()
        # Max sensitivity: Divisor 5
        # Real Faint ~20 -> Score 4+.
        # AI Blurred ~0 -> Score 1.
        s_lap = min(max(lapVar / 5, 1), 10)
        
        # Final
        # V9 Weights: Struct 0.5, Spectral 0.3, Noise 0.2
        final = noise_weight * 0.20 + s_fft * 0.30 + s_lap * 0.50
        score = round(final, 1)
        score_int = int(round(score))
        score_int = max(1, min(10, score_int))
        
        return {
            "score": score,
            "int": score_int,
            "pk": js_peakiness_output,
            "noise": noise_weight,
            "spectral": s_fft,
            "struct": s_lap
        }
    except Exception as e:
        print(f"Error {path}: {e}")
        return None

def main():
    print(f"{'TYPE':<5} | {'TOTAL':<5} | {'PASS':<5} | {'ACC%':<5} | {'AVG_S':<5} | {'FAIL_DEBUG (Sample)'}")
    print("-" * 100)
    
    # REAL
    real_files = glob.glob(os.path.join(DIRS["REAL"], "*"))
    real_scores = []
    real_vals = []
    real_pass = 0
    
    for f in real_files:
        res = analyze(f)
        if res:
            real_scores.append(res['score'])
            real_vals.append(res)
            # Pass if Amber or Green (Score > 3)
            if res['int'] > 3:
                real_pass += 1
                
    real_acc = (real_pass / len(real_files)) * 100 if real_files else 0
    real_avg = np.mean(real_scores) if real_scores else 0
    
    failures = [x for x in real_vals if x['int'] <= 3]
    fail_str = ""
    if failures:
        fail_str = " | ".join([f"S:{x['score']} (N:{x['noise']:.1f} Sp:{x['spectral']:.1f} St:{x['struct']:.1f})" for x in failures[:3]])

    print(f"{'REAL':<5} | {len(real_files):<5} | {real_pass:<5} | {real_acc:<5.1f} | {real_avg:<5.1f} | {fail_str}")

    # AI
    ai_files = glob.glob(os.path.join(DIRS["AI"], "*"))
    ai_scores = []
    ai_vals = []
    ai_pass = 0
    
    for f in ai_files:
        res = analyze(f)
        if res:
            ai_scores.append(res['score'])
            ai_vals.append(res)
            # Pass if Red (Score <= 3)
            if res['int'] <= 3:
                ai_pass += 1
                
    ai_acc = (ai_pass / len(ai_files)) * 100 if ai_files else 0
    ai_avg = np.mean(ai_scores) if ai_scores else 0
    
    failures = [x for x in ai_vals if x['int'] > 3]
    fail_str = ""
    if failures:
         fail_str = " | ".join([f"S:{x['score']} (N:{x['noise']:.1f} Sp:{x['spectral']:.1f} St:{x['struct']:.1f})" for x in failures[:3]])

    print(f"{'AI':<5} | {len(ai_files):<5} | {ai_pass:<5} | {ai_acc:<5.1f} | {ai_avg:<5.1f} | {fail_str}")
    
    print("-" * 100)
    total_acc = ((real_pass + ai_pass) / (len(real_files) + len(ai_files))) * 100 if (real_files or ai_files) else 0
    print(f"OVERALL ACCURACY: {total_acc:.1f}%")

if __name__ == "__main__":
    main()
