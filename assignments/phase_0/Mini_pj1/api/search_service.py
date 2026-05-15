"""
search_service.py
-----------------
Wrapper gộp name_search + bm25_search + hybrid_search thành 1 interface
duy nhất cho API dùng. Tự chọn mode phù hợp, tự fallback khi cần.
"""

import sys
from pathlib import Path
from typing import Optional, Literal

# Thêm thư mục gốc vào path để import search modules
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "search"))
sys.path.insert(0, str(BASE_DIR))

from search.bm25_search  import bm25_search, bm25_get_scores_all
from search.name_search  import name_search

# Vector index optional
_has_vector = (BASE_DIR / "data" / "vector_index.faiss").exists()

SearchMode = Literal["auto", "bm25", "name", "hybrid"]


class SearchService:
    """
    Interface tìm kiếm duy nhất cho API.

    mode="auto" (mặc định):
      - Query ngắn ≤ 3 từ và có nhiều chữ hoa (tên thương hiệu) → name_search trước
      - Còn lại → bm25 (hoặc hybrid nếu có vector index)
    """

    def __init__(self):
        self._ready = False

    def _ensure_ready(self):
        """Lazy init — chỉ load lần đầu khi có request."""
        if self._ready:
            return
        # Warm up BM25 (load index vào memory)
        bm25_search("test", top_k=1)
        self._ready = True

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def search(
        self,
        query: str,
        mode: SearchMode = "auto",
        top_k: int = 10,
        filter_category: Optional[str] = None,
        filter_min_price: Optional[int] = None,
        filter_max_price: Optional[int] = None,
        filter_min_rating: Optional[float] = None,
    ) -> tuple[list[dict], str]:
        """
        Tìm kiếm sản phẩm.

        Returns:
            (results, actual_mode_used)
        """
        self._ensure_ready()

        query = query.strip()
        if not query:
            return [], mode

        filters = dict(
            filter_category=filter_category,
            filter_min_price=filter_min_price,
            filter_max_price=filter_max_price,
            filter_min_rating=filter_min_rating,
        )

        # --- Chọn mode ---
        actual_mode = mode
        if mode == "auto":
            actual_mode = self._pick_mode(query)

        # --- Thực thi ---
        if actual_mode == "name":
            results = name_search(query, top_k=top_k, **filters)

        elif actual_mode == "hybrid" and _has_vector:
            from search.hybrid_search import hybrid_search
            results = hybrid_search(query, top_k=top_k, **filters)

        else:
            # bm25 (hoặc fallback từ hybrid khi chưa có vector index)
            actual_mode = "bm25"
            results = bm25_search(query, top_k=top_k, **filters)

        return results, actual_mode

    def _pick_mode(self, query: str) -> str:
        """
        Heuristic chọn mode tự động:
        - Query ngắn (≤ 3 từ) + có chữ hoa → tên sản phẩm → name
        - Còn lại → bm25 (hoặc hybrid)
        """
        words = query.split()
        has_uppercase = any(w[0].isupper() for w in words if w)
        if len(words) <= 3 and has_uppercase:
            return "name"
        return "hybrid" if _has_vector else "bm25"

    def get_by_id(self, doc_id: str) -> Optional[dict]:
        """Lấy chi tiết 1 sản phẩm theo id."""
        import json
        corpus_path = BASE_DIR / "data" / "corpus.json"
        with open(corpus_path, encoding="utf-8") as f:
            corpus = json.load(f)
        for doc in corpus:
            if doc["id"] == doc_id:
                return doc
        return None

    def list_products(
        self,
        page: int = 1,
        page_size: int = 20,
        filter_category: Optional[str] = None,
    ) -> tuple[list[dict], int]:
        """
        Lấy danh sách sản phẩm có phân trang.
        Returns: (items, total_count)
        """
        import json
        meta_path = BASE_DIR / "data" / "bm25_meta.json"
        with open(meta_path, encoding="utf-8") as f:
            docs = json.load(f)["docs"]

        if filter_category:
            docs = [
                d for d in docs
                if filter_category.lower() in " ".join([
                    d["category"].get("level1",""),
                    d["category"].get("level2",""),
                    d["category"].get("level3",""),
                ]).lower()
            ]

        total = len(docs)
        start = (page - 1) * page_size
        end   = start + page_size
        return docs[start:end], total

    def health(self) -> dict:
        indexes = ["bm25_index.pkl", "bm25_meta.json", "corpus.json"]
        loaded  = [f for f in indexes if (BASE_DIR / "data" / f).exists()]
        if _has_vector:
            loaded.append("vector_index.faiss")

        import json
        meta_path = BASE_DIR / "data" / "bm25_meta.json"
        with open(meta_path, encoding="utf-8") as f:
            total = len(json.load(f)["docs"])

        return {
            "status"         : "ok",
            "total_products" : total,
            "indexes_loaded" : loaded,
        }


# Singleton — dùng chung toàn app
search_service = SearchService()