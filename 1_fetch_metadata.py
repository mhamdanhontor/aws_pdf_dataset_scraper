# 1_fetch_metadata.py
"""
Fetch object metadata from a public S3 bucket prefix and write to CSV.

By default this targets the DigitalCorpora public bucket path for the
CC-MAIN-2021-31-PDF-UNTRUNCATED corpus, but you can pass --bucket and --prefix.

Example:
    python 1_fetch_metadata.py \
        --bucket digitalcorpora \
        --prefix corpora/files/CC-MAIN-2021-31-PDF-UNTRUNCATED/ \
        --out metadata.csv \
        --filter_ext .pdf \
        --limit 2000000

Notes:
- Uses anonymous S3 access (no AWS credentials needed) via botocore.UNSIGNED.
- Streams results to CSV to avoid holding all keys in memory.
"""

import argparse
import csv
from urllib.parse import quote_plus
from datetime import timezone

from utils.s3_utils import get_anonymous_s3_client

def s3_key_to_https_url(bucket, key):
    # safe for keys with special chars
    return f"https://{bucket}.s3.amazonaws.com/{quote_plus(key)}"

def fetch_metadata_to_csv(bucket, prefix, out_csv_path, filter_ext=None, limit=None, region=None):
    s3 = get_anonymous_s3_client(region_name=region)
    paginator = s3.get_paginator("list_objects_v2")

    fieldnames = ["Key", "Size", "LastModified", "ETag", "StorageClass", "URL"]
    written = 0

    with open(out_csv_path, "w", newline="", encoding="utf-8") as fout:
        writer = csv.DictWriter(fout, fieldnames=fieldnames)
        writer.writeheader()

        pagination_args = {"Bucket": bucket, "Prefix": prefix}
        page_iterator = paginator.paginate(**pagination_args)

        for page in page_iterator:
            contents = page.get("Contents", [])
            if not contents:
                continue

            for obj in contents:
                key = obj.get("Key")
                # Optionally filter by extension
                if filter_ext and not key.lower().endswith(filter_ext.lower()):
                    continue

                size = obj.get("Size", 0)
                lastmod = obj.get("LastModified")
                # convert to ISO string if datetime-like
                if hasattr(lastmod, "astimezone"):
                    # normalize to UTC ISO
                    lastmod = lastmod.astimezone(timezone.utc).isoformat()
                etag = obj.get("ETag", "")
                storage = obj.get("StorageClass", "")

                url = s3_key_to_https_url(bucket, key)

                writer.writerow({
                    "Key": key,
                    "Size": size,
                    "LastModified": lastmod,
                    "ETag": etag,
                    "StorageClass": storage,
                    "URL": url
                })

                written += 1
                if limit and written >= limit:
                    print(f"Reached limit: {limit}. Stopping.")
                    return written

            # page loop continues automatically

    return written

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch public S3 prefix metadata and save to CSV.")
    parser.add_argument("--bucket", required=True, help="S3 bucket name (public).")
    parser.add_argument("--prefix", required=True, help="Prefix (folder) within the bucket.")
    parser.add_argument("--out", default="metadata.csv", help="Output CSV path.")
    parser.add_argument("--filter_ext", default=".pdf", help="Optional: filter objects by extension (e.g. .pdf).")
    parser.add_argument("--limit", type=int, default=None, help="Optional: stop after N objects (useful for testing).")
    parser.add_argument("--region", default=None, help="Optional: S3 region name.")
    args = parser.parse_args()

    print("Starting metadata fetch with parameters:")
    print(f"  bucket: {args.bucket}")
    print(f"  prefix: {args.prefix}")
    print(f"  out: {args.out}")
    print(f"  filter_ext: {args.filter_ext}")
    print(f"  limit: {args.limit}")

    total = fetch_metadata_to_csv(
        bucket=args.bucket,
        prefix=args.prefix,
        out_csv_path=args.out,
        filter_ext=args.filter_ext,
        limit=args.limit,
        region=args.region
    )

    print(f"Done. Wrote {total} rows to {args.out}")
