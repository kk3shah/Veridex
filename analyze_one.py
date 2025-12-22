import cv2
import numpy as np
import os
from PIL import Image, ImageChops, ImageEnhance
import sys

def get_ela_value(path, quality=90):
    try:
        original = Image.open(path).convert('RGB')
        resaved_name = "temp_ela_one.jpg"
        original.save(resaved_name, 'JPEG', quality=quality)
        resaved = Image.open(resaved_name)
        
        diff = np.array(ImageChops.difference(original, resaved))
        rms = np.sqrt(np.mean(diff**2))
        
        os.remove(resaved_name)
        return rms
    except Exception as e:
        return 0.0

def analyze_one(path):
    print(f"Analyzing: {path}")
    if not os.path.exists(path):
        print("File not found!")
        return

    img = cv2.imread(path)
    if img is None: 
        print("Failed to load image with cv2")
        return
    
    # 1. Texture / Sharpness
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    lap_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    
    # 2. Frequency (FFT)
    f = np.fft.fft2(gray)
    fshift = np.fft.fftshift(f)
    magnitude_spectrum = 20 * np.log(np.abs(fshift) + 1e-8)
    rows, cols = gray.shape
    crow, ccol = rows//2 , cols//2
    magnitude_spectrum[crow-30:crow+30, ccol-30:ccol+30] = 0
    avg_high_freq = np.mean(magnitude_spectrum)
    
    # 3. Color Statistics
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    sat_mean = np.mean(hsv[:,:,1])
    
    # 4. ELA
    ela_score = get_ela_value(path)

    print("-" * 60)
    print(f"{'Metric':<20} | {'Value':<10}")
    print("-" * 60)
    print(f"{'LapVar (Sharpness)':<20} | {lap_var:.2f}")
    print(f"{'FFT Mean (Grid)':<20} | {avg_high_freq:.2f}")
    print(f"{'Saturation':<20} | {sat_mean:.2f}")
    print(f"{'ELA Score':<20} | {ela_score:.2f}")
    print("-" * 60)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        analyze_one(sys.argv[1])
    else:
        # Default fallback to the brain location if not arg
        analyze_one(r"C:/Users/kusha/.gemini/antigravity/brain/02c2cf9d-33d5-4247-8052-00f3db7a62e6/uploaded_image_1765161488606.jpg")
