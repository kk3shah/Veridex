# Veridex User Guide

## Introduction
Veridex is a forensic AI-generation detection system designed to identify synthetic media across Images, Audio, and Video. It provides a simple 1-10 "Authenticity Score".

- **1-3 (RED)**: Likely AI-Generated (High Risk)
- **4-6 (AMBER)**: Inconclusive / Suspicious (Medium Risk)
- **7-10 (GREEN)**: Likely Authentic / Human (Low Risk)

## Getting Started

### 1. Launching the App
Run the following command in the terminal to start the backend and frontend:
```bash
python backend/main.py
```
Then open your browser to: `http://localhost:8000`

### 2. Analyzing Media
1. Drag and drop an **Image (JPG, PNG)**, **Audio (MP3, WAV)**, or **Video (MP4)** into the upload zone.
2. Click **"Run Forensic Analysis"**.
3. Wait for the engine to process artifacts (FFT, Spectral Analysis, Temporal Consistency).
4. Review the **Score** and **Forensic Explanation**.

## Understanding the Results

### Image Forensics
Veridex looks for:
- **Grid Artifacts**: Common in GANs and early Diffusion models.
- **Spectral Anomalies**: Unusually smooth high-frequency components.

### Audio Forensics
Veridex checks for:
- **Spectral Hard-Cutoffs**: Many TTS models output audio only up to 16kHz or 22kHz, leaving a "dead zone" at high frequencies.
- **Phase Incoherence**: Metallic robotic artifacts.

### Video Forensics
Veridex analyzes:
- **Temporal Stability**: Generative video often "breathes" or warps unnaturally over time.
- **Frame Consistency**: Checking individual frames for deepfake fingerprints.

## Disclaimer
Veridex provides a probabilistic assessment based on known forensic artifacts. A "Red" score indicates the presence of artifacts common in AI media, but is not definitive proof of intent. Always verify with multiple sources.
