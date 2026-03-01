"""
Veridex Image Forensics Engine — 8-Channel Ensemble Classifier
Detects AI-generated images using pure signal processing (no ML API).

Channels:
  1. SRM Residual Statistics  — pixel-level prediction error analysis
  2. Multi-Scale Spectral     — FFT power spectrum / 1/f law + GAN peak detection
  3. Wavelet Noise            — multi-level Haar decomposition + spatial consistency
  4. Color Channel Coherence  — inter-channel correlation + edge alignment
  5. JPEG / DCT Analysis      — block artifacts, ELA, DCT coefficient statistics
  6. Local Texture Consistency— patch-level texture variance distribution
  7. Gradient Distribution    — gradient magnitude tail behavior
  8. Metadata Forensics       — EXIF, XMP, PNG chunks, ICC profile, AI software tags
"""

import os
import cv2
import numpy as np
from PIL import Image, ImageChops
from PIL.ExifTags import TAGS
from scipy import stats
from scipy.signal import find_peaks

try:
    import pywt
    _PYWT_AVAILABLE = True
except ImportError:
    _PYWT_AVAILABLE = False


# ──────────────────────────────────────────────────────────────
# CHANNEL 1: SRM Residual Statistics
# ──────────────────────────────────────────────────────────────

def _srm_residuals(gray: np.ndarray) -> dict:
    """
    Apply Steganalysis Rich Model high-pass predictors to the image.
    Natural images produce sparse, high-kurtosis residuals because real
    pixels have strong local correlations that the predictor explains.
    AI images have weaker local structure → lower kurtosis (more Gaussian).
    """
    f32 = gray.astype(np.float32)

    kernels = {
        "h1": np.array([[0, 0, 0], [-1, 2, -1], [0, 0, 0]], np.float32) / 2,
        "v1": np.array([[0, -1, 0], [0, 2, 0], [0, -1, 0]], np.float32) / 2,
        "h2": np.array([[0, 0, 0], [1, -2, 1], [0, 0, 0]], np.float32),
        "v2": np.array([[0, 1, 0], [0, -2, 0], [0, 1, 0]], np.float32),
        "d1": np.array([[-1, 0, 1], [0, 0, 0], [1, 0, -1]], np.float32) / 4,
        "d2": np.array([[0, 1, 0], [-1, 0, 1], [0, -1, 0]], np.float32) / 2,
    }

    kurtosis_vals = []
    for kernel in kernels.values():
        residual = cv2.filter2D(f32, -1, kernel).flatten()
        kurtosis_vals.append(float(stats.kurtosis(residual)))  # excess kurtosis

    return {
        "mean_kurtosis": float(np.mean(kurtosis_vals)),
        "min_kurtosis": float(np.min(kurtosis_vals)),
        "max_kurtosis": float(np.max(kurtosis_vals)),
    }


def _score_srm(feat: dict) -> tuple:
    k = feat["mean_kurtosis"]
    # Natural: excess kurtosis > 4 (very spiky residuals, strong local prediction)
    # AI-gen:  excess kurtosis < 1.5 (near-Gaussian, weak local structure)
    score = float(np.clip(k / 6.0 * 10, 0, 10))

    if k > 6:
        detail = f"High residual kurtosis ({k:.1f}) — strong natural pixel correlation"
    elif k > 2.5:
        detail = f"Moderate residual kurtosis ({k:.1f}) — slightly atypical local structure"
    else:
        detail = f"Low residual kurtosis ({k:.1f}) — pixel correlations inconsistent with a real camera sensor"
    return score, detail


# ──────────────────────────────────────────────────────────────
# CHANNEL 2: Multi-Scale Spectral Analysis
# ──────────────────────────────────────────────────────────────

def _spectral_analysis(gray: np.ndarray) -> dict:
    """
    Azimuthally-averaged power spectrum analysis.
    Natural images obey a 1/f^α power law (slope ≈ −2 to −3.5).
    GAN images show periodic spectral peaks from strided transposed convolutions.
    Diffusion model VAE decoders inject energy at spatial frequencies
    corresponding to 8-pixel tile boundaries.
    """
    h, w = gray.shape
    f = np.fft.fft2(gray.astype(np.float64))
    power = np.abs(np.fft.fftshift(f)) ** 2

    cy, cx = h // 2, w // 2
    y_idx, x_idx = np.indices((h, w))
    r = np.sqrt((x_idx - cx) ** 2 + (y_idx - cy) ** 2).astype(int)
    max_r = min(cx, cy)

    radial = np.zeros(max_r, dtype=np.float64)
    counts = np.zeros(max_r, dtype=np.float64)
    valid = r < max_r
    np.add.at(radial, r[valid], power[valid])
    np.add.at(counts, r[valid], 1)
    radial /= np.maximum(counts, 1)

    # Spectral slope via log-log linear fit (skip DC + very-low freq)
    f_start, f_end = 3, max_r - 1
    log_f = np.log(np.arange(f_start, f_end, dtype=np.float64))
    log_p = np.log(radial[f_start:f_end] + 1e-10)
    coeffs = np.polyfit(log_f, log_p, 1)
    slope = float(coeffs[0])

    # Residuals from the 1/f fit → detect bumps/peaks
    fitted = coeffs[0] * log_f + coeffs[1]
    fit_residuals = log_p - fitted

    # Periodic peak detection in normalised radial profile
    normed = radial[f_start:f_end].copy()
    normed /= normed.max() + 1e-10
    peaks, _ = find_peaks(normed, prominence=0.04, distance=4)

    # VAE grid check: energy spike at ~8-pixel spatial frequency
    img_size = min(h, w)
    vae_freq = max(2, img_size // 8)
    vae_freq = min(vae_freq, max_r - 1)
    bg_freq_lo = max(0, vae_freq - 15)
    bg_freq_hi = min(max_r, vae_freq + 16)
    background = float(np.median(radial[bg_freq_lo:bg_freq_hi]) + 1e-10)
    vae_peak = float(np.max(radial[max(0, vae_freq - 3):vae_freq + 4]))
    vae_ratio = vae_peak / background

    return {
        "slope": slope,
        "peak_count": int(len(peaks)),
        "vae_ratio": float(vae_ratio),
        "fit_residual_std": float(np.std(fit_residuals)),
    }


def _score_spectral(feat: dict) -> tuple:
    slope = feat["slope"]
    peaks = feat["peak_count"]
    vae = feat["vae_ratio"]

    # Slope score: natural ≈ −2.5 to −3.2
    slope_score = float(np.clip(10 - abs(slope + 2.85) * 2.5, 0, 10))

    # GAN grid penalty
    peak_penalty = min(peaks * 1.2, 6.0)

    # Diffusion VAE grid penalty
    vae_penalty = float(np.clip((vae - 1.6) * 2.5, 0, 5))

    score = float(np.clip(slope_score - peak_penalty * 0.4 - vae_penalty * 0.4, 0, 10))

    details = []
    if peaks > 3:
        details.append(f"Periodic spectral peaks ({peaks}) — GAN upsampling artifact signature")
    if vae > 2.2:
        details.append("VAE 8px grid energy spike — consistent with diffusion model decoder")
    if not details:
        details.append(f"Power spectrum slope {slope:.2f} — within natural 1/f range")
    return score, "; ".join(details)


# ──────────────────────────────────────────────────────────────
# CHANNEL 3: Wavelet Noise Decomposition
# ──────────────────────────────────────────────────────────────

def _wavelet_noise(gray: np.ndarray) -> dict:
    """
    Multi-level Haar wavelet decomposition.
    Real images: fine-scale detail coefficients are sparse and high-kurtosis
    (dominated by sharp edges against smooth regions).
    Diffusion models over-smooth → lower fine-scale kurtosis.
    Also checks that noise variance is spatially consistent (camera PRNU model).
    """
    if not _PYWT_AVAILABLE:
        # Fallback: simulate level-1 Haar with simple differences
        dh = (gray[:, 1:].astype(float) - gray[:, :-1].astype(float)).flatten()
        dv = (gray[1:, :].astype(float) - gray[:-1, :].astype(float)).flatten()
        k = float(stats.kurtosis(np.concatenate([dh, dv])))
        return {"fine_kurtosis": k, "mean_kurtosis": k, "spatial_cv": 0.5}

    try:
        coeffs = pywt.wavedec2(gray.astype(np.float64), "haar", level=4)
        level_kurtosis = []
        spatial_cvs = []

        for lvl in range(1, min(5, len(coeffs))):
            cH, cV, cD = coeffs[lvl]
            detail = np.concatenate([cH.flatten(), cV.flatten(), cD.flatten()])
            level_kurtosis.append(float(stats.kurtosis(detail)))

            # Spatial consistency: variance across four quadrants of cH
            r2, c2 = cH.shape[0] // 2, cH.shape[1] // 2
            if r2 > 0 and c2 > 0:
                quads = [
                    np.var(cH[:r2, :c2]),
                    np.var(cH[:r2, c2:]),
                    np.var(cH[r2:, :c2]),
                    np.var(cH[r2:, c2:]),
                ]
                cv = float(np.std(quads) / (np.mean(quads) + 1e-10))
                spatial_cvs.append(cv)

        return {
            "fine_kurtosis": level_kurtosis[0] if level_kurtosis else 5.0,
            "mean_kurtosis": float(np.mean(level_kurtosis)),
            "spatial_cv": float(np.mean(spatial_cvs)) if spatial_cvs else 0.5,
        }
    except Exception:
        return {"fine_kurtosis": 5.0, "mean_kurtosis": 5.0, "spatial_cv": 0.5}


def _score_wavelet(feat: dict) -> tuple:
    k = feat["fine_kurtosis"]
    spatial = feat["spatial_cv"]

    # Fine-scale kurtosis: natural > 5, over-smooth AI < 2
    k_score = float(np.clip(k / 5.5 * 10, 0, 10))

    # Spatial noise consistency: real sensor noise varies with scene content
    # but not erratically. Too-uniform (< 0.15) → AI over-smooth.
    spatial_score = float(np.clip(10 - abs(spatial - 0.45) * 9, 0, 10))

    score = k_score * 0.70 + spatial_score * 0.30

    if k < 2:
        detail = f"Fine-scale wavelet kurtosis very low ({k:.1f}) — over-smoothed texture, typical of diffusion models"
    elif k > 7:
        detail = f"Sparse edge structure ({k:.1f}) — consistent with real camera capture"
    else:
        detail = f"Wavelet noise profile within expected range (kurtosis {k:.1f})"
    return float(score), detail


# ──────────────────────────────────────────────────────────────
# CHANNEL 4: Color Channel Coherence
# ──────────────────────────────────────────────────────────────

def _color_coherence(img_bgr: np.ndarray) -> dict:
    """
    Camera images are produced by Bayer CFA demosaicing which creates specific
    inter-channel correlations. AI generators produce channels with different
    statistical relationships. Edge alignment across channels is also diagnostic.
    """
    B = img_bgr[:, :, 0].astype(np.float64)
    G = img_bgr[:, :, 1].astype(np.float64)
    R = img_bgr[:, :, 2].astype(np.float64)

    RG = (R - G).flatten()
    GB = (G - B).flatten()

    # Sub-sample for speed
    n = min(60_000, len(RG))
    idx = np.random.default_rng(42).integers(0, len(RG), n)
    corr_rg_gb = float(np.corrcoef(RG[idx], GB[idx])[0, 1])

    # Edge alignment: in real scenes, edges are largely achromatic
    # so gradient magnitudes should be highly correlated across channels
    eR = cv2.Sobel(R, cv2.CV_64F, 1, 0).flatten()
    eG = cv2.Sobel(G, cv2.CV_64F, 1, 0).flatten()
    eB = cv2.Sobel(B, cv2.CV_64F, 1, 0).flatten()

    idx2 = np.random.default_rng(42).integers(0, len(eR), n)
    edge_rg = float(np.corrcoef(eR[idx2], eG[idx2])[0, 1])
    edge_gb = float(np.corrcoef(eG[idx2], eB[idx2])[0, 1])

    # Chromatic noise: real demosaiced images have slight RG/GB anti-correlation
    # in smooth areas due to CFA interpolation artefacts
    return {
        "corr_rg_gb": corr_rg_gb,
        "edge_corr_rg": edge_rg,
        "edge_corr_gb": edge_gb,
    }


def _score_color(feat: dict) -> tuple:
    edge_rg = feat["edge_corr_rg"]
    edge_gb = feat["edge_corr_gb"]
    edge_mean = (edge_rg + edge_gb) / 2

    # Good real photos: edge correlation > 0.80
    edge_score = float(np.clip(edge_mean * 12 - 2, 0, 10))

    score = edge_score

    if edge_mean < 0.65:
        detail = f"Low color edge alignment (R-G: {edge_rg:.2f}, G-B: {edge_gb:.2f}) — unusual for camera optics"
    elif edge_mean > 0.85:
        detail = f"Color channel coherence strong ({edge_mean:.2f}) — consistent with natural image"
    else:
        detail = f"Color channel coherence moderate ({edge_mean:.2f})"
    return score, detail


# ──────────────────────────────────────────────────────────────
# CHANNEL 5: JPEG / DCT Analysis
# ──────────────────────────────────────────────────────────────

def _dct_analysis(file_path: str, gray: np.ndarray) -> dict:
    """
    8×8 DCT block statistics and blockiness measurement.
    Natural camera JPEGs have characteristic DCT coefficient distributions.
    AI images saved as JPEG (especially after web upload / re-compression)
    show anomalous blockiness or double-compression signatures.
    ELA (Error Level Analysis) reveals inconsistent compression history.
    """
    h, w = gray.shape
    dct_ac = []

    for i in range(0, h - 7, 8):
        for j in range(0, w - 7, 8):
            block = gray[i: i + 8, j: j + 8].astype(np.float32) - 128.0
            dct_block = cv2.dct(block)
            dct_ac.extend(dct_block.flatten()[1:])  # skip DC

    dct_ac = np.array(dct_ac, dtype=np.float32)

    # Blockiness: pixel discontinuity ratio at 8-pixel boundaries vs interior
    boundary_diffs, interior_diffs = [], []
    for i in range(0, h - 1):
        d = np.abs(gray[i + 1, :].astype(float) - gray[i, :].astype(float))
        if (i + 1) % 8 == 0:
            boundary_diffs.extend(d.tolist())
        else:
            interior_diffs.extend(d.tolist())
    blockiness = (
        float(np.mean(boundary_diffs) / (np.mean(interior_diffs) + 1e-10))
        if interior_diffs
        else 1.0
    )

    # ELA
    ela_score = 0.0
    try:
        tmp = file_path + "_ela_tmp.jpg"
        orig = Image.open(file_path).convert("RGB")
        orig.save(tmp, "JPEG", quality=90)
        diff = np.array(ImageChops.difference(orig, Image.open(tmp))).astype(float)
        ela_score = float(np.sqrt(np.mean(diff ** 2)))
        os.remove(tmp)
    except Exception:
        pass

    return {
        "dct_kurtosis": float(stats.kurtosis(dct_ac)) if len(dct_ac) > 0 else 3.0,
        "dct_std": float(np.std(dct_ac)),
        "blockiness": blockiness,
        "ela": ela_score,
    }


def _score_dct(feat: dict) -> tuple:
    blockiness = feat["blockiness"]
    ela = feat["ela"]
    k = feat["dct_kurtosis"]

    # Blockiness: natural JPEG ~1.0–1.15
    block_score = float(np.clip(10 - abs(blockiness - 1.06) * 18, 0, 10))

    # ELA: natural JPEG 0.5–2.5
    ela_score = float(np.clip(10 - max(0, ela - 1.0) * 2.2, 0, 10))

    # DCT kurtosis: natural JPEGs have heavy-tailed AC coefficient distribution
    k_score = float(np.clip(k / 4.0 * 10, 0, 10))

    score = block_score * 0.40 + ela_score * 0.40 + k_score * 0.20

    details = []
    if blockiness > 1.25:
        details.append(f"Double JPEG compression signature (blockiness {blockiness:.2f})")
    elif blockiness < 0.92:
        details.append(f"Near-zero JPEG blocking — may be AI PNG converted to JPEG (blockiness {blockiness:.2f})")
    if ela > 4.0:
        details.append(f"High ELA error level ({ela:.1f}) — inconsistent compression history")
    if not details:
        details.append(f"JPEG compression pattern normal (ELA {ela:.1f}, blockiness {blockiness:.2f})")
    return score, "; ".join(details)


# ──────────────────────────────────────────────────────────────
# CHANNEL 6: Local Texture Consistency
# ──────────────────────────────────────────────────────────────

def _texture_consistency(gray: np.ndarray) -> dict:
    """
    Divide image into 32×32 patches, measure per-patch variance.
    Real scenes: moderate variation in texture complexity (natural range CV 0.5–1.4).
    Diffusion models: suspiciously uniform texture (CV < 0.3).
    Some GAN modes: erratic tile repetition (CV > 2.0).
    """
    h, w = gray.shape
    patch_size = 32
    local_vars = []

    for i in range(0, h - patch_size + 1, patch_size):
        for j in range(0, w - patch_size + 1, patch_size):
            patch = gray[i: i + patch_size, j: j + patch_size].astype(float)
            local_vars.append(float(np.var(patch)))

    if not local_vars:
        return {"var_cv": 0.8, "mean_var": 500.0}

    local_vars = np.array(local_vars)
    var_cv = float(np.std(local_vars) / (np.mean(local_vars) + 1e-10))
    return {"var_cv": var_cv, "mean_var": float(np.mean(local_vars))}


def _score_texture(feat: dict) -> tuple:
    cv = feat["var_cv"]
    score = float(np.clip(10 - abs(cv - 0.85) * 5.5, 0, 10))

    if cv < 0.30:
        detail = f"Texture unusually uniform (CV {cv:.2f}) — over-smoothing consistent with diffusion models"
    elif cv > 2.0:
        detail = f"Highly erratic texture distribution (CV {cv:.2f}) — possible GAN tiling artifact"
    else:
        detail = f"Texture complexity naturally varied (CV {cv:.2f})"
    return score, detail


# ──────────────────────────────────────────────────────────────
# CHANNEL 7: Gradient Distribution Analysis
# ──────────────────────────────────────────────────────────────

def _gradient_distribution(gray: np.ndarray) -> dict:
    """
    Natural image gradient magnitudes follow a heavy-tailed distribution.
    AI images often produce more Gaussian-like gradients (fewer extreme edges,
    fewer ultra-smooth regions) — the distribution is more 'even'.
    Sparsity (fraction near-zero) measures how much of the scene is smooth.
    """
    gx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    magnitude = np.sqrt(gx ** 2 + gy ** 2).flatten()

    if len(magnitude) > 100_000:
        idx = np.random.default_rng(42).integers(0, len(magnitude), 100_000)
        magnitude = magnitude[idx]

    sparsity = float(np.sum(magnitude < 5.0) / len(magnitude))
    mag_nz = magnitude[magnitude > 1.0]
    kurtosis_val = float(stats.kurtosis(magnitude))

    return {
        "kurtosis": kurtosis_val,
        "sparsity": sparsity,
    }


def _score_gradient(feat: dict) -> tuple:
    k = feat["kurtosis"]
    sparsity = feat["sparsity"]

    # Heavy-tailed gradients → natural (high kurtosis)
    k_score = float(np.clip(k / 6.0 * 10, 0, 10))

    # Sparsity: 50–75% smooth pixels is typical for natural scenes
    sp_score = float(np.clip(10 - abs(sparsity - 0.62) * 22, 0, 10))

    score = k_score * 0.60 + sp_score * 0.40

    if k < 2:
        detail = f"Gradient distribution near-Gaussian (kurtosis {k:.1f}) — real images have heavier tails"
    else:
        detail = f"Gradient tail behavior within natural range (kurtosis {k:.1f})"
    return score, detail


# ──────────────────────────────────────────────────────────────
# CHANNEL 8: Metadata Forensics
# ──────────────────────────────────────────────────────────────

_AI_SIGNATURES = [
    "stable diffusion", "comfyui", "automatic1111", "a1111", "invoke ai",
    "midjourney", "dall-e", "dall·e", "openai", "adobe firefly",
    "generative fill", "ai generated", "runway ml", "imagen",
    "flux", "sdxl", "novelai", "civitai", "bing image creator",
    "leonardo.ai", "nightcafe", "dreamstudio", "playground ai",
    "dreamlike", "bluewillow", "getimg", "ideogram", "recraft",
]


def _metadata_forensics(file_path: str) -> dict:
    result = {
        "has_exif": False,
        "has_camera_make": False,
        "has_gps": False,
        "software_ai_flag": False,
        "software_tag": None,
        "xmp_ai_flag": False,
        "png_ai_flag": False,
        "icc_size": 0,
        "exif_completeness": 0.0,
    }

    try:
        pil_img = Image.open(file_path)
        exif = pil_img.getexif()

        if exif:
            result["has_exif"] = True
            found = 0
            key_tags = {"Make", "Model", "DateTime", "ExifOffset",
                        "FocalLength", "ISOSpeedRatings", "ExposureTime", "FNumber"}
            for tag_id, value in exif.items():
                tag = TAGS.get(tag_id, str(tag_id))
                if tag in key_tags:
                    found += 1
                if tag == "Make" and value:
                    result["has_camera_make"] = True
                if tag == "Software" and value:
                    val_str = str(value)
                    result["software_tag"] = val_str[:200]
                    if any(s in val_str.lower() for s in _AI_SIGNATURES):
                        result["software_ai_flag"] = True
                if tag == "GPSInfo":
                    result["has_gps"] = True
            result["exif_completeness"] = found / len(key_tags)

        # XMP blob
        xmp_raw = pil_img.info.get("xmp", b"")
        xmp_str = (xmp_raw.decode("utf-8", errors="ignore") if isinstance(xmp_raw, bytes) else str(xmp_raw)).lower()
        if any(s in xmp_str for s in _AI_SIGNATURES):
            result["xmp_ai_flag"] = True

        # PNG text chunks (Stable Diffusion / ComfyUI embed generation params here)
        if hasattr(pil_img, "text") and pil_img.text:
            combined = " ".join(str(v) for v in pil_img.text.values()).lower()
            if any(s in combined for s in _AI_SIGNATURES):
                result["png_ai_flag"] = True
            # SD/ComfyUI always write "parameters" or "workflow" keys
            if any(k in pil_img.text for k in ("parameters", "prompt", "workflow", "ComfyUI")):
                result["png_ai_flag"] = True
                result["software_tag"] = result["software_tag"] or "Stable Diffusion / ComfyUI (PNG chunk)"

        # ICC profile size: camera profiles are typically > 1 KB
        icc = pil_img.info.get("icc_profile", b"")
        result["icc_size"] = len(icc) if icc else 0

    except Exception:
        pass

    return result


def _score_metadata(feat: dict) -> tuple:
    """Returns (score 0–10, detail str, hard_ai_flag bool)"""

    hard_ai = feat["software_ai_flag"] or feat["xmp_ai_flag"] or feat["png_ai_flag"]
    if hard_ai:
        tag = feat.get("software_tag") or "AI image generator"
        return 0.0, f"AI generation software identified: {tag}", True

    score = 5.0  # neutral
    details = []

    if feat["has_exif"]:
        score += 1.0
        if feat["has_camera_make"]:
            score += 1.5
            details.append("Camera make/model in EXIF")
        if feat["has_gps"]:
            score += 1.0
            details.append("GPS coordinates present")
        completeness = feat["exif_completeness"]
        if completeness > 0.5:
            score += 0.5
            details.append(f"Rich EXIF ({completeness*100:.0f}% of key fields)")
    else:
        score -= 0.5
        details.append("No EXIF metadata — common in AI-generated images")

    if feat["icc_size"] > 1000:
        score += 0.5
        details.append("Camera ICC color profile present")

    score = float(np.clip(score, 0, 10))
    detail = "; ".join(details) if details else "Metadata inconclusive"
    return score, detail, False


# ──────────────────────────────────────────────────────────────
# MAIN ENTRY POINT
# ──────────────────────────────────────────────────────────────

def analyze_image_file(file_path: str) -> dict:
    try:
        img = cv2.imread(file_path)
        if img is None:
            return _error("Could not load image file")
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # Run all channels
        srm_feat      = _srm_residuals(gray)
        spectral_feat = _spectral_analysis(gray)
        wavelet_feat  = _wavelet_noise(gray)
        color_feat    = _color_coherence(img)
        dct_feat      = _dct_analysis(file_path, gray)
        texture_feat  = _texture_consistency(gray)
        gradient_feat = _gradient_distribution(gray)
        meta_feat     = _metadata_forensics(file_path)

        # Score each channel
        srm_score,      srm_detail      = _score_srm(srm_feat)
        spectral_score, spectral_detail = _score_spectral(spectral_feat)
        wavelet_score,  wavelet_detail  = _score_wavelet(wavelet_feat)
        color_score,    color_detail    = _score_color(color_feat)
        dct_score,      dct_detail      = _score_dct(dct_feat)
        texture_score,  texture_detail  = _score_texture(texture_feat)
        gradient_score, gradient_detail = _score_gradient(gradient_feat)
        meta_score,     meta_detail, meta_hard = _score_metadata(meta_feat)

        # Weighted ensemble (signal channels only; metadata handled separately)
        weights = {
            "srm":      0.28,
            "spectral": 0.18,
            "wavelet":  0.22,
            "color":    0.14,
            "dct":      0.10,
            "texture":  0.05,
            "gradient": 0.03,
        }
        channel_scores = {
            "srm": srm_score, "spectral": spectral_score, "wavelet": wavelet_score,
            "color": color_score, "dct": dct_score,
            "texture": texture_score, "gradient": gradient_score,
        }
        base = sum(channel_scores[k] * weights[k] for k in weights)

        # Metadata influence / override
        if meta_hard:
            final_raw = min(base, 1.8)               # hard cap — definitive AI signature
        elif meta_feat["has_camera_make"] and meta_feat["has_gps"]:
            final_raw = base * 0.80 + meta_score * 0.20
            final_raw = max(final_raw, 4.5)          # GPS + camera make is strong authentic evidence
        else:
            final_raw = base * 0.90 + meta_score * 0.10

        final_score = int(max(1, min(10, round(final_raw))))

        # Confidence: how much do channels agree?
        score_list = list(channel_scores.values())
        score_std = float(np.std(score_list))
        if score_std < 1.5:
            confidence = "High"
        elif score_std < 2.8:
            confidence = "Medium"
        else:
            confidence = "Low — conflicting signals"

        # Verdict
        if final_score <= 3:
            verdict = "Likely AI-Generated"
            summary = f"Forensic analysis indicates AI generation (score {final_score}/10). Confidence: {confidence}."
        elif final_score <= 6:
            verdict = "Inconclusive"
            summary = f"Mixed signals detected (score {final_score}/10). Manual review recommended."
        else:
            verdict = "Likely Authentic"
            summary = f"Forensic profile consistent with a real camera capture (score {final_score}/10). Confidence: {confidence}."

        insights = [
            {"channel": "Pixel Residuals (SRM)",   "score": round(srm_score, 1),      "detail": srm_detail},
            {"channel": "Frequency Spectrum",       "score": round(spectral_score, 1), "detail": spectral_detail},
            {"channel": "Wavelet Noise",            "score": round(wavelet_score, 1),  "detail": wavelet_detail},
            {"channel": "Color Coherence",          "score": round(color_score, 1),    "detail": color_detail},
            {"channel": "JPEG / DCT Analysis",      "score": round(dct_score, 1),      "detail": dct_detail},
            {"channel": "Texture Consistency",      "score": round(texture_score, 1),  "detail": texture_detail},
            {"channel": "Gradient Distribution",    "score": round(gradient_score, 1), "detail": gradient_detail},
            {"channel": "Metadata Forensics",       "score": round(meta_score, 1),     "detail": meta_detail},
        ]

        return {
            "score": final_score,
            "verdict": verdict,
            "confidence": confidence,
            "explanation": summary,
            "insights": insights,
            "features": {
                "srm_kurtosis":    srm_feat.get("mean_kurtosis"),
                "spectral_slope":  spectral_feat.get("slope"),
                "wavelet_kurtosis":wavelet_feat.get("fine_kurtosis"),
                "blockiness":      dct_feat.get("blockiness"),
                "texture_cv":      texture_feat.get("var_cv"),
                "has_exif":        meta_feat.get("has_exif"),
                "has_camera":      meta_feat.get("has_camera_make"),
            },
        }

    except Exception as exc:
        return _error(f"Analysis error: {exc}")


def _error(msg: str) -> dict:
    return {
        "score": 5,
        "verdict": "Error",
        "confidence": "None",
        "explanation": msg,
        "insights": [],
        "features": {},
    }
