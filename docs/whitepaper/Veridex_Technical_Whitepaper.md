# Veridex Technical Whitepaper: Forensic Deepfake Detection

v1.0.0 | December 2025

## Abstract
Veridex is a multi-modal forensic detection engine capable of identifying AI-generated content in image, audio, and video streams. This paper outlines the detection methodologies, scoring calibration, and performance benchmarks.

## 1. Methodology

### 1.1 Image Forensics (Frequency Domain Analysis)
AI-generated images, particularly from Diffusion and GAN architectures, exhibit specific fingerprints in the frequency domain. Veridex employs **Fast Fourier Transform (FFT)** to map images to the spectral domain.
*   **Feature 1: Azimuthal Integration**: We compute the 1D power spectrum. Real cameras show a 1/f^alpha falloff. AI models often deviate, showing "super-smooth" behavior or specific spikes (checkerboard artifacts).
*   **Feature 2: Noise Residuals**: We assume AI generation lacks the Poisson-Gaussian noise characteristic of CCD/CMOS sensors.

### 1.2 Audio Forensics (Spectral Cutoff Detection)
Neural Vocoders (like HiFi-GAN, MelGAN) often operate at fixed sample rates (e.g., 22.05kHz), resulting in a hard spectral cutoff at the Nyquist frequency.
*   **Method**: We compute the Short-Time Fourier Transform (STFT) and analyze the energy distribution in the 16kHz-22kHz band. Significant energy drop-offs relative to the lower bands trigger a high likelihood of synthesis.

### 1.3 Video Forensics (Temporal Instability)
Text-to-Video models suffer from temporal incoherence.
*   **Method**: Veridex extracts motion vectors and frame-to-frame pixel difference maps. We detect "warping" artifacts where textures shift non-rigidly, a hallmark of current generative video models.

## 2. Scoring System
Veridex normalizes raw forensic distances into a 1-10 integrity score.
*   **Score = 10 - (Artifact_Density * 9)** (Clipping to 1-10).
*   Thresholds:
    *   **< 4.0**: Pattern match with known generative artifacts.
    *   **4.0 - 7.0**: Ambiguous noise profile.
    *   **> 7.0**: Consistent with natural sensor noise.

## 3. Risks and Limitations
*   **Compression**: Heavy JPEG/MP4 compression destroys high-frequency artifacts (the "washout" effect).
*   **Adversarial Attacks**: Models trained to penalize spectral artifacts can evade basic FFT detection.
*   Veridex is an MVP designed for detection of *naive* generation, not state-of-the-art adversarial deepfakes.
