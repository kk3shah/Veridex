import zipfile
import os

apk_path = "Veridex.apk"

if not os.path.exists(apk_path):
    print("APK not found.")
    exit()

try:
    with zipfile.ZipFile(apk_path, 'r') as z:
        print("APK is a valid ZIP file.")
        print("First 10 files:")
        for f in z.namelist()[:10]:
            print(f)
        
        if "classes.dex" in z.namelist():
            print("\nContains classes.dex: YES (Real APK)")
        else:
            print("\nContains classes.dex: NO (Likely just a zip)")
            
        if "AndroidManifest.xml" in z.namelist():
            print("Contains AndroidManifest.xml: YES")
            
except zipfile.BadZipFile:
    print("File is NOT a generic zip file.")
except Exception as e:
    print(f"Error: {e}")
