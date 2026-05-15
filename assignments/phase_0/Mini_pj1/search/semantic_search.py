"""
semantic_search.py
------------------
Semantic search dùng FAISS vector index + sentence-transformers.

Thư viện cần: faiss-cpu, sentence-transformers
  pip install faiss-cpu sentence-transformers

NOTE: Cần build vector index trước:
  python indexing/build_vector_index.py

Chạy demo:
  python search/semantic_search.py
  python search/semantic_search.py "thuốc bổ sung cho người già"
"""

import json
from pathlib import Path
from typing import Optional
import numpy as np

BASE_DIR    = Path(__file__).resolve().parent.parent
FAISS_PATH  = BASE_DIR / "data" / "vector_index.faiss"
META_PATH   = BASE_DIR / "data" / "vector_meta.json"

_index = None
_docs: Optional[list[dict]] = None
_model = None
_model_name: Optional[str] = None

# ---------------------------------------------------------------------------
# Lazy load
# ---------------------------------------------------------------------------

def _load():
    global _index, _docs, _model, _model_name
    if _index is not None:
        return

    if not FAISS_PATH.exists():
        raise FileNotFoundError(
            f"Vector index không tồn tại: {FAISS_PATH}\n"
            "Hãy chạy: python indexing/build_vector_index.py"
        )

    import faiss
    from sentence_transformers import SentenceTransformer

    _index = faiss.read_index(str(FAISS_PATH))

    with open(META_PATH, encoding="utf-8") as f:
        meta = json.load(f)
    _docs       = meta["docs"]
    _model_name = meta["model_name"]

    print(f"[SemanticSearch] Loaded index: {_index.ntotal} vectors | model: {_model_name}")
    _model = SentenceTransformer(_model_name)


# ---------------------------------------------------------------------------
# Filter helper (shared với bm25_search)
# ---------------------------------------------------------------------------

def _passes_filter(
    doc: dict,
    filter_category: Optional[str],
    filter_min_price: Optional[int],
    filter_max_price: Optional[int],
    filter_min_rating: Optional[float],
) -> bool:
    if filter_category:
        cat = doc.get("category", {})
        cat_str = " ".join([cat.get("level1",""), cat.get("level2",""), cat.get("level3","")]).lower()
        if filter_category.lower() not in cat_str:
            return False
    price = doc.get("price_int")
    if filter_min_price and price and price < filter_min_price:
        return False
    if filter_max_price and price and price > filter_max_price:
        return False
    rating = doc.get("avg_rating")
    if filter_min_rating and (rating is None or rating < filter_min_rating):
        return False
    return True


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def semantic_search(
    query: str,
    top_k: int = 10,
    fetch_k: int = 50,
    filter_category: Optional[str] = None,
    filter_min_price: Optional[int] = None,
    filter_max_price: Optional[int] = None,
    filter_min_rating: Optional[float] = None,
) -> list[dict]:
    """
    Tìm kiếm ngữ nghĩa dùng vector similarity.

    Hiểu được:
    - Đồng nghĩa: "magie" ↔ "magnesium", "vitamin c" ↔ "ascorbic acid"
    - Ngữ cảnh: "thuốc bổ cho người tập gym" → magnesium, protein, bcaa
    - Tiếng Anh lẫn tiếng Việt trong query

    Args:
        query            : Câu truy vấn tự nhiên
        top_k            : Số kết quả cuối trả về (sau filter)
        fetch_k          : Số kết quả fetch từ FAISS trước khi filter (nên > top_k)
        filter_category  : Lọc theo category
        filter_min_price : Giá tối thiểu (VNĐ)
        filter_max_price : Giá tối đa (VNĐ)
        filter_min_rating: Rating tối thiểu

    Returns:
        List[dict] — doc fields + 'score' (cosine similarity 0–1) + 'rank'
    """
    _load()
    import faiss

    # Encode query
    q_vec = _model.encode([query], normalize_embeddings=True).astype("float32")

    # Tìm top fetch_k từ FAISS (để có buffer sau filter)
    k = min(fetch_k, _index.ntotal)
    scores, indices = _index.search(q_vec, k)

    results = []
    for score, idx in zip(scores[0], indices[0]):
        if idx < 0 or idx >= len(_docs):
            continue
        doc = _docs[idx]
        if not _passes_filter(doc, filter_category, filter_min_price, filter_max_price, filter_min_rating):
            continue
        results.append({
            **doc,
            "score": round(float(score), 4),
            "rank" : len(results) + 1,
        })
        if len(results) >= top_k:
            break

    return results


def semantic_get_scores_all(query: str, top_k: int = 400) -> list[tuple[int, float]]:
    """
    Trả về [(idx, score)] cho top_k docs.
    Dùng nội bộ cho hybrid search.
    """
    _load()

    q_vec = _model.encode([query], normalize_embeddings=True).astype("float32")
    k = min(top_k, _index.ntotal)
    scores, indices = _index.search(q_vec, k)

    return [
        (int(idx), float(score))
        for score, idx in zip(scores[0], indices[0])
        if idx >= 0
    ]


# ---------------------------------------------------------------------------
# Demo / CLI
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys

    queries = sys.argv[1:] or [
        "thuốc bổ sung cho người tập gym",
        "sản phẩm giúp ngủ ngon giảm stress",
        "bổ sung dinh dưỡng cho người cao tuổi",
        "viên uống tốt cho mắt",
        "hỗ trợ giảm cân đốt mỡ",
    ]

    print("[SemanticSearch] Loading model & index...")
    _load()

    for query in queries:
        print(f"\n{'='*65}\n  Query: '{query}'\n{'='*65}")
        results = semantic_search(query, top_k=5)
        if not results:
            print("  Không tìm thấy kết quả.")
            continue
        for r in results:
            cat_l2 = r["category"].get("level2", "")
            print(f"  {r['rank']}. [{r['score']:.3f}] {r['name'][:62]}")
            print(f"       {r['price']:15s} | ⭐ {r['avg_rating']} | {cat_l2}")