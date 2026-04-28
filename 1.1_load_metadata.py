import boto3
from botocore.client import Config
import csv
from botocore import UNSIGNED
BUCKET = "digitalcorpora"
PREFIX = "corpora/files/CC-MAIN-2021-31-PDF-UNTRUNCATED/"
OUTPUT_FILE = "metadata.csv"


def get_s3_client():
    """Creates anonymous S3 client for public datasets."""
    return boto3.client(
        "s3",
        config=Config(signature_version="unsigned")
    )


def fetch_metadata():
    s3 = boto3.client(
    "s3",
    config=Config(signature_version=UNSIGNED)
)

    print("🔗 Connecting to S3 bucket:", BUCKET)
    print("📂 Prefix:", PREFIX)
    print("📄 Output file:", OUTPUT_FILE)

    paginator = s3.get_paginator("list_objects_v2")

    rows = []
    total = 0

    print("\n⏳ Fetching metadata... This may take time.\n")

    for page in paginator.paginate(Bucket=BUCKET, Prefix=PREFIX):
        if "Contents" not in page:
            continue

        for obj in page["Contents"]:
            key = obj["Key"]

            # Skip directories
            if key.endswith("/"):
                continue

            # Only PDF files
            if not key.lower().endswith(".pdf"):
                continue

            rows.append([
                key,
                obj.get("Size", 0),
                obj.get("LastModified", "")
            ])
            total += 1

            if total % 1000 == 0:
                print(f"📦 Processed {total} files...")

    print(f"\n💾 Saving {total} rows to {OUTPUT_FILE} ...")

    # Save metadata
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["key", "size", "last_modified"])
        writer.writerows(rows)

    print("\n✅ DONE! Metadata extraction completed!")
    print(f"📊 Total PDF files found: {total}")
    print(f"📄 Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    fetch_metadata()
