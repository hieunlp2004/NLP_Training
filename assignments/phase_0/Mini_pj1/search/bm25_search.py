"""
bm25_search.py
--------------
Keyword search dùng BM25Okapi — load index đã build sẵn.

Thư viện cần: rank-bm25, underthesea
  pip install rank-bm25 underthesea

Chạy demo:
  python search/bm25_search.py
  python search/bm25_search.py "omega 3 tim mạch"
"""

import json
import pickle
from pathlib import Path
from typing import Optional

from underthesea import word_tokenize

BASE_DIR   = Path(__file__).resolve().parent.parent
INDEX_PATH = BASE_DIR / "data" / "bm25_index.pkl"
META_PATH  = BASE_DIR / "data" / "bm25_meta.json"

_bm25 = None
_docs: Optional[list[dict]] = None


def _load():
    global _bm25, _docs
    if _bm25 is None:
        with open(INDEX_PATH, "rb") as f:
            _bm25 = pickle.load(f)
        with open(META_PATH, encoding="utf-8") as f:
            _docs = json.load(f)["docs"]


def _tokenize(text: str) -> list[str]:
    """Tokenize tiếng Việt: 'bổ sung' → 'bổ_sung'."""
    if not text:
        return []
    return [t for t in word_tokenize(text.lower(), format="text").split() if len(t) > 1]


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


def bm25_search(
    query: str,
    top_k: int = 10,
    filter_category: Optional[str] = None,
    filter_min_price: Optional[int] = None,
    filter_max_price: Optional[int] = None,
    filter_min_rating: Optional[float] = None,
) -> list[dict]:
    """
    Tìm kiếm keyword dùng BM25.

    Args:
        query             : Câu truy vấn tự nhiên tiếng Việt
        top_k             : Số kết quả trả về
        filter_category   : Lọc theo category (ví dụ: "Collagen", "Vitamin D")
        filter_min_price  : Giá tối thiểu (VNĐ)
        filter_max_price  : Giá tối đa (VNĐ)
        filter_min_rating : Rating tối thiểu (ví dụ: 4.5)

    Returns:
        List[dict] — doc fields + 'score' + 'rank'
    """
    _load()
    tokens = _tokenize(query)
    if not tokens:
        return []

    scores = _bm25.get_scores(tokens)

    scored = []
    for idx, (doc, score) in enumerate(zip(_docs, scores)):
        if score <= 0:
            continue
        if not _passes_filter(doc, filter_category, filter_min_price, filter_max_price, filter_min_rating):
            continue
        scored.append((score, idx, doc))

    scored.sort(key=lambda x: -x[0])

    return [
        {**doc, "score": round(float(score), 4), "rank": rank}
        for rank, (score, idx, doc) in enumerate(scored[:top_k], 1)
    ]


def bm25_get_scores_all(query: str) -> list[tuple[int, float]]:
    """
    Trả về [(idx, score)] cho tất cả docs có score > 0.
    Dùng nội bộ cho hybrid search.
    """
    _load()
    tokens = _tokenize(query)
    if not tokens:
        return []
    scores = _bm25.get_scores(tokens)
    return [(i, float(s)) for i, s in enumerate(scores) if s > 0]


if __name__ == "__main__":
    import sys
    queries = sys.argv[1:] or [
        "magie xương cơ bắp tập gym",
        "vitamin c tăng sức đề kháng",
        "omega 3 tim mạch",
        "collagen uống đẹp da chống lão hóa",
        "probiotics hỗ trợ tiêu hóa",
        "kẽm tăng cường miễn dịch",
        "canxi xương khớp người cao tuổi",
    ]
    for query in queries:
        print(f"\n{'='*65}\n  Query: '{query}'\n{'='*65}")
        results = bm25_search(query, top_k=5)
        if not results:
            print("  Không tìm thấy kết quả.")
            continue
        for r in results:
            cat_l2 = r["category"].get("level2","")
            print(f"  {r['rank']}. [{r['score']:6.2f}] {r['name'][:62]}")
            print(f"       {r['price']:15s} | ⭐ {r['avg_rating']} | {cat_l2}")

    # Demo filter
    print(f"\n{'='*65}\n  Filter: Collagen + giá < 500k\n{'='*65}")
    for r in bm25_search("collagen da", top_k=5, filter_category="Collagen", filter_max_price=500_000):
        print(f"  {r['rank']}. {r['name'][:60]} — {r['price']}")