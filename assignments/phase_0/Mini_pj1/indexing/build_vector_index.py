"""
build_vector_index.py
---------------------
Build FAISS vector index từ corpus.json dùng sentence-transformers.

Thư viện cần:
  pip install faiss-cpu sentence-transformers

Model gợi ý (theo chất lượng giảm dần):
  1. bkai-foundation-models/vietnamese-bi-encoder   ← tốt nhất cho tiếng Việt, ~270MB
  2. paraphrase-multilingual-MiniLM-L12-v2          ← nhẹ, đa ngôn ngữ, ~120MB
  3. paraphrase-multilingual-mpnet-base-v2          ← tốt hơn MiniLM, ~280MB

Chạy:
  python indexing/build_vector_index.py
  python indexing/build_vector_index.py --model bkai-foundation-models/vietnamese-bi-encoder

Output:
  data/vector_index.faiss   — FAISS index
  data/vector_meta.json     — doc order + summaries
"""

import json
import argparse
import time
import numpy as np
from pathlib import Path

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
BASE_DIR    = Path(__file__).resolve().parent.parent
CORPUS_PATH = BASE_DIR / "data" / "corpus.json"
FAISS_PATH  = BASE_DIR / "data" / "vector_index.faiss"
META_PATH   = BASE_DIR / "data" / "vector_meta.json"

DEFAULT_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"
BATCH_SIZE    = 32   # tăng nếu có GPU, giảm nếu RAM ít


# ---------------------------------------------------------------------------
# Chuẩn bị text để encode
# ---------------------------------------------------------------------------

def prepare_text_for_embedding(doc: dict) -> str:
    """
    Ghép các trường quan trọng thành 1 chuỗi để encode.
    Giữ text gốc (không lowercase) vì model đã xử lý nội bộ.
    Giới hạn độ dài để tránh truncation quá nhiều.
    """
    parts = []

    # Tên sản phẩm — quan trọng nhất
    name = doc.get("name", "")
    if name:
        parts.append(name)

    # Category level2 + level3 (ngắn gọn, giàu thông tin)
    cat = doc.get("category", {})
    cat_str = " ".join(filter(None, [cat.get("level2", ""), cat.get("level3", "")]))
    if cat_str:
        parts.append(cat_str)

    # Thành phần chính (nếu có)
    ingredients = doc.get("ingredients", [])
    if ingredients:
        parts.append("Thành phần: " + ", ".join(ingredients[:5]))

    # Description ngắn (lấy ~300 ký tự đầu để tránh truncation)
    desc = doc.get("description", "")
    if desc:
        parts.append(desc[:300])

    return " | ".join(parts)


# ---------------------------------------------------------------------------
# Build FAISS index
# ---------------------------------------------------------------------------

def build_faiss_index(embeddings: np.ndarray) -> "faiss.IndexFlatIP":
    """
    Build FAISS IndexFlatIP (Inner Product = cosine similarity nếu đã normalize).
    Với 400 docs: IndexFlatIP là đủ nhanh, không cần IVF/HNSW.

    Nếu corpus > 100k docs, dùng:
      index = faiss.IndexIVFFlat(quantizer, dim, nlist)
    """
    import faiss
    dim = embeddings.shape[1]

    # Normalize để cosine similarity = inner product
    faiss.normalize_L2(embeddings)

    index = faiss.IndexFlatIP(dim)
    index.add(embeddings)

    return index


def encode_corpus(
    corpus: list[dict],
    model_name: str,
    batch_size: int = BATCH_SIZE,
) -> np.ndarray:
    """Encode toàn bộ corpus, trả về numpy array (n_docs, dim)."""
    from sentence_transformers import SentenceTransformer

    print(f"  Load model: {model_name}")
    t0 = time.time()
    model = SentenceTransformer(model_name)
    print(f"  Model loaded: {time.time()-t0:.1f}s | dim={model.get_sentence_embedding_dimension()}")

    texts = [prepare_text_for_embedding(doc) for doc in corpus]

    print(f"  Encoding {len(texts)} documents (batch_size={batch_size})...")
    t1 = time.time()
    embeddings = model.encode(
        texts,
        batch_size=batch_size,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True,   # L2 normalize → cosine via inner product
    )
    print(f"  Encode hoàn tất: {time.time()-t1:.1f}s | shape={embeddings.shape}")

    return embeddings.astype("float32")


# ---------------------------------------------------------------------------
# Save / Load
# ---------------------------------------------------------------------------

def save_index(index, corpus: list[dict], model_name: str, embeddings: np.ndarray):
    import faiss

    print(f"  Lưu FAISS index → {FAISS_PATH}")
    faiss.write_index(index, str(FAISS_PATH))

    # Lưu embedding raw để có thể rebuild index sau nếu cần
    emb_path = BASE_DIR / "data" / "embeddings.npy"
    np.save(emb_path, embeddings)
    print(f"  Lưu embeddings → {emb_path}")

    meta = {
        "model_name": model_name,
        "total_docs": len(corpus),
        "embedding_dim": embeddings.shape[1],
        "index_type": "IndexFlatIP",
        "docs": [
            {
                "id"              : doc["id"],
                "idx"             : doc["idx"],
                "name"            : doc["name"],
                "price"           : doc["price"],
                "price_int"       : doc["price_int"],
                "category"        : doc["category"],
                "description_short": doc["description_short"],
                "ingredients"     : doc["ingredients"],
                "avg_rating"      : doc["avg_rating"],
                "total_reviews"   : doc["total_reviews"],
                "url"             : doc["url"],
            }
            for doc in corpus
        ],
    }
    print(f"  Lưu metadata → {META_PATH}")
    with open(META_PATH, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)


def load_index():
    """
    Load FAISS index + metadata.
    Dùng trong semantic_search.py.
    """
    import faiss
    index = faiss.read_index(str(FAISS_PATH))
    with open(META_PATH, encoding="utf-8") as f:
        meta = json.load(f)
    return index, meta["docs"], meta["model_name"]


# ---------------------------------------------------------------------------
# Smoke test
# ---------------------------------------------------------------------------

def smoke_test(index, docs: list[dict], model_name: str):
    from sentence_transformers import SentenceTransformer
    import faiss

    print("\n=== SMOKE TEST ===")
    model = SentenceTransformer(model_name)

    test_queries = [
        "thuốc bổ sung magie cho người tập gym",
        "vitamin C tăng đề kháng miễn dịch",
        "omega 3 tốt cho tim mạch",
        "collagen uống đẹp da chống lão hóa",
        "probiotic hỗ trợ tiêu hóa",
    ]

    for query in test_queries:
        q_vec = model.encode([query], normalize_embeddings=True).astype("float32")
        scores, indices = index.search(q_vec, k=3)
        print(f"\nQuery: '{query}'")
        for rank, (score, idx) in enumerate(zip(scores[0], indices[0]), 1):
            if idx < len(docs):
                print(f"  {rank}. [{score:.3f}] {docs[idx]['name'][:70]}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Build FAISS vector index")
    parser.add_argument(
        "--model", default=DEFAULT_MODEL,
        help=f"Sentence transformer model (default: {DEFAULT_MODEL})"
    )
    parser.add_argument(
        "--batch-size", type=int, default=BATCH_SIZE,
        help=f"Batch size for encoding (default: {BATCH_SIZE})"
    )
    args = parser.parse_args()

    print("=" * 55)
    print("  BUILD VECTOR INDEX (FAISS)")
    print("=" * 55)
    print(f"  Model     : {args.model}")
    print(f"  Batch size: {args.batch_size}")

    print(f"\n[1/4] Đọc corpus từ {CORPUS_PATH}...")
    with open(CORPUS_PATH, encoding="utf-8") as f:
        corpus = json.load(f)
    print(f"      → {len(corpus)} documents")

    # Preview text đầu vào
    print(f"\n  Sample embedding input:")
    sample_text = prepare_text_for_embedding(corpus[0])
    print(f"  {sample_text[:200]}...")

    print("\n[2/4] Encode corpus...")
    embeddings = encode_corpus(corpus, args.model, args.batch_size)

    print("\n[3/4] Build FAISS index...")
    import faiss
    index = build_faiss_index(embeddings)
    print(f"  Index built: {index.ntotal} vectors, dim={embeddings.shape[1]}")

    print("\n[4/4] Lưu index...")
    save_index(index, corpus, args.model, embeddings)

    # Smoke test
    smoke_test(index, corpus, args.model)

    print("\n✅ Vector Index build hoàn tất!")
    print(f"   {FAISS_PATH}")
    print(f"   {META_PATH}")


if __name__ == "__main__":
    main()