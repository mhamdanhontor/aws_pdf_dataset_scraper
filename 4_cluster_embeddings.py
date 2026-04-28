"""import os
import json
import numpy as np
from sklearn.cluster import MiniBatchKMeans
from sklearn.preprocessing import normalize
import joblib

# -------------------------------
# CONFIGURATION
# -------------------------------
EMBED_DIR = "embeddings_chunks"
TEST_MODE = True          # Set to False when running full clustering
TEST_CHUNKS = 4           # Use first 3–4 chunks for testing
N_CLUSTERS = 300
BATCH_SIZE = 4096
RANDOM_STATE = 42

# -------------------------------
# Utility
# -------------------------------
def get_chunk_files():
    files = sorted([f for f in os.listdir(EMBED_DIR) if f.endswith(".npy")])
    if TEST_MODE:
        return files[:TEST_CHUNKS]
    return files

# -------------------------------
# MAIN CLUSTERING LOGIC
# -------------------------------
def main():
    chunk_files = get_chunk_files()

    print(f"\n🟦 Starting KMeans partial_fit...")
    print(f"Using {len(chunk_files)} chunk(s) {'(TEST MODE)' if TEST_MODE else '(FULL MODE)'}")
    print(f"Clusters: {N_CLUSTERS}, Batch size: {BATCH_SIZE}\n")

    # Initialize MiniBatchKMeans
    kmeans = MiniBatchKMeans(
        n_clusters=N_CLUSTERS,
        batch_size=BATCH_SIZE,
        random_state=RANDOM_STATE,
        init="k-means++",
        n_init="auto"
    )

    # First pass: partial_fit to learn centroids
    for idx, fname in enumerate(chunk_files):
        path = os.path.join(EMBED_DIR, fname)
        print(f"📥 Loading chunk {idx+1}/{len(chunk_files)} → {fname}")

        emb = np.load(path)

        # Normalize embeddings (L2)
        emb = normalize(emb, axis=1)

        # Fit incremental batches
        kmeans.partial_fit(emb)

        print(f"✅ partial_fit done for: {fname}")

    # Save centroids & model
    print("\n💾 Saving model...")
    np.save("kmeans_centers.npy", kmeans.cluster_centers_)
    joblib.dump(kmeans, "kmeans_model.pkl")

    # Simple stats
    stats = {
        "total_chunks_processed": len(chunk_files),
        "test_mode": TEST_MODE,
        "n_clusters": N_CLUSTERS,
        "batch_size": BATCH_SIZE
    }
    json.dump(stats, open("cluster_stats.json", "w"), indent=4)

    print("\n🎉 DONE!")
    print("Saved:")
    print(" - kmeans_centers.npy")
    print(" - kmeans_model.pkl")
    print(" - cluster_stats.json\n")

if __name__ == "__main__":
    main()
"""
import os
import numpy as np
import json
import pickle
from sklearn.cluster import MiniBatchKMeans
from tqdm import tqdm

# -------------------------------
# CONFIG
# -------------------------------
EMBED_DIR = "embeddings_chunks"              # folder containing embeddings
TEST_CHUNKS = 83              # test mode: use only first 4 chunks
N_CLUSTERS = 300
BATCH_SIZE = 4096
OUTPUT_DIR = "cluster_output"  # <-- all outputs here
# -------------------------------

# Create output folder if not exists
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Find all chunks
all_files = [f for f in os.listdir(EMBED_DIR) if f.startswith("embeddings_chunk_") and f.endswith(".npy")]

# Numeric sort (fixes missing 001 issue)
def extract_number(fname):
    return int(fname.split("_")[-1].split(".")[0])

all_files = sorted(all_files, key=extract_number)

# Use only first TEST_CHUNKS files
chunk_files = all_files[:TEST_CHUNKS]

print("\n🟦 Starting KMeans partial_fit (TEST MODE)...")
print(f"Using {len(chunk_files)} chunk(s)")
print(f"Clusters: {N_CLUSTERS}, Batch size: {BATCH_SIZE}\n")

# Initialize KMeans
kmeans = MiniBatchKMeans(
    n_clusters=N_CLUSTERS,
    batch_size=BATCH_SIZE,
    random_state=42
)

cluster_stats = {}

# -----------------------------------------
# MAIN LOOP
# -----------------------------------------
for i, fname in enumerate(chunk_files, start=1):
    path = os.path.join(EMBED_DIR, fname)
    print(f"📥 Loading chunk {i}/{len(chunk_files)} → {fname}")

    try:
        arr = np.load(path, mmap_mode="r")  # memory-safe
    except Exception as e:
        print(f"❌ ERROR loading {fname}: {e}")
        continue

    size = arr.shape[0]
    cluster_stats[fname] = size

    # partial_fit in mini-batches
    for start in tqdm(range(0, size, BATCH_SIZE)):
        end = min(start + BATCH_SIZE, size)
        batch = arr[start:end]
        kmeans.partial_fit(batch)

    print(f"✅ partial_fit done for: {fname}\n")

# -----------------------------------------
# SAVE RESULTS IN OUTPUT FOLDER
# -----------------------------------------

print("💾 Saving model...")

# Save cluster centers
np.save(os.path.join(OUTPUT_DIR, "kmeans_centers.npy"), kmeans.cluster_centers_)

# Save model
with open(os.path.join(OUTPUT_DIR, "kmeans_model.pkl"), "wb") as f:
    pickle.dump(kmeans, f)

# Save stats
with open(os.path.join(OUTPUT_DIR, "cluster_stats.json"), "w") as f:
    json.dump(cluster_stats, f, indent=4)

print("\n🎉 DONE!")
print("Saved in folder:", OUTPUT_DIR)
print(" - kmeans_centers.npy")
print(" - kmeans_model.pkl")
print(" - cluster_stats.json\n")
