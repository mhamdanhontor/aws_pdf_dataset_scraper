# config.py

# Input metadata file
METADATA_FILE = "metadata.csv"

# Where to save numpy arrays
EMBEDDINGS_FILE = "embeddings.npy"
CLUSTER_LABELS_FILE = "cluster_labels.npy"
SELECTED_INDICES_FILE = "selected_indices.npy"

# Sampling settings
N_CLUSTERS = 300
FINAL_SAMPLE_SIZE = 10000
MIN_SAMPLES_PER_CLUSTER = 5

# Which embedding model to use
EMBED_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# Column in metadata.csv containing the document text (if exists)
TEXT_COLUMN = "text"          # change if your metadata has different field
ID_COLUMN = "id"              # PDF or doc_id
