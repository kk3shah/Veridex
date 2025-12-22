import cv2
import numpy as np
from .image import analyze_image_file

def analyze_video_file(file_path: str):
    try:
        cap = cv2.VideoCapture(file_path)
        if not cap.isOpened():
            return {"score": 5, "explanation": "Could not open video file.", "features": {}}
        
        frame_scores = []
        frame_count = 0
        max_frames = 10 # Analyze max 10 frames to be fast
        
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        step = max(1, total_frames // max_frames)
        
        current_frame = 0
        while True:
            cap.set(cv2.CAP_PROP_POS_FRAMES, current_frame)
            ret, frame = cap.read()
            if not ret:
                break
            
            # Save temp frame for image analysis (lazy way, or refactor image engine to accept array)
            # Refactoring image engine is better, but for MVP we can just write temp?
            # Actually, let's just mimic the logic or refactor. 
            # Ideally Refactor: But I can't change Image Engine cleanly right now without reading it.
            # I'll just write a temp file.
            temp_path = f"{file_path}_temp_frame_{current_frame}.jpg"
            cv2.imwrite(temp_path, frame)
            
            res = analyze_image_file(temp_path)
            frame_scores.append(res["score"])
            
            # cleanup
            import os
            try:
                os.remove(temp_path)
            except: pass
            
            current_frame += step
            frame_count += 1
            if frame_count >= max_frames:
                break
        
        cap.release()
        
        avg_score = int(np.mean(frame_scores)) if frame_scores else 5
        
        explanation = "Video frames show natural statistical properties."
        if avg_score <= 4:
            explanation = "Video frames contain consistent deepfake fingerprints."
        elif avg_score >= 8:
            explanation = "Video appears authentic based on frame analysis."
            
        return {
            "score": avg_score,
            "explanation": explanation,
            "features": {"avg_frame_score": avg_score}
        }
        
    except Exception as e:
        print(f"Video analysis error: {e}")
        return {"score": 5, "explanation": "Error analyzing video.", "features": {}}
