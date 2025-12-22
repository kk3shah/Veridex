import os
import subprocess
import shutil

# --- CONFIGURATION (EDIT THESE FOR NEW PROJECTS) ---
PROJECT_SOURCE = "frontend/ios"  # Path to your HTML/JS/CSS files
APP_NAME = "MyApp"               # Name of the App
PACKAGE_ID = "com.example.app"   # Package ID (unique)
OUTPUT_NAME = "MyApp.apk"        # Output file name
# ---------------------------------------------------

# Constants
DOCKER_IMAGE = "beevelop/cordova"
CONTAINER_NAME = f"{APP_NAME.lower()}_builder"
SOURCE_ABS = os.path.abspath(PROJECT_SOURCE)

def run_cmd(cmd):
    """Run a command inside the Docker container safely."""
    safe_cmd = cmd.replace('"', '\\"')
    full_cmd = f'docker exec {CONTAINER_NAME} sh -c "{safe_cmd}"'
    print(f"Running: {safe_cmd}")
    result = subprocess.run(full_cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        print("STDERR:", result.stderr)
        raise subprocess.CalledProcessError(result.returncode, full_cmd)

def build():
    try:
        if not os.path.exists(SOURCE_ABS):
            print(f"Error: Source directory '{SOURCE_ABS}' not found.")
            return

        print(f"--- Building {APP_NAME} from {SOURCE_ABS} ---")

        # 1. Start Builder Container
        print("[1/5] Starting Docker Container...")
        subprocess.run(f"docker rm -f {CONTAINER_NAME}", shell=True, capture_output=True) # Cleanup old
        subprocess.run(
            f"docker run -d --name {CONTAINER_NAME} -v {SOURCE_ABS}:/source {DOCKER_IMAGE} tail -f /dev/null", 
            shell=True, check=True
        )

        # 2. Create Project
        print("[2/5] Creating Project Structure...")
        # Create at /app
        run_cmd(f"cordova create /app {PACKAGE_ID} {APP_NAME}")
        
        # 3. Inject Source Code
        print("[3/5] Injecting Copying Source Files...")
        # Clean default www and copy ours
        run_cmd("rm -rf /app/www/*")
        run_cmd("cp -r /source/* /app/www/")

        # 4. Add Android Platform
        print("[4/5] Adding Android Platform...")
        # Skip telemetry to avoid hangs
        run_cmd("cd /app && cordova platform add android")

        # 5. Build APK
        print("[5/5] Compiling APK...")
        run_cmd("cd /app && cordova build android")

        # 6. Extract
        print(f"--- Extracting {OUTPUT_NAME} ---")
        subprocess.run(
            f"docker cp {CONTAINER_NAME}:/app/platforms/android/app/build/outputs/apk/debug/app-debug.apk ./{OUTPUT_NAME}", 
            shell=True, check=True
        )
        print(f"\nSUCCESS! Created {OUTPUT_NAME}")

    except Exception as e:
        print(f"\nBUILD FAILED: {e}")
    finally:
        print("Cleanup: Removing container...")
        subprocess.run(f"docker rm -f {CONTAINER_NAME}", shell=True, capture_output=True)

if __name__ == "__main__":
    build()
