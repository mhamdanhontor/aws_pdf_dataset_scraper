import pandas as pd
import os
from tqdm import tqdm

# ========== CONFIGURATION ==========
USEFUL_COLUMNS = [
    "url_id",
    "file_name",
    "pdf_version",
    "creator",
    "producer",
    "created",
    "modified",
    "pages",
    "page_size",
    "tagged",
    "custom_metadata",
    "user_properties",
    "optimized"
]


MIN_SIZE = 2048                # > 2KB
MAX_SIZE = 50_000_000          # < 50MB
MIN_PAGE_COUNT = 1
LANG_FILTER = "en"
CHUNKSIZE = 200_000            # Increase if you have 32GB RAM
# ====================================


def clean_chunk(df):
    """Apply filters and keep only useful columns."""

    # Keep only columns that actually exist
    available = [col for col in USEFUL_COLUMNS if col in df.columns]
    df = df[available]

    # Safety check
    if "file_name" not in df.columns:
        print("⚠️ file_name missing in chunk. Available columns:", df.columns.tolist())
        return df.iloc[0:0]  # return empty chunk to avoid crash

    # Drop rows missing filename
    df = df.dropna(subset=["file_name"])

    # Clean file name field
    df["file_name"] = df["file_name"].astype(str).str.strip()

    return df



def parse_large_file(input_file, output_file):
    if not os.path.exists(input_file):
        raise FileNotFoundError(f"Input file not found: {input_file}")

    print(f"📄 Reading: {input_file}")

    # Create output file with header only once
    with open(output_file, "w", encoding="utf-8") as f:
        pass

    total_rows = 0

    # Process in chunks
    for chunk in tqdm(pd.read_csv(input_file, chunksize=CHUNKSIZE, low_memory=False), desc="Processing chunks"):
        cleaned = clean_chunk(chunk)
        total_rows += len(cleaned)

        # Append to output CSV
        cleaned.to_csv(output_file, mode="a", header=not os.path.getsize(output_file), index=False)

    print(f"\n✅ Completed!")
    print(f"📦 Total cleaned rows saved: {total_rows}")
    print(f"📁 Output file: {output_file}")


def main():
    import argparse
    parser = argparse.ArgumentParser()

    parser.add_argument("--file", required=True, help="Path to input big CSV")
    parser.add_argument("--out", default="clean_metadata.csv", help="Where to save cleaned file")

    args = parser.parse_args()

    parse_large_file(args.file, args.out)


if __name__ == "__main__":
    main()
