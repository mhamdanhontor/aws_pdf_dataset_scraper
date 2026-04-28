import pandas as pd
import numpy as np
from tqdm import tqdm
from sentence_transformers import SentenceTransformer

INPUT_CSV = "final_clean_metadata_from_clean_metadata.csv"
OUTPUT_EMB = "embeddings.npy"
OUTPUT_IDS = "embeddings_ids.npy"

# ---- MODEL (lightweight & cheap) ----
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

def create_text_representation(row):
    """Combine useful metadata into a single text string."""
    parts = []

    if "title" in row and pd.notna(row["title"]):
        parts.append(str(row["title"]))

    if "description" in row and pd.notna(row["description"]):
        parts.append(str(row["description"]))

    if "keywords" in row and pd.notna(row["keywords"]):
        parts.append(str(row["keywords"]))

    if "creator" in row and pd.notna(row["creator"]):
        parts.append(str(row["creator"]))

    if len(parts) == 0:
        return "unknown document"

    return " | ".join(parts)


def main():
    print("📄 Loading cleaned metadata...")

    # Load CSV in streaming mode
    df_iter = pd.read_csv(INPUT_CSV, chunksize=100000, low_memory=False)

    print("🔧 Loading embedding model:", MODEL_NAME)
    model = SentenceTransformer(MODEL_NAME)

    chunk_id = 0

    print("⚡ Starting chunked embedding generation...")

    for chunk in df_iter:
        print(f"\n🔹 Processing CSV chunk {chunk_id}")

        texts = []
        ids = []

        # Create text representations for ONE chunk
        for idx, row in chunk.iterrows():
            texts.append(create_text_representation(row))
            ids.append(idx)

        # Encode chunk in minibatches
        batch_embeddings = []
        for i in tqdm(range(0, len(texts), 512)):
            batch = texts[i:i+512]
            emb = model.encode(batch, convert_to_numpy=True)
            batch_embeddings.append(emb)

        # Combine embeddings for this chunk
        chunk_emb = np.vstack(batch_embeddings)

        # Save chunk embeddings
        np.save(f"embeddings_chunk_{chunk_id:06d}.npy", chunk_emb)
        np.save(f"embeddings_ids_{chunk_id:06d}.npy", np.array(ids))

        print(f"   ✔ Saved: embeddings_chunk_{chunk_id:06d}.npy  shape={chunk_emb.shape}")

        chunk_id += 1

    print("\n✅ DONE — All embeddings saved in many small .npy chunk files!")


if __name__ == "__main__":
    main()
