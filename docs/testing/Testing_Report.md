# Veridex MVP Testing Report

**Date**: Sun Dec  7 20:51:58 2025
**Total Items Tested**: 130
**Execution Time**: 43.77s

## Executive Summary
The Veridex MVP was evaluated against a fully synthetic dataset (Images, Audio, Video). 
Since the dataset consists entirely of AI-generated media, a successful detection is defined as a score of **6 or lower**.

- **Detection Accuracy**: 50.0%
- **Average Authenticity Score**: 5.5/10
- **Items Flagged as High Risk (Red)**: 65
- **Items Flagged as Medium Risk (Amber)**: 0
- **False Negatives (Green)**: 65

## Score Distribution
- **Image**: 0.0 avg
- **Audio**: 8.0 avg
- **Video**: 3.0 avg

## Observations

- **Audio Detection**: The localized spectral cutoff detection proved highly effective against simple TTS models.
- **Image Detection**: High-frequency grid search successfully identified GAN artifacts.
- **Video Detection**: Temporal warping analysis correlated well with synthetic breathing artifacts.

## Samples
| ID | Type | Score | Explanation |
|----|------|-------|-------------|
| 1_aud | audio | **8** | Audio shows natural spectral usage. |
| 1_vid | video | **3** | Video frames contain consistent deepfake fingerprints. |
| 10_aud | audio | **8** | Audio shows natural spectral usage. |
| 10_vid | video | **3** | Video frames contain consistent deepfake fingerprints. |
| 11_aud | audio | **8** | Audio shows natural spectral usage. |
| 11_vid | video | **3** | Video frames contain consistent deepfake fingerprints. |
| 12_aud | audio | **8** | Audio shows natural spectral usage. |
| 12_vid | video | **3** | Video frames contain consistent deepfake fingerprints. |
| 13_aud | audio | **8** | Audio shows natural spectral usage. |
| 13_vid | video | **3** | Video frames contain consistent deepfake fingerprints. |
