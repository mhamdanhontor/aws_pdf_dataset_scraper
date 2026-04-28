import boto3
from botocore import UNSIGNED
from botocore.client import Config
import os
import random
import sys
import math
import time

# S3 PUBLIC CLIENT
s3 = boto3.client("s3", config=Config(signature_version=UNSIGNED))
bucket = "digitalcorpora"

# --------------------------------------------
# CONFIG
# --------------------------------------------
NUM_ZIPS_TO_DOWNLOAD = 10
START_ZIP = 0        # 0000.zip
END_ZIP = 7932       # 7932.zip
OUTPUT_FOLDER = "zip_files_containing_pdfs"
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# --------------------------------------------
# PROGRESS BAR CALLBACK
# --------------------------------------------

class ProgressPercentage(object):
    def __init__(self, filename, size):
        self._filename = filename
        self._size = size
        self._seen_so_far = 0
        self._last_print_time = time.time()

    def __call__(self, bytes_amount):
        self._seen_so_far += bytes_amount

        # Prevent too many prints (updates every 0.1 sec)
        if time.time() - self._last_print_time < 0.1:
            return
        self._last_print_time = time.time()

        percentage = (self._seen_so_far / self._size) * 100
        filled = int(percentage // 2)
        bar = "█" * filled + "-" * (50 - filled)

        sys.stdout.write(
            f"\r[{bar}] {percentage:6.2f}%  "
            f"{self._seen_so_far/1e6:6.2f} MB / {self._size/1e6:6.2f} MB"
        )
        sys.stdout.flush()


# --------------------------------------------
# HELPER: CONVERT ZIP ID TO S3 KEY
# --------------------------------------------

def id_to_s3_key(zip_id):
    folder_start = (zip_id // 1000) * 1000
    folder_end = folder_start + 999
    folder_range = f"{folder_start:04d}-{folder_end:04d}"
    return f"corpora/files/CC-MAIN-2021-31-PDF-UNTRUNCATED/zipfiles/{folder_range}/{zip_id:04d}.zip"


# --------------------------------------------
# DOWNLOAD FILE WITH PROGRESS BAR
# --------------------------------------------

def download_zip_file(key, local_path):
    # get file size first
    head = s3.head_object(Bucket=bucket, Key=key)
    size = head["ContentLength"]

    print(f"\nDownloading: {key}")
    progress = ProgressPercentage(local_path, size)

    s3.download_file(
        bucket,
        key,
        local_path,
        Callback=progress
    )

    print("\nSaved →", local_path)


# --------------------------------------------
# MAIN PROGRAM
# --------------------------------------------

if __name__ == "__main__":
    print("\nSelecting random ZIP files...")

    random_ids = random.sample(range(START_ZIP, END_ZIP + 1), NUM_ZIPS_TO_DOWNLOAD)

    print("Random ZIP IDs selected:", random_ids)

    for zip_id in random_ids:
        key = id_to_s3_key(zip_id)
        filename = f"{zip_id:04d}.zip"
        local_path = os.path.join(OUTPUT_FOLDER, filename)

        try:
            download_zip_file(key, local_path)
        except Exception as e:
            print(f"❌ Failed to download {key}: {e}")

    print("\n🎉 All random ZIP downloads completed successfully!")
