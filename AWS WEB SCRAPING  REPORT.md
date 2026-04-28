# Aws pdf data scrapping

🔧 Goal of the Work



The goal was to fetch metadata from the S3 dataset located at:



The metadata was supposed to include:



file key (path)



file size



last modified date



Error 1 — Script Required Command Line Arguments

Error 2 — “Wrote 0 rows to metadata.csv”



Even with the correct bucket and prefix, the output was:

Done. Wrote 0 rows to metadata.csv



Possible reasons:



The prefix may require a trailing slash difference



S3 key path might differ from what appears in the browser



The dataset may be nested under another folder



The dataset may require a deeper prefix like:

---------------------------------------------------------------------------------------------
After some research i got the correct end-points .They are availble in s3_objects.txt and cs 

Then I downloaded the metadata and and parsed it .

After parsing I generated embeddings of using llm , which took 9.5 hours ,also got error when first time embedded were formed but while
collecting them and making a embeddings file , got an error that my memory is less .

So then again I tried to make embeddings in chunks and saving them into chunks .

Then wrote some tests to verify embeddings . Got these results
----------------Results------------------
1 — verify_embeddings.py
What it does

This script checks:
✔ each embedding chunk file exists
✔ embedding shape
✔ ID shape
✔ whether NaN values exist
✔ if IDs match the number of embeddings

Your Output Explained
✔ Looks good
✔ Chunk OK


This means:

The embeddings have correct shapes

IDs match

No corrupted or missing values

Data is consistent

Everything is fine.
This script passed.

✅ 2 — check_embedding_quality.py
What this script checks

For each chunk:

✔ 1. Variance

Variance around 0.0026 is exactly normal for MiniLM embeddings.

If variance was 0, all embeddings would be identical (broken).

Your values look perfect.

✔ 2. Random cosine similarity

Checks similarity between two random embeddings.

Your output:
Random similarity: 0.03 → GOOD
Random similarity: 0.12 → GOOD
Random similarity: 0.44 → borderline high but still OK


If similarity > 0.8 → bad
If similarity < 0.6 → normal

Chunk 2 has 0.44, which is high-ish but acceptable.
It happens when some documents have very similar metadata.

Result:

Your embeddings look normal and healthy.
----------------------------Now working with Aqeel on document -------------------------------------------------





------------------------------FULL PROJECT PRESENTAION TILL 12-2-2025-------------------------
->Project goal 

You want a representative 10,000-document subsample from a very large corpus (you actually have ~8.3M documents / 83 embedding chunks) so you can tune RAG hyperparameters without finetuning on the full corpus.

->Key requirements I followed:

semantic, stratified sampling (clustering → proportional sampling → diversity)

memory-safe streaming operations (you have 7–8GB RAM)

test toggles for each script to run on 3–4 chunks first

2) What I have done (high level)

We built a modular pipeline (Option A) and executed it step-by-step:

Parsed & cleaned metadata

Created final_clean_metadata.csv from the original pdfinfo-20230315.csv.

Ensured columns used later (e.g., url_id, file_name, pages, creator, producer, created, modified, page_size, optimized).

Generated lightweight metadata embeddings in safe chunks

Original script attempted to create one huge .npy — hit memory error (11.8 GiB request).

Fixed by chunking: produced embeddings_chunks/embeddings_chunk_000000.npy … embeddings_chunk_000082.npy (each chunk ~100k rows).

Normalized embeddings when saving (or normalized at clustering time).

Verified embeddings (small verification tools)

Scripts to test chunk shape, NaNs, variance, random cosine similarity — results were healthy.

Clustering (Script 1) — 4_cluster_embeddings.py

Used MiniBatchKMeans.partial_fit (k=300, batch_size=4096), streaming chunk files to learn centroids.

Test mode default processed first 4 chunks successfully.

Saved outputs to cluster_output/:

kmeans_centers.npy

kmeans_model.pkl

cluster_stats.json

->Fixes: numeric sorting of chunk filenames; saved outputs inside cluster_output/.

Assign clusters (Script 2) — 5_assign_clusters.py

Loaded kmeans_model.pkl and predicted cluster IDs for each item in each chunk (memory-safe).

Saved per-chunk assignment arrays in cluster_assign_output/cluster_assign_chunk_XXXXXX.npy.

Stratified sampling (Script 3) — two versions:

Initial version had a bug: sampled per-cluster per chunk, causing massively over-collected samples (~826k).
→ Root cause: sampling quota applied in each chunk rather than across cluster globally.

->Fixed version uses reservoir sampling per cluster:

Phase 1: count cluster sizes across all chunks

Phase 2: compute quota per cluster (proportional, min 5)

Phase 3: single streamed pass to build per-cluster reservoirs (size ≈ quota per cluster)

Phase 4: collect reservoirs → trim/adjust to exactly 10k

Saved output to sample_output_fixed/:

sampled_global_indices.npy (final ~10000 indices)

sampled_per_cluster.json

sampling_stats.json

3) Files / scripts I now have (names & purpose)

(what to run & where)

parse_single_file.py (or 2_parse_single_file_get_final_cleaned_csv.py)
→ chunked CSV cleaning → produces final_clean_metadata.csv

3_generate_lightweight_embeddings_fixed.py
→ produce chunked embeddings in embeddings_chunks/ (e.g., embeddings_chunk_000000.npy)

verify_embeddings.py / check_embedding_quality.py / mini_similarity_search.py
→ small QA tools to inspect embeddings and run quick searches (operate on a few chunks only by default)

4_cluster_embeddings.py
→ learn cluster centroids, outputs in cluster_output/ (test mode default)

5_assign_clusters.py
→ predict cluster IDs per-chunk → cluster_assign_output/cluster_assign_chunk_XXXXXX.npy (test mode toggle)

6_stratified_sampling_fixed.py
→ reservoir-based stratified sampler → sample_output_fixed/ containing final sample indices and stats

4) Errors I faced & how I fixed them (concise)

File path / folder vs file confusion

Some CSVs were inside folders named .csv. Fixed by pointing script to actual file path; added check and printed columns.

Wrong column names / KeyErrors

Scripts assumed filename/url but real CSV had file_name and url_id. Fixed detection and used file_name.

Memory error when creating single giant embeddings array

Attempted to allocate ~11.8 GB for 8.26M × 384 float32.

Fix: write embeddings chunk-by-chunk (batch encode + save embeddings_chunk_*.npy).

Using TextFileReader incorrectly (df_iter.iterrows())

Fixed to iterate: for chunk in df_iter: for row in chunk.iterrows():

Path/glob mismatches on Windows

Fixed by using os.path.join() and numeric sorting of filenames; added verify script to print what glob finds.

Clustering skipping chunk / sort issue

Sorting as strings sometimes misorders; fixed with numeric sort: extract numeric suffix and sort by int value.

Sampling bug → exploded sample count

Original sampling applied per-cluster quota inside every chunk → multiplied results.

Fixed with reservoir sampling per cluster (global quota), two-pass approach (count then sample).

JSON dump TypeError

JSON keys were np.int32 → converted cluster keys to Python int before saving.

All fixes include test toggles so you can check with 3–4 chunks before running full 83-chunk jobs.

5) Current status 

Clustering completed (test and full mode supported) and model saved.

Cluster assignments generated for all 83 chunks.

Stratified sampling final run (full) previously produced excessive items; after switching to the fixed reservoir script, you now should obtain a final sampled_global_indices.npy of ~10,000 indices in sample_output_fixed/. (If you already ran the fixed script in full mode, check sampling_stats.json for final count.)

6) Exact next steps to finish the requirement 

I’ll list them in order with the concrete script that implements each step.

(If not done) Run the fixed stratified sampler in full mode

TEST_MODE = False in 6_stratified_sampling_fixed.py

Command: python 6_stratified_sampling_fixed.py

Output: sample_output_fixed/sampled_global_indices.npy (≈10k)

Map global indices → metadata rows → create sampled metadata CSV

I will give you 7_extract_sample_metadata.py next (streams final_clean_metadata.csv, extracts rows at indices, saves sample_10k_metadata.csv).

This file is necessary to know filenames / URLs to download.

(Optional) Download PDFs for these 10k

Script: 8_download_sample_pdfs.py — parallel downloader with resume, error handling and a small worker pool.

Use only for 10k (safe).

Extract full text (OCR / text extraction) for the 10k

Script: 9_extract_text_from_pdfs.py — uses Tika / pdftotext or OCR fallback. This step is expensive but now limited to 10k docs.

(Optional) Create final RAG embeddings for the 10k (content-based)

If you want high-quality RAG, run a stronger embedding model on full document text and chunk content (not metadata). Output stored as 10k_embeddings.npy.

Build vector DB & run tuning experiments

Script: 10_build_vectorstore.py (FAISS/Chroma/LanceDB) — to test retrieval hyperparameters (k, similarity metric, reranking).

Run hyperparameter experiments

Use the 10k dataset to tune chunk size/overlap, retriever k, embedding model, reranker weight, prompt templates.