"""
build_bm25_index.py
-------------------
Build BM25 index từ corpus.json và lưu ra file để reuse.

Thư viện cần: rank-bm25, underthesea
  pip install rank-bm25 underthesea

Chạy:
  python indexing/build_bm25_index.py

Output:
  data/bm25_index.pkl    — BM25 model (pickle)
  data/bm25_meta.json    — metadata (doc ids, tokenized texts)
"""

import json
import pickle
import time
from pathlib import Path

from rank_bm25 import BM25Okapi
from underthesea import word_tokenize

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
CORPUS_PATH  = BASE_DIR / "data" / "corpus.json"
INDEX_PATH   = BASE_DIR / "data" / "bm25_index.pkl"
META_PATH    = BASE_DIR / "data" / "bm25_meta.json"

# Các trường được tokenize và ghép lại để build BM25
# Trọng số mô phỏng bằng cách lặp lại trường quan trọng
FIELD_WEIGHTS = {
    "name_clean"       : 3,   # lặp 3 lần → tăng độ quan trọng
    "category_clean"   : 2,
    "ingredients_clean": 2,
    "description_clean": 1,
}

# ---------------------------------------------------------------------------
# Tokenize tiếng Việt
# ---------------------------------------------------------------------------

def tokenize_vi(text: str) -> list[str]:
    """
    Tokenize tiếng Việt bằng underthesea.
    'bổ sung' → ['bổ_sung'] (giữ bigram có nghĩa).
    """
    if not text:
        return []
    # underthesea word_tokenize format='text' → 'bổ sung' trở thành 'bổ_sung'
    tokenized_str = word_tokenize(text, format="text")
    tokens = tokenized_str.split()
    # Lọc token quá ngắn (1 ký tự) — thường là noise
    tokens = [t for t in tokens if len(t) > 1]
    return tokens


def build_weighted_tokens(doc: dict) -> list[str]:
    """
    Ghép tokens từ nhiều trường với trọng số khác nhau.
    Ví dụ: name_clean lặp 3 lần → BM25 sẽ ưu tiên match ở tên sản phẩm.
    """
    all_tokens = []
    for field, weight in FIELD_WEIGHTS.items():
        text = doc.get(field, "")
        if not text:
            continue
        tokens = tokenize_vi(text)
        all_tokens.extend(tokens * weight)
    return all_tokens


# ---------------------------------------------------------------------------
# Build index
# ---------------------------------------------------------------------------

def build_bm25_index(corpus: list[dict]) -> tuple[BM25Okapi, list[dict]]:
    """
    Trả về (bm25_model, tokenized_corpus).
    tokenized_corpus là list dict: {id, idx, tokens}
    """
    print(f"  Tokenizing {len(corpus)} documents...")
    tokenized_corpus = []
    t0 = time.time()

    for i, doc in enumerate(corpus):
        tokens = build_weighted_tokens(doc)
        tokenized_corpus.append({
            "id"    : doc["id"],
            "idx"   : doc["idx"],
            "tokens": tokens,
            "token_count": len(tokens),
        })

        # Progress log mỗi 50 doc
        if (i + 1) % 50 == 0:
            elapsed = time.time() - t0
            eta = elapsed / (i + 1) * (len(corpus) - i - 1)
            print(f"    [{i+1}/{len(corpus)}] {elapsed:.1f}s elapsed, ETA {eta:.0f}s")

    elapsed = time.time() - t0
    print(f"  Tokenize hoàn tất: {elapsed:.1f}s")

    print("  Building BM25 model...")
    t1 = time.time()
    token_lists = [doc["tokens"] for doc in tokenized_corpus]
    bm25 = BM25Okapi(token_lists)
    print(f"  BM25 build: {time.time()-t1:.2f}s")

    return bm25, tokenized_corpus


# ---------------------------------------------------------------------------
# Save / Load
# ---------------------------------------------------------------------------

def save_index(bm25: BM25Okapi, tokenized_corpus: list[dict], corpus: list[dict]):
    # Lưu BM25 model bằng pickle
    print(f"  Lưu BM25 model → {INDEX_PATH}")
    with open(INDEX_PATH, "wb") as f:
        pickle.dump(bm25, f)

    # Lưu metadata (không lưu tokens đầy đủ để tiết kiệm dung lượng)
    meta = {
        "total_docs": len(corpus),
        "doc_order": [
            {
                "id"         : tc["id"],
                "idx"        : tc["idx"],
                "token_count": tc["token_count"],
            }
            for tc in tokenized_corpus
        ],
        # Lưu document summary để search trả về kết quả mà không cần load corpus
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


def load_index() -> tuple[BM25Okapi, list[dict]]:
    """Load BM25 index và metadata. Dùng trong search module."""
    with open(INDEX_PATH, "rb") as f:
        bm25 = pickle.load(f)
    with open(META_PATH, encoding="utf-8") as f:
        meta = json.load(f)
    return bm25, meta["docs"]


# ---------------------------------------------------------------------------
# Quick smoke test
# ---------------------------------------------------------------------------

def smoke_test(bm25: BM25Okapi, docs: list[dict]):
    print("\n=== SMOKE TEST ===")
    test_queries = [
        "magie xương cơ bắp",
        "vitamin c tăng đề kháng",
        "omega 3 tim mạch",
        "collagen da",
        "probiotics tiêu hóa",
    ]
    for query in test_queries:
        tokens = tokenize_vi(query)
        scores = bm25.get_scores(tokens)
        # Lấy top 3
        top_idxs = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:3]
        print(f"\nQuery: '{query}'")
        for rank, idx in enumerate(top_idxs, 1):
            doc = docs[idx]
            print(f"  {rank}. [{scores[idx]:.2f}] {doc['name'][:70]}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print("=" * 55)
    print("  BUILD BM25 INDEX")
    print("=" * 55)

    print(f"\n[1/3] Đọc corpus từ {CORPUS_PATH}...")
    with open(CORPUS_PATH, encoding="utf-8") as f:
        corpus = json.load(f)
    print(f"      → {len(corpus)} documents")

    print("\n[2/3] Tokenize & Build BM25...")
    bm25, tokenized_corpus = build_bm25_index(corpus)

    # Thống kê token
    token_counts = [tc["token_count"] for tc in tokenized_corpus]
    print(f"  Token/doc: min={min(token_counts)}, max={max(token_counts)}, avg={sum(token_counts)//len(token_counts)}")

    print("\n[3/3] Lưu index...")
    save_index(bm25, tokenized_corpus, corpus)

    # Smoke test
    smoke_test(bm25, corpus)

    print("\n✅ BM25 Index build hoàn tất!")
    print(f"   {INDEX_PATH}")
    print(f"   {META_PATH}")


if __name__ == "__main__":
    main()