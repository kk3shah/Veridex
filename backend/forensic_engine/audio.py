import librosa
import numpy as np

def analyze_audio_file(file_path: str):
    try:
        # Load Audio
        y, sr = librosa.load(file_path, sr=None)
        
        # 1. Spectral Analysis
        # AI models often have a hard cutoff at 8kHz, 16kHz, or 24kHz depending on sampling rate
        # We calculate energy in the upper frequency band.
        
        spec = np.abs(librosa.stft(y))
        freqs = librosa.fft_frequencies(sr=sr)
        
        # Calculate mean energy per frequency bin
        mean_spec = np.mean(spec, axis=1)
        
        # Find frequency where energy drops to near zero
        # Heuristic: Check energy above 16kHz if sr > 32k
        
        score = 8
        explanation = "Audio shows natural spectral usage."
        
        # Normalize spectrum
        norm_spec = mean_spec / (np.max(mean_spec) + 1e-9)
        
        # Check for cutoff
        # e.g. if >90% of energy is below 16kHz but SR is 44.1kHz
        cutoff_idx = np.searchsorted(freqs, 16000)
        if cutoff_idx < len(norm_spec):
            high_freq_energy = np.mean(norm_spec[cutoff_idx:])
            if high_freq_energy < 0.001:
                score = 3
                explanation = "Unnatural spectral cutoff detected (typical of older TTS/Vocoders)."
            elif high_freq_energy < 0.01:
                score = 5
                explanation = "Low high-frequency fidelity."
        
        return {
            "score": score,
            "explanation": explanation,
            "features": {"high_freq_energy": float(high_freq_energy) if cutoff_idx < len(norm_spec) else 0.0}
        }
        
    except Exception as e:
        print(f"Audio analysis error: {e}")
        return {"score": 5, "explanation": "Error analyzing audio.", "features": {}}
