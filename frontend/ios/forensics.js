/**
 * Veridex Client-Side Forensic Engine
 * Ported from image.py to JavaScript/WebAssembly
 */

export async function analyzeImageLocal(imageElement) {
    if (!window.cv) {
        throw new Error("OpenCV.js not loaded yet");
    }

    const { cv } = window;
    let src = cv.imread(imageElement);
    let gray = new cv.Mat();
    cv.cvtColor(src, gray, cv.COLOR_RGBA2GRAY);

    // 1. Noise Analysis
    let denoised = new cv.Mat();
    cv.medianBlur(gray, denoised, 3);

    let noiseImg = new cv.Mat();
    cv.absdiff(gray, denoised, noiseImg);

    // Get noise pixel data for stats
    const noiseData = noiseImg.data;
    const { variance, kurtosis } = calculateStats(noiseData);

    // 2. Structural (Sharpness)
    let laplacian = new cv.Mat();
    cv.Laplacian(gray, laplacian, cv.CV_64F);
    const lapVar = calculateVariance(laplacian.data64F);

    // 3. Spectral (FFT Peakiness)
    const peakiness = calculateFFTPeakiness(gray);

    // Clean up WASM memory
    src.delete();
    gray.delete();
    denoised.delete();
    noiseImg.delete();
    laplacian.delete();

    // --- Scoring Logic (Tuned for Mobile/Web V10) ---
    // Noise: Penalize extreme high noise, AND now penalize "Too Smooth" (Waxy AI)
    let s_nvar = 0;
    if (variance < 50) {
        // Penalize smoothness: 0 var -> 0 score. 50 var -> 10 score.
        s_nvar = Math.min(variance / 5, 10);
    } else {
        // Existing logic for high noise
        s_nvar = 10 - Math.min(Math.max((variance - 50) / 45, 0), 9);
    }

    const current_kurt = Math.max(1.0, kurtosis);
    const s_nkur = 10 - Math.min(Math.max((Math.log10(current_kurt) - 0.47) * 6, 0), 9);

    // Spectral: Relaxed for Real Images (Picsum/Mobile)
    // Real sharp images have normalized peakiness > 60-70.
    // Threshold set to 80.0.
    const s_fft = 10 - Math.min(Math.max((peakiness - 80.0) * 0.2, 0), 7);

    // Structural: Sharpness
    // Divisor 5 handles faint detail (Real Picsum ~20-50 -> Score 4-10)
    const s_lap = Math.min(Math.max(lapVar / 5, 1), 10);

    // Weighted Ensemble - Shifted reliability to Structural/Noise
    const noise_weight = (s_nvar * 0.4) + (s_nkur * 0.6);
    const spectral_weight = s_fft;
    const structural_weight = (s_lap * 1.0);

    // Modified Weights: V10 Balanced
    let final_score = (noise_weight * 0.20) + (spectral_weight * 0.30) + (structural_weight * 0.50);

    const final_int = Math.max(1, Math.min(10, Math.round(final_score)));

    // Risk Band
    let risk_band = "green";
    if (final_int <= 3) risk_band = "red";
    else if (final_int <= 6) risk_band = "amber";

    const breakdown = [
        `Authenticity: ${final_score.toFixed(1)}/10`,
        `Noise(${noise_weight.toFixed(1)})`,
        `Spectral(${spectral_weight.toFixed(1)})`,
        `Struct(${structural_weight.toFixed(1)})`
    ];

    return {
        id: Math.random().toString(36).substr(2, 9),
        score: final_int,
        risk_band: risk_band,
        explanation: breakdown.join(" | "),
        timestamp: Date.now() / 1000
    };
}

function calculateStats(data) {
    let n = data.length;
    let mean = 0;
    for (let i = 0; i < n; i++) mean += data[i];
    mean /= n;

    let m2 = 0;
    let m4 = 0;
    for (let i = 0; i < n; i++) {
        let diff = data[i] - mean;
        let d2 = diff * diff;
        m2 += d2;
        m4 += d2 * d2;
    }

    const variance = m2 / n;
    // Kurtosis formula: (m4 / n) / (m2 / n)^2 - 3
    const kurtosis = (m4 / n) / (Math.pow(m2 / n, 2)) - 3;

    return { variance, kurtosis };
}

function calculateVariance(data) {
    let n = data.length;
    let mean = 0;
    for (let i = 0; i < n; i++) mean += data[i];
    mean /= n;

    let m2 = 0;
    for (let i = 0; i < n; i++) {
        let diff = data[i] - mean;
        m2 += diff * diff;
    }
    return m2 / n;
}

function calculateFFTPeakiness(gray) {
    const { cv } = window;
    let optimalRows = cv.getOptimalDFTSize(gray.rows);
    let optimalCols = cv.getOptimalDFTSize(gray.cols);
    let padded = new cv.Mat();
    cv.copyMakeBorder(gray, padded, 0, optimalRows - gray.rows, 0, optimalCols - gray.cols, cv.BORDER_CONSTANT, new cv.Scalar(0));

    let planes = new cv.MatVector();
    let complexI = new cv.Mat();
    let plane0 = new cv.Mat();
    padded.convertTo(plane0, cv.CV_32F);
    let plane1 = new cv.Mat.zeros(padded.rows, padded.cols, cv.CV_32F);
    planes.push_back(plane0);
    planes.push_back(plane1);
    cv.merge(planes, complexI);

    cv.dft(complexI, complexI);

    cv.split(complexI, planes);
    cv.magnitude(planes.get(0), planes.get(1), planes.get(0));
    let mag = planes.get(0);

    // Sum and Max for peakiness
    let minMax = cv.minMaxLoc(mag);

    // cv.sum is often missing in stripped builds, use cv.mean * area
    let meanVec = cv.mean(mag);
    let meanVal = meanVec[0];
    let sumVal = meanVal * mag.rows * mag.cols;

    // peakiness = max / mean
    const peakiness = minMax.maxVal / (meanVal + 1e-8);

    // Cleanup
    padded.delete(); planes.delete(); complexI.delete(); plane0.delete(); plane1.delete();

    // Normalization: In JS, max frequency can be very high. 
    // We want a range where > 1.8 starts penalizing.
    // UPDATE V5: Cap raised to 100 to allow detection of super-high peaks > 12.0
    return Math.min(peakiness / 80, 100);
}
