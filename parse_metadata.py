import pandas as pd
import os
import glob
import zipfile

# -------------------------------------------------------------------
# CONFIG
# -------------------------------------------------------------------

METADATA_FOLDER = "metadata_downloads\pdfinfo-20230315.csv"
OUTPUT_FILE = "clean_metadata.csv"

# -------------------------------------------------------------------
# READ ANY CSV OR CSV.GZ
# -------------------------------------------------------------------

def load_file(path):
    print(f"📄 Loading: {path}")

    if path.endswith(".csv"):
        return pd.read_csv(path, low_memory=False)

    if path.endswith(".csv.gz"):
        return pd.read_csv(path, compression="gzip", low_memory=False)

    if path.endswith(".zip"):
        with zipfile.ZipFile(path, "r") as z:
            csv_files = [f for f in z.namelist() if f.endswith(".csv")]
            if len(csv_files) == 0:
                print("⚠️ No CSV inside ZIP:", path)
                return None

            print("📦 ZIP contains CSV:", csv_files[0])
            with z.open(csv_files[0]) as f:
                return pd.read_csv(f, low_memory=False)

    print("⚠️ Unsupported file type:", path)
    return None

# -------------------------------------------------------------------
# LOAD ALL METADATA SOURCES
# -------------------------------------------------------------------

def load_all_metadata():
    all_files = glob.glob(os.path.join(METADATA_FOLDER, "*"))

    if len(all_files) == 0:
        raise FileNotFoundError(f"No files found inside folder {METADATA_FOLDER}")

    dfs = []

    for f in all_files:
        df = load_file(f)
        if df is not None:
            dfs.append(df)

    if len(dfs) == 0:
        raise FileNotFoundError("No valid CSV datasets loaded.")

    merged = pd.concat(dfs, ignore_index=True)
    print(f"✅ Loaded total rows: {len(merged):,}")

    return merged

# -------------------------------------------------------------------
# CLEAN METADATA SAFELY (AUTOMATIC)
# -------------------------------------------------------------------

def clean_metadata(df):
    print("🧹 Cleaning metadata...")

    # Drop completely empty columns
    df = df.dropna(axis=1, how="all")

    # Ensure filename exists
    candidates = [c for c in df.columns if "file" in c.lower()]
    if len(candidates) > 0:
        filename_col = candidates[0]
        df = df.dropna(subset=[filename_col])
        df = df.drop_duplicates(subset=[filename_col])

    # Remove 0-size files
    for col in df.columns:
        if "size" in col.lower():
            df[col] = pd.to_numeric(df[col], errors="coerce")
            df = df[df[col] > 0]

    print(f"📦 Final clean rows: {len(df):,}")
    return df

# -------------------------------------------------------------------
# MAIN
# -------------------------------------------------------------------

def main():
    df = load_all_metadata()
    df_clean = clean_metadata(df)

    df_clean.to_csv(OUTPUT_FILE, index=False)
    print(f"✅ Saved clean metadata → {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
