# Veridex: Product Use Cases & Roadmap

## 1. Product Overview
Veridex is an enterprise-grade forensic detection system for AI-generated media. In an era of deepfakes and synthetic misinformation, Veridex provides a layer of trust.

## 2. Core Use Cases

### 2.1 News & Journalism Verification
*   **Problem**: Rapid spread of AI-generated images during breaking news (e.g., fake disasters, political events).
*   **Solution**: Journalists upload incoming media to Veridex.
*   **Flow**: Upload Image -> Score 2/10 (High Risk) -> Flag for manual review -> Prevent false reporting.

### 2.2 Social Media Moderation
*   **Problem**: Platforms flooded with automated synthetic spam.
*   **Solution**: Integrate Veridex API into content ingestion pipelines.
*   **Flow**: User posts video -> API checks frames -> Score 4/10 -> Add "AI-Generated" label automatically.

### 2.3 Legal & KYC Identity Verification
*   **Problem**: Deepfaked video calls or ID photos used for fraud.
*   **Solution**: Banks run video KYC snippets through Veridex.
*   **Flow**: Video Interview recording -> Analyze -> Detect "Breathing" Artifacts -> Reject KYC application.

## 3. User Personas
*   **The Fact-Checker**: Needs detailed forensic explanations (Spectral Analysis).
*   **The Moderator**: Needs quick Red/Green signals.
*   **The Developer**: Needs API integration (REST).

## 4. Roadmap

| Phase | Feature | Timeline |
|-------|---------|----------|
| **MVP** | Local Forensics (FFT, Spectral, Temporal) | **Delivered** |
| v1.1 | PDF Report Generation Export | Q1 2026 |
| v1.2 | Chrome Extension for web-based verification | Q2 2026 |
| v2.0 | Neural Network Model (ResNet-50) Integration | Q3 2026 |

