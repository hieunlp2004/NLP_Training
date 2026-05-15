"""
hybrid_search.py
----------------
Hybrid search = BM25 + Semantic Search, kết hợp bằng Reciprocal Rank Fusion (RRF).

RRF là cách tốt nhất để kết hợp 2 ranking list khác scale:
  score(doc) = Σ 1 / (k + rank_in_list)
  với k=60 (hằng số chuẩn của RRF)

Ưu điểm:
  - BM25 giỏi: keyword chính xác, tên thương hiệu, hoạt chất cụ thể
  - Semantic giỏi: đồng nghĩa, ngữ cảnh, query mờ
  - RRF kết hợp cả hai → kết quả tốt hơn từng cái riêng lẻ

Chạy demo:
  python search/hybrid_search.py
  python search/hybrid_search.py "thuốc bổ sung cho người già yếu"
"""

import json
from pathlib import Path
from typing import Optional, Literal

BASE_DIR  = Path(__file__).resolve().parent.parent
META_PATH = BASE_DIR / "data" / "bm25_meta.json"

# ---------------------------------------------------------------------------
# Import các search module
# ---------------------------------------------------------------------------
import sys
sys.path.insert(0, str(BASE_DIR / "search"))

from bm25_search     import bm25_search, bm25_get_scores_all
from semantic_search import semantic_search, semantic_get_scores_all

# ---------------------------------------------------------------------------
# Load docs (dùng chung)
# ---------------------------------------------------------------------------
_docs: Optional[list[dict]] = None

def _load_docs() -> list[dict]:
    global _docs
    if _docs is None:
        with open(META_PATH, encoding="utf-8") as f:
            _docs = json.load(f)["docs"]
    return _docs


# ---------------------------------------------------------------------------
# RRF Fusion
# ---------------------------------------------------------------------------

def _rrf_fusion(
    bm25_ranked: list[tuple[int, float]],
    semantic_ranked: list[tuple[int, float]],
    k: int = 60,
    bm25_weight: float = 1.0,
    semantic_weight: float = 1.0,
) -> list[tuple[int, float]]:
    """
    Reciprocal Rank Fusion.

    Args:
        bm25_ranked     : List (doc_idx, bm25_score) đã sắp xếp giảm dần
        semantic_ranked : List (doc_idx, semantic_score) đã sắp xếp giảm dần
        k               : Hằng số RRF (60 là chuẩn)
        bm25_weight     : Trọng số cho BM25 (tăng nếu query keyword cụ thể)
        semantic_weight : Trọng số cho Semantic (tăng nếu query mờ)

    Returns:
        List (doc_idx, rrf_score) đã sắp xếp giảm dần
    """
    rrf_scores: dict[int, float] = {}

    for rank, (doc_idx, _) in enumerate(bm25_ranked, start=1):
        rrf_scores[doc_idx] = rrf_scores.get(doc_idx, 0.0) + bm25_weight / (k + rank)

    for rank, (doc_idx, _) in enumerate(semantic_ranked, start=1):
        rrf_scores[doc_idx] = rrf_scores.get(doc_idx, 0.0) + semantic_weight / (k + rank)

    return sorted(rrf_scores.items(), key=lambda x: -x[1])


# ---------------------------------------------------------------------------
# Filter helper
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

def hybrid_search(
    query: str,
    top_k: int = 10,
    # RRF params
    rrf_k: int = 60,
    bm25_weight: float = 1.0,
    semantic_weight: float = 1.0,
    # Filters
    filter_category: Optional[str] = None,
    filter_min_price: Optional[int] = None,
    filter_max_price: Optional[int] = None,
    filter_min_rating: Optional[float] = None,
    # Mode
    mode: Literal["hybrid", "bm25_only", "semantic_only"] = "hybrid",
) -> list[dict]:
    """
    Hybrid search kết hợp BM25 + Semantic qua RRF.

    Args:
        query            : Câu truy vấn tự nhiên tiếng Việt hoặc Anh
        top_k            : Số kết quả trả về
        rrf_k            : Hằng số RRF (mặc định 60 — không nên đổi)
        bm25_weight      : Trọng số BM25 trong fusion (mặc định 1.0)
        semantic_weight  : Trọng số Semantic trong fusion (mặc định 1.0)
        filter_category  : Lọc theo category
        filter_min_price : Giá tối thiểu (VNĐ)
        filter_max_price : Giá tối đa (VNĐ)
        filter_min_rating: Rating tối thiểu
        mode             : "hybrid" | "bm25_only" | "semantic_only"

    Returns:
        List[dict] — doc fields + 'score' (RRF score) + 'rank'
                     + 'bm25_rank' + 'semantic_rank' (để debug)
    """
    docs = _load_docs()

    # --- Fallback modes ---
    if mode == "bm25_only":
        return bm25_search(
            query, top_k=top_k,
            filter_category=filter_category,
            filter_min_price=filter_min_price,
            filter_max_price=filter_max_price,
            filter_min_rating=filter_min_rating,
        )

    if mode == "semantic_only":
        return semantic_search(
            query, top_k=top_k,
            filter_category=filter_category,
            filter_min_price=filter_min_price,
            filter_max_price=filter_max_price,
            filter_min_rating=filter_min_rating,
        )

    # --- Hybrid: lấy full ranked list từ cả hai ---
    bm25_ranked     = bm25_get_scores_all(query)      # [(idx, score), ...]
    semantic_ranked = semantic_get_scores_all(query)   # [(idx, score), ...]

    # Build rank lookup để gắn vào kết quả
    bm25_rank_map     = {idx: rank for rank, (idx, _) in enumerate(bm25_ranked, 1)}
    semantic_rank_map = {idx: rank for rank, (idx, _) in enumerate(semantic_ranked, 1)}

    # RRF fusion
    fused = _rrf_fusion(bm25_ranked, semantic_ranked, rrf_k, bm25_weight, semantic_weight)

    # Filter và lấy top_k
    results = []
    for doc_idx, rrf_score in fused:
        if doc_idx >= len(docs):
            continue
        doc = docs[doc_idx]
        if not _passes_filter(doc, filter_category, filter_min_price, filter_max_price, filter_min_rating):
            continue
        results.append({
            **doc,
            "score"         : round(rrf_score, 6),
            "rank"          : len(results) + 1,
            "bm25_rank"     : bm25_rank_map.get(doc_idx, None),
            "semantic_rank" : semantic_rank_map.get(doc_idx, None),
        })
        if len(results) >= top_k:
            break

    return results


def search(
    query: str,
    top_k: int = 10,
    use_semantic: bool = True,
    **kwargs,
) -> list[dict]:
    """
    Entry point đơn giản — tự động chọn mode.

    Nếu vector index chưa build (use_semantic=False hoặc file không tồn tại):
    → fallback về BM25.
    """
    faiss_path = BASE_DIR / "data" / "vector_index.faiss"

    if not use_semantic or not faiss_path.exists():
        return bm25_search(query, top_k=top_k, **kwargs)

    try:
        return hybrid_search(query, top_k=top_k, **kwargs)
    except Exception as e:
        print(f"[HybridSearch] Semantic lỗi ({e}), fallback về BM25.")
        return bm25_search(query, top_k=top_k, **kwargs)


# ---------------------------------------------------------------------------
# Demo / CLI
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys

    queries = sys.argv[1:] or [
        "bổ sung dinh dưỡng cho người già",
        "giúp ngủ ngon giảm lo âu stress",
        "tăng cường sinh lý nam",
        "viên uống đẹp da trắng sáng",
        "hỗ trợ giảm cân đốt mỡ bụng",
    ]

    # Kiểm tra semantic có available không
    faiss_path = BASE_DIR / "data" / "vector_index.faiss"
    has_semantic = faiss_path.exists()

    if not has_semantic:
        print("[!] Vector index chưa build. Chạy: python indexing/build_vector_index.py")
        print("[!] Demo sẽ chỉ dùng BM25.\n")

    for query in queries:
        print(f"\n{'='*65}\n  Query: '{query}'\n{'='*65}")

        if has_semantic:
            results = hybrid_search(query, top_k=5)
            for r in results:
                b_rank = r.get("bm25_rank", "-") or "-"
                s_rank = r.get("semantic_rank", "-") or "-"
                print(f"  {r['rank']}. [RRF:{r['score']:.4f} | BM25:{b_rank:>3} | SEM:{s_rank:>3}]")
                print(f"       {r['name'][:62]}")
                print(f"       {r['price']:15s} | ⭐ {r['avg_rating']}")
        else:
            results = bm25_search(query, top_k=5)
            for r in results:
                print(f"  {r['rank']}. [{r['score']:6.2f}] {r['name'][:62]}")
                print(f"       {r['price']:15s} | ⭐ {r['avg_rating']}")

    # Demo filter
    print(f"\n{'='*65}\n  Demo filter: Vitamin D + giá 200k-800k + rating ≥ 4.8\n{'='*65}")
    filter_results = bm25_search(
        "vitamin d xương",
        top_k=5,
        filter_category="Vitamin D",
        filter_min_price=200_000,
        filter_max_price=800_000,
        filter_min_rating=4.8,
    )
    if not filter_results:
        print("  Không có kết quả với filter này.")
    for r in filter_results:
        print(f"  {r['rank']}. {r['name'][:60]} — {r['price']}")