#!/usr/bin/env python3
import os
import numpy as np
import json
import random
from tqdm import tqdm

# -----------------------------
# CONFIG
# -----------------------------
ASSIGN_DIR = "cluster_assign_output"   # directory with cluster_assign_chunk_*.npy
OUTPUT_DIR = "sample_output_fixed"
TARGET_SAMPLE = 10000
MIN_PER_CLUSTER = 5

TEST_MODE = False        # <- toggle: True for quick test (uses TEST_CHUNKS)
TEST_CHUNKS = 4
# -----------------------------

os.makedirs(OUTPUT_DIR, exist_ok=True)

# -----------------------------
# Helpers
# -----------------------------
def list_assign_files():
    files = [f for f in os.listdir(ASSIGN_DIR) if f.startswith("cluster_assign_chunk_") and f.endswith(".npy")]
    def idx_from_name(n):
        # e.g. cluster_assign_chunk_000000.npy
        return int(os.path.splitext(n)[0].split("_")[-1])
    files = sorted(files, key=idx_from_name)
    return files

def reservoir_add(reservoir, seen_count, item, k):
    """
    Per-cluster reservoir sampling update.
    reservoir: list currently stored
    seen_count: number of items seen so far for that cluster (before this item)
    item: new candidate (global_index)
    k: reservoir capacity (quota)
    Returns updated (reservoir, seen_count+1)
    """
    seen_count += 1
    if len(reservoir) < k:
        reservoir.append(item)
    else:
        # replace with probability k/seen_count
        r = random.randrange(seen_count)
        if r < k:
            reservoir[r] = item
    return reservoir, seen_count

# -----------------------------
# Phase 1: read cluster counts and total docs
# -----------------------------
assign_files = list_assign_files()
if TEST_MODE:
    assign_files = assign_files[:TEST_CHUNKS]
print("Using assign files:", len(assign_files))

cluster_counts = {}
chunk_sizes = []
total_docs = 0

print("Counting cluster frequencies (phase 1)...")
for fname in tqdm(assign_files):
    arr = np.load(os.path.join(ASSIGN_DIR, fname), mmap_mode="r")
    for c in arr:
        cluster_counts[int(c)] = cluster_counts.get(int(c), 0) + 1
    chunk_sizes.append(arr.shape[0])
    total_docs += arr.shape[0]

print(f"Total documents seen: {total_docs:,}")
print(f"Unique clusters found: {len(cluster_counts)}")

# -----------------------------
# Phase 2: compute quotas per cluster
# -----------------------------
cluster_quota = {}
sum_quota = 0
for c, cnt in cluster_counts.items():
    q = max(MIN_PER_CLUSTER, int(round(cnt / total_docs * TARGET_SAMPLE)))
    cluster_quota[c] = q
    sum_quota += q

# Adjust if sum_quota != TARGET_SAMPLE
if sum_quota != TARGET_SAMPLE:
    # If sum_quota > TARGET, reduce from largest clusters; if <, add to largest clusters by remainder
    diff = TARGET_SAMPLE - sum_quota
    # build list of clusters sorted by size desc
    sorted_clusters = sorted(cluster_counts.items(), key=lambda x: -x[1])
    idx = 0
    # distribute difference (+/-) one by one
    while diff != 0:
        c = sorted_clusters[idx % len(sorted_clusters)][0]
        if diff > 0:
            cluster_quota[c] += 1
            diff -= 1
        else:
            # reduce but not below MIN_PER_CLUSTER
            if cluster_quota[c] > MIN_PER_CLUSTER:
                cluster_quota[c] -= 1
                diff += 1
        idx += 1

# final check
final_total = sum(cluster_quota.values())
print(f"Final total quota sum: {final_total}")

# -----------------------------
# Phase 3: reservoir sampling by streaming assignments
# -----------------------------
print("Streaming again and performing per-cluster reservoir sampling (phase 3)...")

# initialize reservoirs and seen counts
reservoirs = {}      # cluster_id -> list of global indices
seen_counts = {}     # cluster_id -> number seen so far

global_offset = 0
for fname in tqdm(assign_files):
    arr = np.load(os.path.join(ASSIGN_DIR, fname), mmap_mode="r")
    size = arr.shape[0]

    for local_idx, c_np in enumerate(arr):
        c = int(c_np)
        quota = cluster_quota.get(c, MIN_PER_CLUSTER)
        if quota <= 0:
            continue

        # initialize structures if needed
        if c not in reservoirs:
            reservoirs[c] = []
            seen_counts[c] = 0

        global_idx = global_offset + local_idx

        # update reservoir for this cluster
        reservoirs[c], seen_counts[c] = reservoir_add(reservoirs[c], seen_counts[c], global_idx, quota)

    global_offset += size

# -----------------------------
# Phase 4: collect results and minor trimming
# -----------------------------
all_selected = []
selected_per_cluster = {}

for c, items in reservoirs.items():
    selected_per_cluster[int(c)] = items
    all_selected.extend(items)

print(f"Collected total selected items (pre-trim): {len(all_selected)}")

# It can differ slightly from TARGET_SAMPLE due to rounding; fix if necessary
if len(all_selected) > TARGET_SAMPLE:
    # trim randomly down to target
    random.shuffle(all_selected)
    all_selected = all_selected[:TARGET_SAMPLE]
elif len(all_selected) < TARGET_SAMPLE:
    # if fewer, sample additional documents randomly across clusters with capacity (fallback)
    needed = TARGET_SAMPLE - len(all_selected)
    print(f"Need {needed} more samples — filling by random draws across clusters.")
    # gather all possible docs (careful: this could be large). We'll instead add from reservoirs of largest clusters
    cluster_order = sorted(cluster_quota.items(), key=lambda x: -x[1])
    idx = 0
    while needed > 0:
        c = cluster_order[idx % len(cluster_order)][0]
        # If cluster has > quota examples available in reservoirs (unlikely), add; else skip
        pool = reservoirs.get(c, [])
        for x in pool:
            if x not in all_selected:
                all_selected.append(x)
                needed -= 1
                if needed == 0:
                    break
        idx += 1
        if idx > len(cluster_order)*10:
            break

print(f"Final sample size: {len(all_selected)}")

# Save results
np.save(os.path.join(OUTPUT_DIR, "sampled_global_indices.npy"), np.array(all_selected))
with open(os.path.join(OUTPUT_DIR, "sampled_per_cluster.json"), "w") as f:
    json.dump({int(k): v for k, v in selected_per_cluster.items()}, f, indent=2)

with open(os.path.join(OUTPUT_DIR, "sampling_stats.json"), "w") as f:
    json.dump({
        "target": TARGET_SAMPLE,
        "final_count": len(all_selected),
        "num_clusters": len(cluster_counts),
        "test_mode": TEST_MODE,
        "chunks_used": len(assign_files)
    }, f, indent=2)

print("Done. Outputs saved at:", OUTPUT_DIR)
