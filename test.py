import boto3
from botocore import UNSIGNED
from botocore.client import Config
import os

# S3 client (unsigned public access)
s3 = boto3.client("s3", config=Config(signature_version=UNSIGNED))

bucket = "digitalcorpora"

# Metadata files to download
metadata_files = [
    "corpora/files/CC-MAIN-2021-31-PDF-UNTRUNCATED/zipfiles/0000-0999/0000.zip",
]

# Local output folder
output_folder = "metadata_downloads"
os.makedirs(output_folder, exist_ok=True)

print("Starting metadata download...\n")

for key in metadata_files:
    filename = key.split("/")[-1]      # extract only the file name
    local_path = os.path.join(output_folder, filename)

    print(f"Downloading: {key}")
    s3.download_file(bucket, key, local_path)
    print(f"Saved → {local_path}\n")

print("\nAll metadata files downloaded successfully!")
