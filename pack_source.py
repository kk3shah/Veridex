import shutil
import os

source_dir = "frontend/ios"
output_filename = "veridex_build_source"
format = "zip"

# Ensure clean slate
if os.path.exists(output_filename + "." + format):
    os.remove(output_filename + "." + format)

shutil.make_archive(output_filename, format, source_dir)
print(f"Created {output_filename}.{format}")
