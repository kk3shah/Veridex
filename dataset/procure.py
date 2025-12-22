import os
import time
import random
import requests
import cv2
import numpy as np
from gtts import gTTS

# Configuration
COUNT = 100
DIRS = {
    "image": "dataset/images",
    "audio": "dataset/audio",
    "video": "dataset/videos"
}

def ensure_dirs():
    for d in DIRS.values():
        os.makedirs(d, exist_ok=True)

def fetch_image(index):
    try:
        # Use a random param to bypass caching if necessary, 
        # though TPDNE usually refreshes on new connection.
        url = f"https://thispersondoesnotexist.com/image?r={random.random()}"
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            path = os.path.join(DIRS["image"], f"ai_image_{index}.jpg")
            with open(path, "wb") as f:
                f.write(resp.content)
            return path
    except Exception as e:
        print(f"Error fetching image {index}: {e}")
    return None

def generate_audio(index):
    try:
        text = f"This is synthetic generated audio sample number {index}. It contains characteristic spectral artifacts."
        path = os.path.join(DIRS["audio"], f"ai_audio_{index}.mp3")
        # Using gTTS (Google Text-to-Speech) which effectively is an AI/ML model
        tts = gTTS(text=text, lang='en')
        tts.save(path)
        return path
    except Exception as e:
        print(f"Error generating audio {index}: {e}")
    return None

def generate_video(index, image_path):
    try:
        path = os.path.join(DIRS["video"], f"ai_video_{index}.mp4")
        if not image_path or not os.path.exists(image_path):
            # perform fallback if image missing: generate random noise frame
            frame = np.random.randint(0, 255, (512, 512, 3), dtype=np.uint8)
        else:
            frame = cv2.imread(image_path)
            frame = cv2.resize(frame, (512, 512))

        # Video Codec
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(path, fourcc, 30.0, (512, 512))

        # Create a "Breathing" / Warp effect to simulate AI Video artifacts
        rows, cols, _ = frame.shape
        
        for i in range(90): # 3 seconds @ 30fps
            # Calculate warp map
            # Simple simulation of "temporal instability"
            amp = 5.0 * np.sin(i * 0.1)
            
            # Shift pixels slightly
            M = np.float32([[1, 0, amp], [0, 1, 0]])
            warped = cv2.warpAffine(frame, M, (cols, rows))
            
            # Maybe add some noise
            noise = np.random.normal(0, 2, warped.shape).astype(np.uint8)
            warped = cv2.add(warped, noise)

            out.write(warped)

        out.release()
        return path
    except Exception as e:
        print(f"Error generating video {index}: {e}")
    return None

def main():
    print("Starting Veridex Dataset Procurement...")
    ensure_dirs()
    
    manifest = []
    
    for i in range(1, COUNT + 1):
        print(f"Processing item {i}/{COUNT}...")
        
        # 1. Image
        img_path = fetch_image(i)
        time.sleep(1.5) # Be nice to the server

        # 2. Audio
        aud_path = generate_audio(i)
        
        # 3. Video (derived from image to save bandwidth/compute)
        vid_path = generate_video(i, img_path)
        
        manifest.append({
            "id": i,
            "image": img_path,
            "audio": aud_path,
            "video": vid_path,
            "source": "synthetic_procurement"
        })
    
    # Save manifest
    import json
    with open("dataset/manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)
        
    print("Procurement Complete.")

if __name__ == "__main__":
    main()
