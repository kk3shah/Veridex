import os
import sys

# Add the project root to sys.path
sys.path.append(os.getcwd())

from backend.forensic_engine.image import analyze_image_file

def main():
    image_paths = [
        # Batch 1
        r"C:/Users/kusha/.gemini/antigravity/brain/4547afce-5ce4-49e7-921c-17bec295349c/uploaded_image_1766022792362.jpg",
        # Batch 2
        r"C:/Users/kusha/.gemini/antigravity/brain/4547afce-5ce4-49e7-921c-17bec295349c/uploaded_image_0_1766023011980.jpg",
        r"C:/Users/kusha/.gemini/antigravity/brain/4547afce-5ce4-49e7-921c-17bec295349c/uploaded_image_1_1766023011980.jpg",
        # Batch 3
        r"C:/Users/kusha/.gemini/antigravity/brain/4547afce-5ce4-49e7-921c-17bec295349c/uploaded_image_0_1766023140122.jpg",
        r"C:/Users/kusha/.gemini/antigravity/brain/4547afce-5ce4-49e7-921c-17bec295349c/uploaded_image_1_1766023140122.jpg",
        r"C:/Users/kusha/.gemini/antigravity/brain/4547afce-5ce4-49e7-921c-17bec295349c/uploaded_image_2_1766023140122.jpg",
        r"C:/Users/kusha/.gemini/antigravity/brain/4547afce-5ce4-49e7-921c-17bec295349c/uploaded_image_3_1766023140122.jpg"
    ]
    
    print(f"{'Image':<20} | {'Score':<6} | {'Conclusion':<25}")
    print("-" * 60)

    for path in image_paths:
        if not os.path.exists(path):
            print(f"{os.path.basename(path):<20} | ERROR  | File Not Found")
            continue

        result = analyze_image_file(path)
        score = result['score']
        
        if score <= 3:
            prediction = "AI Generated"
        elif score <= 6:
            prediction = "Suspicious"
        else:
            prediction = "Real"
        
        print(f"{os.path.basename(path):<20} | {score:<6} | {prediction:<25}")
        print(f"  > Metrics: {result['explanation']}")

if __name__ == "__main__":
    main()
