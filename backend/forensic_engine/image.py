import cv2
import numpy as np
import os
from PIL import Image, ImageChops

def analyze_image_file(file_path: str):
    """
    Analyzes an image for AI generation artifacts.
    Returns:
        {
            "score": int (1-10),
            "explanation": str,
            "features": dict
        }
    """
    try:
        # Load Image
        img = cv2.imread(file_path)
        if img is None:
            return {"score": 5, "explanation": "Unable to load image.", "features": {}}
            
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # 1. FFT Analysis (Spectral artifacts)
        f = np.fft.fft2(gray)
        fshift = np.fft.fftshift(f)
        magnitude_spectrum = 20 * np.log(np.abs(fshift) + 1e-8)
        
        # Calculate high-frequency energy ratio
        rows, cols = gray.shape
        crow, ccol = rows//2 , cols//2
        # Mask center (low freq)
        mask_size = 30
        magnitude_spectrum[crow-mask_size:crow+mask_size, ccol-mask_size:ccol+mask_size] = 0
        
        avg_high_freq = np.mean(magnitude_spectrum)
        
        # 2. Laplacian Variance (Blur/Waxiness detection)
        lap_var = cv2.Laplacian(gray, cv2.CV_64F).var()

        # 3. Features: Saturation & Metadata
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        sat_mean = np.mean(hsv[:,:,1])
        
        # Metadata Check
        has_exif = False
        try:
            pil_img = Image.open(file_path)
            exif = pil_img.getexif()
            if exif: has_exif = True
        except: pass
        
        # ELA Calculation (Inline simplified)
        ela_score = 0.0
        try:
            original = Image.open(file_path).convert('RGB')
            resaved_name = "temp_ela_calc.jpg"
            original.save(resaved_name, 'JPEG', quality=90)
            resaved = Image.open(resaved_name)
            diff = np.array(ImageChops.difference(original, resaved))
            ela_score = np.sqrt(np.mean(diff**2))
            if os.path.exists(resaved_name): os.remove(resaved_name)
        except: pass

        # --- NOISE ANALYSIS (New 50/50 Model) ---
        try:
            # Simple median blur as denoising
            denoised = cv2.medianBlur(gray, 3)
            noise_img = cv2.absdiff(gray, denoised)
            noise_flat = noise_img.flatten()
            noise_var = np.var(noise_flat)
            from scipy.stats import kurtosis
            noise_kurt = kurtosis(noise_flat)
        except:
            noise_var = 0
            noise_kurt = 0

        # --- SCORING FORMULA (Refined Weighted Ensemble) ---
        
        # 1. Noise Variance: Reward stable, natural noise
        # 0-50: 10/10, > 500: 1/10
        s_nvar = 10 - np.clip((noise_var - 50) / 45, 0, 9)
        
        # 2. Noise Kurtosis: Log-scaled for extreme sensitivity
        # Natural is around 3. Heavy AI is often 50-150.
        # We use log10 to handle the massive range.
        current_kurt = max(1.0, noise_kurt)
        # Log10(3) ~ 0.47 (Target), Log10(150) ~ 2.17 (AI)
        s_nkur = 10 - np.clip((np.log10(current_kurt) - 0.47) * 6, 0, 9)
        
        # 3. FFT Peakiness (Grid Detection)
        # Ratio of max frequency energy to mean energy. Grid artifacts cause high peaks.
        mag_flat = magnitude_spectrum.flatten()
        peakiness = np.max(mag_flat) / (np.mean(mag_flat) + 1e-8)
        # Normal range ~ 1.5 - 2.5. AI Grid > 3.0
        s_fft = 10 - np.clip((peakiness - 1.8) * 8, 0, 9)
        
        # 4. Laplacian Variance (Sharpness/Waxiness)
        # Natural sharp is > 500. Waxiness is < 150.
        s_lap = np.clip(lap_var / 70, 1, 10)
        
        # 5. ELA (JPEG Consistency)
        # Score < 2 is natural. > 5 is suspicious.
        s_ela = 10 - np.clip((ela_score - 1.5) * 2, 0, 9)
        
        # 6. Metadata (Binary)
        s_meta = 10 if has_exif else 6

        # --- WEIGHTED ENSEMBLE ---
        # Weights: 
        #   Noise (40%) - Most reliable for GenAI
        #   Spectral (30%) - Good for GAN grid artifacts
        #   Structure (30%) - Good for waxiness/editing
        
        noise_weight = (s_nvar * 0.4) + (s_nkur * 0.6) # Kurtosis is more diagnostic
        spectral_weight = s_fft
        structural_weight = (s_lap * 0.5) + (s_ela * 0.5)
        
        final_score = (noise_weight * 0.40) + (spectral_weight * 0.30) + (structural_weight * 0.30)
        
        # Boost/Penalty based on metadata
        if not has_exif: final_score *= 0.9 
        
        final_int = int(round(final_score))
        final_int = max(1, min(10, final_int))
        
        confidence = "High" if np.var([noise_weight, spectral_weight, structural_weight]) < 2 else "Medium"
        if np.var([noise_weight, spectral_weight, structural_weight]) > 5: confidence = "Low (Conflicting Metrics)"

        breakdown = [
            f"Authenticity: {final_score:.1f}/10",
            f"Noise({noise_weight:.1f})",
            f"Spectral({spectral_weight:.1f})",
            f"Struct({structural_weight:.1f})",
            f"Conf: {confidence}"
        ]
        explanation = " | ".join(breakdown)

        return {
            "score": final_int,
            "explanation": explanation,
            "features": {
                "noise_var": float(noise_var),
                "noise_kurt": float(noise_kurt),
                "avg_high_freq": float(avg_high_freq),
                "lap_variance": float(lap_var),
                "saturation": float(sat_mean),
                "ela": float(ela_score),
                "has_exif": has_exif
            }
        }
        
    except Exception as e:
        print(f"Error in image forensics: {e}")
        return {"score": 5, "explanation": f"Error during analysis: {str(e)}", "features": {}}
