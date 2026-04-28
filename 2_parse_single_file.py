"""
parse_single_metadata.py

Usage:
    python parse_single_metadata.py
    python parse_single_metadata.py --file metadata_downloads/pdfinfo-20230315.csv --out clean_metadata.csv --chunksize 200000

What it does:
- Reads a single (possibly very large) metadata CSV in chunks
- Auto-detects filename, url, filesize and pages columns (common names)
- Applies safe cleaning:
    - drop rows missing the filename/url (if found)
    - if filesize column exists: keep only filesize > 0
    - if pages column exists: keep only pages > 0
- Writes cleaned rows incrementally to an output CSV
- Saves a sample head for inspection
- Prints a final summary with counts
"""
import argparse
import pandas as pd
import os
from typing import Optional, Tuple

COMMON_FILENAME_KEYS = [
    "filename", "file", "name", "warc_filename", "resource", "url", "path"
]
COMMON_SIZE_KEYS = [
    "filesize", "size", "content_length", "contentlength"
]
COMMON_PAGES_KEYS = [
    "pdfinfo_pages", "pages", "page_count", "pagecount"
]


def detect_column(cols, candidates):
    """Return first column from candidates that exists in cols (case-insensitive)."""
    lower_map = {c.lower(): c for c in cols}
    for cand in candidates:
        if cand.lower() in lower_map:
            return lower_map[cand.lower()]
    return None


def open_csv_detect_sep(path: str):
    """
    pandas can usually handle separators. We'll rely on pandas.read_csv - no special logic here.
    """
    return path


def process_chunk(chunk: pd.DataFrame,
                  filename_col: Optional[str],
                  size_col: Optional[str],
                  pages_col: Optional[str]) -> pd.DataFrame:
    """Apply safe cleaning to a dataframe chunk and return cleaned chunk."""
    df = chunk

    # Drop completely-empty columns (helps when CSV has many NA columns)
    df = df.dropna(axis=1, how="all")

    # If we found a filename-like column, drop rows where it's missing/empty
    if filename_col is not None and filename_col in df.columns:
        df = df[df[filename_col].notna()]
        # also remove empty strings if any
        df = df[df[filename_col].astype(str).str.strip() != ""]

    # If filesize present, coerce to numeric and keep > 0
    if size_col is not None and size_col in df.columns:
        df[size_col] = pd.to_numeric(df[size_col], errors="coerce")
        df = df[df[size_col] > 0]

    # If pages present, coerce to numeric and keep > 0
    if pages_col is not None and pages_col in df.columns:
        df[pages_col] = pd.to_numeric(df[pages_col], errors="coerce")
        df = df[df[pages_col] > 0]

    return df


def parse_large_file(path: str, out_path: str, chunksize: int = 200_000, sample_rows: int = 10):
    """
    Read a single CSV in chunks, detect key columns, clean safely, and write to out_path incrementally.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"Input file not found: {path}")

    # Prepare output
    if os.path.exists(out_path):
        print(f"⚠️ Output file {out_path} already exists and will be overwritten.")
        os.remove(out_path)

    # We'll first read one small piece to detect columns reliably.
    print("📥 Inspecting first chunk to detect columns and get a preview...")
    first_chunk = pd.read_csv(path, nrows=1000, low_memory=False)
    cols = list(first_chunk.columns)
    print("Columns detected (first 50):", cols[:50])

    filename_col = detect_column(cols, COMMON_FILENAME_KEYS)
    size_col = detect_column(cols, COMMON_SIZE_KEYS)
    pages_col = detect_column(cols, COMMON_PAGES_KEYS)

    print("Detected columns mapping:")
    print("  filename-like column:", filename_col)
    print("  filesize-like column:", size_col)
    print("  pages-like column:", pages_col)

    # Save a small header sample so user can inspect actual values/format
    sample_head = first_chunk.head(sample_rows)
    sample_head.to_csv("sample_head.csv", index=False)
    print("Saved sample_head.csv (first 10 rows) for inspection.")

    # Now stream through full file in chunks; we reuse pandas chunk reader to avoid re-reading header logic
    total_in = 0
    total_out = 0
    wrote_header = False

    reader = pd.read_csv(path, chunksize=chunksize, low_memory=False)
    chunk_idx = 0
    for chunk in reader:
        chunk_idx += 1
        n_in = len(chunk)
        total_in += n_in
        cleaned = process_chunk(chunk, filename_col, size_col, pages_col)
        n_out = len(cleaned)
        total_out += n_out

        print(f"Chunk {chunk_idx}: in={n_in:,}  kept={n_out:,}")

        # Write chunk to CSV (append)
        if n_out > 0:
            cleaned.to_csv(out_path, mode="a", header=not wrote_header, index=False)
            wrote_header = True

    print("✅ Done processing.")
    print(f"Total rows read: {total_in:,}")
    print(f"Total rows written (clean): {total_out:,}")
    print(f"Clean metadata written to: {out_path}")
    print("If you want deduplication across filenames, run the optional dedupe step (instructions below).")


def main():
    p = argparse.ArgumentParser(description="Parse one large metadata CSV into a cleaned CSV (chunked).")
    p.add_argument("--file", "-f", default="metadata_downloads\pdfinfo-20230315.csv\pdfinfo-20230315.csv",
                   help="Path to the single large CSV to parse (default: metadata_downloads\pdfinfo-20230315.csv\pdfinfo-20230315.csv)")
    p.add_argument("--out", "-o", default="clean_metadata.csv",
                   help="Output CSV path (default: clean_metadata.csv)")
    p.add_argument("--chunksize", "-c", default=200000, type=int,
                   help="Rows per chunk when streaming (default: 200000)")
    p.add_argument("--sample", default=10, type=int,
                   help="Rows to save into sample_head.csv for inspection (default: 10)")
    args = p.parse_args()

    parse_large_file(args.file, args.out, chunksize=args.chunksize, sample_rows=args.sample)


if __name__ == "__main__":
    main()
