# Veridex - Forensic AI Detection System

![Veridex Logo](assets/logo/veridex_logo.png)

Veridex is an autonomous full-stack forensic engine capable of detecting AI-generated content across **Image**, **Audio**, and **Video** modalities. It provides a simple **1-10 Authenticity Score**.

## Features

- **Multi-Modal Detection**: Supports JPG/PNG, WAV/MP3, and MP4.
- **Scientific Forensics**: Uses FFT, Spectral Analysis, and Temporal Consistency checks.
- **Synthetically Grounded**: Developed and tested against a dataset of 300+ AI-generated samples.
- **Privacy First**: Analysis runs locally (or on private cloud); no data is sent to third-party APIs.

## Installation

### Prerequisites
- Python 3.9+
- Node.js (Optional, frontend runs via CDN if Node matches)
- FFmpeg (for video processing, handled by OpenCV)

### Setup
1. Clone the repo
2. Install dependencies:
   ```bash
   pip install -r backend/requirements.txt
   ```
3. Run the System (Backend + Frontend Host):
   ```bash
   python backend/main.py
   ```
4. Access the UI at `http://localhost:8000`

## Architecture

- **Backend**: FastAPI (Python)
- **Engines**: OpenCV, Librosa, NumPy
- **Frontend**: React (No-Build/CDN) + TailwindCSS
- **Dataset**: Auto-procured synthetic dataset (Images: StyleGAN/TPDNE, Audio: TTS, Video: Temporal Warp).

## License
MIT
