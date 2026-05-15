"""
name_search.py
--------------
Tìm kiếm theo tên sản phẩm: exact match + fuzzy match.
Dùng khi user gõ đúng hoặc gần đúng tên sản phẩm.

Chạy demo:
  python search/name_search.py
"""

import json
import re
import unicodedata
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
BASE_DIR  = Path(__file__).resolve().parent.parent
META_PATH = BASE_DIR / "data" / "bm25_meta.json"

_docs: Optional[list[dict]] = None

def _load_docs() -> list[dict]:
    global _docs
    if _docs is None:
        with open(META_PATH, encoding="utf-8") as f:
            _docs = json.load(f)["docs"]
    return _docs


# ---------------------------------------------------------------------------
# Chuẩn hóa
# ---------------------------------------------------------------------------

def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text).lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()

def _tokenset(text: str) -> set[str]:
    return {t for t in _normalize(text).split() if len(t) > 1}


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def _score_exact(query_norm: str, name_norm: str) -> float:
    return 1.0 if query_norm in name_norm else 0.0

def _score_token_overlap(query_tokens: set, doc_tokens: set) -> float:
    if not query_tokens:
        return 0.0
    return len(query_tokens & doc_tokens) / len(query_tokens)

def _score_prefix(query_norm: str, name_norm: str) -> float:
    return 0.3 if name_norm.startswith(query_norm) else 0.0


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def name_search(
    query: str,
    top_k: int = 10,
    min_score: float = 0.3,
    filter_category: Optional[str] = None,
    filter_max_price: Optional[int] = None,
    filter_min_price: Optional[int] = None,
) -> list[dict]:
    """
    Tìm kiếm sản phẩm theo tên với exact + fuzzy matching.

    Args:
        query            : Tên sản phẩm cần tìm
        top_k            : Số kết quả trả về
        min_score        : Ngưỡng score tối thiểu (0–1.3)
        filter_category  : Lọc theo category (không phân biệt hoa/thường)
        filter_max_price : Lọc giá tối đa (VNĐ)
        filter_min_price : Lọc giá tối thiểu (VNĐ)

    Returns:
        List[dict] — doc fields + 'score' + 'match_type'
    """
    docs = _load_docs()
    query_norm   = _normalize(query)
    query_tokens = _tokenset(query)
    results = []

    for doc in docs:
        # Filter
        if filter_category:
            cat = doc.get("category", {})
            cat_str = " ".join([cat.get("level1",""), cat.get("level2",""), cat.get("level3","")]).lower()
            if filter_category.lower() not in cat_str:
                continue
        price = doc.get("price_int")
        if filter_max_price and price and price > filter_max_price:
            continue
        if filter_min_price and price and price < filter_min_price:
            continue

        # Score
        name_norm   = _normalize(doc["name"])
        name_tokens = _tokenset(doc["name"])
        exact   = _score_exact(query_norm, name_norm)
        overlap = _score_token_overlap(query_tokens, name_tokens)
        prefix  = _score_prefix(query_norm, name_norm)

        if exact > 0:
            score      = 1.0 + prefix
            match_type = "exact"
        else:
            score      = overlap + prefix
            match_type = "fuzzy" if overlap >= min_score else "none"

        if score < min_score:
            continue

        results.append({**doc, "score": round(score, 4), "match_type": match_type})

    results.sort(key=lambda x: (-x["score"], -(x["avg_rating"] or 0)))
    return results[:top_k]


# ---------------------------------------------------------------------------
# Demo
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys
    queries = sys.argv[1:] or [
        "Vitamin C Blackmores",
        "omega 3",
        "collagen neocell",
        "magie bisglycinate",
        "probiotics optibac",
    ]
    for query in queries:
        print(f"\n{'='*60}\nQuery: '{query}'\n{'='*60}")
        results = name_search(query, top_k=5)
        if not results:
            print("  Không tìm thấy kết quả.")
        for i, r in enumerate(results, 1):
            print(f"  {i}. [{r['match_type']:5s}|{r['score']:.2f}] {r['name'][:65]}")
            print(f"     {r['price']} | ⭐ {r['avg_rating']} ({r['total_reviews']} reviews)")