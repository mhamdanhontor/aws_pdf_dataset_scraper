import os
import numpy as np
import pickle
import json
from tqdm import tqdm

# -------------------------------------
# CONFIG
# -------------------------------------
EMBED_DIR = "embeddings_chunks"                 # Where embedding chunks are located
MODEL_DIR = "cluster_output"     # Where Script 1 saved kmeans_model.pkl
OUTPUT_DIR = "cluster_assign_output"

TEST_MODE = False               # ⬅ Toggle: True = only process few chunks
TEST_CHUNKS = 4                  # ⬅ Only used when TEST_MODE=True

BATCH_SIZE = 4096                # Small batch for memory safety
# -------------------------------------

# Create output folder
os.makedirs(OUTPUT_DIR, exist_ok=True)

print("\n🟦 SCRIPT 2: Assigning clusters to embedding chunks")

# -------------------------------------
# FIND EMBEDDING CHUNKS
# -------------------------------------
all_files = [f for f in os.listdir(EMBED_DIR) if f.startswith("embeddings_chunk_") and f.endswith(".npy")]

def extract_num(fname):
    return int(fname.split("_")[-1].split(".")[0])

all_files = sorted(all_files, key=extract_num)

if TEST_MODE:
    chunk_files = all_files[:TEST_CHUNKS]
    print(f"🔧 TEST MODE ENABLED → using only first {TEST_CHUNKS} chunks\n")
else:
    chunk_files = all_files
    print(f"🚀 FULL MODE → assigning clusters to ALL {len(chunk_files)} chunks\n")

# -------------------------------------
# LOAD KMEANS MODEL
# -------------------------------------
model_path = os.path.join(MODEL_DIR, "kmeans_model.pkl")
if not os.path.exists(model_path):
    raise FileNotFoundError(f"❌ KMeans model not found at {model_path}. Run Script 1 first.")

print(f"📥 Loading KMeans model from: {model_path}")
with open(model_path, "rb") as f:
    kmeans = pickle.load(f)

# -------------------------------------
# MAIN LOOP — Assign clusters
# -------------------------------------
assign_stats = {}

for i, fname in enumerate(chunk_files, start=1):
    print(f"\n📦 Processing chunk {i}/{len(chunk_files)} → {fname}")

    path = os.path.join(EMBED_DIR, fname)

    try:
        arr = np.load(path, mmap_mode="r")
    except Exception as e:
        print(f"❌ ERROR loading {fname}: {e}")
        continue

    size = arr.shape[0]
    assign_stats[fname] = size

    out_array = np.zeros(size, dtype=np.int32)

    print(f"➡ Assigning clusters in batches of {BATCH_SIZE}...")

    for start in tqdm(range(0, size, BATCH_SIZE)):
        end = min(start + BATCH_SIZE, size)
        batch = arr[start:end]

        preds = kmeans.predict(batch)
        out_array[start:end] = preds

    # Save cluster assignment for this chunk
    out_name = fname.replace("embeddings", "cluster_assign")
    out_path = os.path.join(OUTPUT_DIR, out_name)

    np.save(out_path, out_array)
    print(f"💾 Saved: {out_path}")

# -------------------------------------
# SAVE STATS
# -------------------------------------
stats_path = os.path.join(OUTPUT_DIR, "assign_stats.json")
with open(stats_path, "w") as f:
    json.dump(assign_stats, f, indent=4)

print("\n🎉 DONE — Script 2 completed!")
print(f"All outputs saved in: {OUTPUT_DIR}\n")
