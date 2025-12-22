import os
from PIL import Image, ExifTags

def get_exif_data(path):
    try:
        img = Image.open(path)
        exif_data = img._getexif()
        if not exif_data:
            return None
        
        exif = {
            ExifTags.TAGS.get(k, k): v
            for k, v in exif_data.items()
            if k in ExifTags.TAGS
        }
        return exif
    except Exception as e:
        return None

def scan_metadata(directory):
    if not os.path.exists(directory):
        print(f"Directory {directory} not found.")
        return

    print(f"{'Filename':<40} | {'Software/Make':<30} | {'Model':<20}")
    print("-" * 100)
    
    for f in os.listdir(directory):
        path = os.path.join(directory, f)
        if os.path.isfile(path):
            exif = get_exif_data(path)
            software = "N/A"
            model = "N/A"
            
            if exif:
                software = str(exif.get("Software", exif.get("Make", "N/A")))
                model = str(exif.get("Model", "N/A"))
            
            print(f"{f[-35:]:<40} | {software[:30]:<30} | {model[:20]:<20}")

if __name__ == "__main__":
    scan_metadata("uploads")
