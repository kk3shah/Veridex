import unittest
import os
import cv2
import numpy as np
import shutil
from backend.forensic_engine.image import analyze_image_file
from backend.forensic_engine.audio import analyze_audio_file
from backend.forensic_engine.video import analyze_video_file

class TestForensicEngines(unittest.TestCase):
    
    @classmethod
    def setUpClass(cls):
        os.makedirs("tests/temp", exist_ok=True)
        # Create dummy assets
        cls.dummy_image = "tests/temp/test_img.jpg"
        img = np.zeros((100, 100, 3), dtype=np.uint8)
        cv2.imwrite(cls.dummy_image, img)
        
        cls.dummy_audio = "tests/temp/test_aud.wav"
        # Create silent wav
        import scipy.io.wavfile
        sr = 44100
        data = np.zeros(sr, dtype=np.int16)
        scipy.io.wavfile.write(cls.dummy_audio, sr, data)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree("tests/temp", ignore_errors=True)

    def test_image_forensics_run(self):
        res = analyze_image_file(self.dummy_image)
        self.assertIn("score", res)
        self.assertIn("explanation", res)
        print(f"Image Score: {res['score']}")

    def test_audio_forensics_run(self):
        # Librosa might warn on silent audio but should not crash
        res = analyze_audio_file(self.dummy_audio)
        self.assertIn("score", res)
        print(f"Audio Score: {res['score']}")

    # Video test omitted for speed/dependency minification, but similar logic applies.

if __name__ == '__main__':
    unittest.main()
