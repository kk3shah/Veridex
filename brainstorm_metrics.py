import os
import sys
import cv2
import numpy as np
from PIL import Image, ImageChops, ImageEnhance
from scipy.stats import kurtosis, skew

def get_ela_value(path, quality=90):
    try:
        original = Image.open(path).convert('RGB')
        resaved_name = "temp_ela_brain.jpg"
        original.save(resaved_name, 'JPEG', quality=quality)
        resaved = Image.open(resaved_name)
        
        diff = np.array(ImageChops.difference(original, resaved))
        rms = np.sqrt(np.mean(diff**2))
        
        if os.path.exists(resaved_name):
            os.remove(resaved_name)
        return rms
    except:
        return 0.0

def extract_noise_features(img_path):
    # Denoise and subtract to get "Noise Residual"
    img = cv2.imread(img_path)
    if img is None: return 0, 0
    img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # Simple median blur as denoising (fast estimate)
    denoised = cv2.medianBlur(img, 3)
    noise = cv2.absdiff(img, denoised)
    
    # Calculate stats of the noise layer
    k = kurtosis(noise.flatten())
    # s = skew(noise.flatten())
    var = np.var(noise.flatten())
    
    return k, var

def check_quantization(img_path):
    # Check if standard Photoshop/Camera quantization tables are present
    try:
        img = Image.open(img_path)
        qt = img.quantization
        if qt:
            return "Present"
    except:
        pass
    return "Missing"

def analyze_features(path):
    img = cv2.imread(path)
    if img is None: return None
    
    # 1. Basics
    h, w, c = img.shape
    file_size = os.path.getsize(path) / 1024 # KB
    
    # 2. Texture / Sharpness
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    lap_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    
    # 3. Frequency (FFT)
    f = np.fft.fft2(gray)
    fshift = np.fft.fftshift(f)
    # ... (FFT logic same as before but simplified for brevity in this script)
    magnitude_spectrum = 20 * np.log(np.abs(fshift) + 1e-8)
    rows, cols = gray.shape
    crow, ccol = rows//2 , cols//2
    magnitude_spectrum[crow-30:crow+30, ccol-30:ccol+30] = 0
    avg_high_freq = np.mean(magnitude_spectrum)

    # 4. Color Statistics
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    sat_mean = np.mean(hsv[:,:,1])
    
    # 5. ELA
    ela_score = get_ela_value(path)
    
    # 6. NEW: Noise Statistics
    noise_kurtosis, noise_var = extract_noise_features(path)
    
    # 7. NEW: Quantization
    qt_status = check_quantization(path)

    return {
        "LapVar": lap_var,
        "FFT_Energy": avg_high_freq,
        "Sat_Mean": sat_mean,
        "ELA": ela_score,
        "Noise_Kurtosis": noise_kurtosis,
        "Noise_Var": noise_var,
        "QT_Table": qt_status
    }

if __name__ == "__main__":
    print(f"{'Filename':<40} | {'LapVar':<8} | {'FFT':<6} | {'NoiseKur':<8} | {'NoiseVar':<8} | {'QT':<8}")
    print("-" * 100)
    
    # Scan uploads dictionary
    upload_dir = "uploads"
    with open("noise_log.txt", "a") as log:
        if len(sys.argv) > 1:
            target = sys.argv[1]
            if os.path.isfile(target):
                 feats = analyze_features(target)
                 if feats:
                    line = f"{os.path.basename(target)[:30]:<40} | {feats['LapVar']:<8.0f} | {feats['FFT_Energy']:<6.1f} | {feats['Noise_Kurtosis']:<8.2f} | {feats['Noise_Var']:<8.0f} | {feats['QT_Table']:<8}\n"
                    print(line)
                    log.write(line)
            else:
                upload_dir = target

        if os.path.isdir(upload_dir):
            for f in os.listdir(upload_dir):
                path = os.path.join(upload_dir, f)
                if os.path.isfile(path):
                    feats = analyze_features(path)
                    if feats:
                        line = f"{f[-30:]:<40} | {feats['LapVar']:<8.0f} | {feats['FFT_Energy']:<6.1f} | {feats['Noise_Kurtosis']:<8.2f} | {feats['Noise_Var']:<8.0f} | {feats['QT_Table']:<8}\n"
                        print(line)
                        log.write(line)
