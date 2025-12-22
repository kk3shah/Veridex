import cv2
import numpy as np
import os
import glob
from scipy.stats import kurtosis

# --- V4 PARAMETERS ---
SPECTRAL_THRESHOLD = 15.0
SPECTRAL_SLOPE = 0.5
SPECTRAL_MAX_PENALTY = 7

def calculate_peakiness(gray):
    # FFT
    f = np.fft.fft2(gray)
    fshift = np.fft.fftshift(f)
    magnitude_spectrum = np.abs(fshift)
    
    # Peakiness = Max / Mean
    # Note: Javascript version might calculate mean slightly differently (padding),
    # but this is the standard definition used in the Python backend too.
    # To match JS 'cv.minMaxLoc(mag)' / 'cv.mean(mag)', we do the same on magnitude.
    
    mag_flat = magnitude_spectrum.flatten()
    max_val = np.max(mag_flat)
    mean_val = np.mean(mag_flat)
    
    if mean_val == 0: return 0
    
    peakiness = max_val / mean_val
    
    # JS Normalization: return Math.min(peakiness / 80, 10);
    # Wait, the JS code has: 
    # const peakiness = minMax.maxVal / (meanVal + 1e-8);
    # return Math.min(peakiness / 80, 10); ==> This 'return' is the RAW VALUE fed into formula?
    # NO. In forensics.js: 
    # calculateFFTPeakiness returns a value. 
    # internal calc: peakiness = max/mean. THEN returns min(peakiness/80, 10).
    # THEN main logic uses: (peakiness - 15.0) ... WWait.
    # If the FUNCTION returns min(p/80, 10), then 'peakiness' in main loop is 0..10.
    # So (peakiness - 15.0) would always be negative! 
    
    # LET ME RE-READ FORENSICS.JS CAREFULLY.
    # In V3/V4 edit:
    # const peakiness = calculateFFTPeakiness(gray);
    # const s_fft = 10 - Math.min((peakiness - 15.0)...)
    
    # IF calculateFFTPeakiness returns normalized 0-10, then subtracting 15 means NO PENALTY EVER.
    # This implies my understanding of the JS function might be wrong or the variables are named confusingly.
    
    # Let's assume the JS 'peakiness' variable in main scope holds the RAW peakiness divided by something, OR
    # simply the output of the function.
    
    # Re-reading JS snippet from memory (or file view):
    # function calculateFFTPeakiness(gray) { ... return Math.min(peakiness / 80, 10); }
    # const peakiness = calculateFFTPeakiness(gray);
    
    # If this is true, peakiness is <= 10.
    # Then (peakiness - 15.0) is negative. Max(neg, 0) is 0.
    # s_fft = 10 - 0 = 10.
    # So s_fft is ALWAYS 10.
    
    # CAUTION: This looks like a bug in my previous "Fix". 
    # If I updated the threshold to 15, but the input is capped at 10, I effectively disabled the spectral check 100%.
    # That WOULD fix the false positives (by ignoring everything), but also false negatives (detecting AI).
    # 
    # HOWEVER, checking the screenshot provided by user: "Spectral(10.0)".
    # This confirms s_fft became 10. 
    # Is that what we want? 
    # If real images were 3-4 (meaning raw peakiness was triggering the OLD threshold of 5.0?).
    # If the input was capped at 10, how could it trigger > 5 previously?
    # Ah, maybe the divisor '80' implies raw peakiness is 0..800+.
    
    # Let's calculate RAW peakiness here and mimic the JS logic exactly.
    # Raw Peakiness = Max / Mean.
    
    return peakiness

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
        
        # JS Noise
        # const s_nvar = 10 - Math.min(Math.max((variance - 50) / 45, 0), 9);
        s_nvar = 10 - min(max((variance - 50)/45, 0), 9)
        
        # const s_nkur = 10 - Math.min(Math.max((Math.log10(current_kurt) - 0.47) * 6, 0), 9);
        current_kurt = max(1.0, kurt)
        s_nkur = 10 - min(max((np.log10(current_kurt) - 0.47)*6, 0), 9)
        
        noise_weight = s_nvar * 0.4 + s_nkur * 0.6
        
        # 2. Spectral
        # Replicating JS 'calculateFFTPeakiness' normalization
        raw_peakiness = calculate_peakiness(gray)
        # JS: return Math.min(peakiness / 80, 10);
        # BUT wait, the previous code had 'peakiness - 2.5'. 
        # If the input is capped at 10, then 2.5 is reachable.
        # If I changed it to 15.0, and input is capped at 10, it is indeed UNREACHABLE.
        
        # HYPOTHESIS: The 'peakiness' variable in main scope is the result of calculateFFTPeakiness.
        # If I want to verify if I "broke" it (disabled it), I should check this.
        # If I disabled it, that explains why the user might see 10.0, but maybe AI will also be 10.0.
        
        # Implementation of JS logic blindly:
        js_peakiness_output = min(raw_peakiness / 80, 10)
        
        # V4 Logic:
        # const s_fft = 10 - Math.min(Math.max((peakiness - 15.0) * 0.5, 0), 7);
        s_fft = 10 - min(max((js_peakiness_output - 15.0) * 0.5, 0), 7)
        # Since js_peakiness_output max is 10, s_fft is ALWAYS 10.
        
        # 3. Structural
        lap = cv2.Laplacian(gray, cv2.CV_64F)
        lapVar = lap.var()
        # V4: const s_lap = Math.min(Math.max(lapVar / 300, 1), 10);
        s_lap = min(max(lapVar / 300, 1), 10)
        
        # Final
        # let final_score = (noise_weight * 0.25) + (spectral_weight * 0.40) + (structural_weight * 0.35);
        final = noise_weight * 0.25 + s_fft * 0.40 + s_lap * 0.35
        
        return {
            "file": os.path.basename(path),
            "score": round(final, 1),
            "noise": round(noise_weight, 1),
            "spectral": round(s_fft, 1),
            "struct": round(s_lap, 1),
            "raw_peak": int(raw_peakiness),
            "js_peak": round(js_peakiness_output, 1),
            "lap_var": int(lapVar)
        }
    except Exception as e:
        return {"file": os.path.basename(path), "error": str(e)}

files = glob.glob("uploads/*")
print(f"{'FILE':<40} | {'SCORE':<5} | {'NOISE':<5} | {'SPEC':<5} | {'STRUC':<5} | {'RAW_PK':<6} | {'JS_PK':<5}")
print("-" * 100)
for f in files:
    res = analyze(f)
    if res and "score" in res:
        print(f"{res['file']:<40} | {res['score']:<5} | {res['noise']:<5} | {res['spectral']:<5} | {res['struct']:<5} | {res['raw_peak']:<6} | {res['js_peak']:<5}")
