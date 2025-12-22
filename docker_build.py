import os
import subprocess
import shutil

# Configuration
SOURCE_DIR = os.path.abspath("frontend/ios")
DOCKER_IMAGE = "beevelop/cordova"
CONTAINER_NAME = "veridex_builder"
APP_NAME = "Veridex"
PKG_NAME = "com.veridex.app"

def run_docker_cmd(cmd):
    # Escape double quotes for the shell wrapper
    safe_cmd = cmd.replace('"', '\\"')
    full_cmd = f'docker exec {CONTAINER_NAME} sh -c "{safe_cmd}"'
    print(f"Running: {full_cmd}")
    result = subprocess.run(full_cmd, shell=True, capture_output=True, text=True)
    print("STDOUT:", result.stdout)
    print("STDERR:", result.stderr)
    if result.returncode != 0:
        raise subprocess.CalledProcessError(result.returncode, full_cmd, output=result.stdout, stderr=result.stderr)

try:
    # 1. Start Container (Keeping it alive)
    print("Starting Builder Container...")
    subprocess.run(f"docker run -d --name {CONTAINER_NAME} -v {SOURCE_DIR}:/source {DOCKER_IMAGE} tail -f /dev/null", shell=True, check=True)

    # 2. Scaffold Cordova App (Absolute Path)
    print("Scaffolding Cordova App...")
    run_docker_cmd(f"cordova create /app {PKG_NAME} {APP_NAME}")
    
    # 3. Inject Source Code
    print("Injecting Source Code...")
    run_docker_cmd("rm -rf /app/www/*")
    run_docker_cmd("cp -r /source/* /app/www/")
    
    # DEBUG PROBES
    print("--- DEBUG PROBES ---")
    run_docker_cmd("ls -la /app")
    print("--------------------")

    # 4. Add Android Platform
    print("Adding Android Platform...")
    # NOTE: run_docker_cmd wraps in 'sh -c', so we can use cd or we can just assume -w /app
    # run_docker_cmd("cd /app && cordova telemetry off") # SKIP TELEMETRY
    run_docker_cmd("cd /app && cordova platform add android")

    # 5. Build
    print("Building APK...")
    run_docker_cmd("cd /app && cordova build android")

    # 6. Extract APK
    print("Extracting APK...")
    subprocess.run(f"docker cp {CONTAINER_NAME}:/app/platforms/android/app/build/outputs/apk/debug/app-debug.apk ./Veridex_v2.apk", shell=True, check=True)
    
    print("SUCCESS: Veridex_v2.apk created.")

except subprocess.CalledProcessError as e:
    print(f"Build Failed: {e}")
finally:
    # Cleanup
    print("Cleaning up container...")
    subprocess.run(f"docker rm -f {CONTAINER_NAME}", shell=True)
