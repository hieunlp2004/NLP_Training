"""
build_corpus.py
---------------
Đọc raw JSON → làm sạch → tạo corpus chuẩn để index và tìm kiếm.

Output:
  data/corpus.json       — danh sách document đã xử lý
  data/corpus_stats.json — thống kê corpus

Chạy:
  python preprocessing/build_corpus.py
"""

import json
import re
import hashlib
from pathlib import Path
from typing import Optional
from datetime import datetime

from clean_text import (
    clean_for_search,
    clean_for_display,
    normalize_price,
    normalize_category,
    normalize_unicode,
    normalize_whitespace,
)


# ---------------------------------------------------------------------------
# Config đường dẫn
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_PATH = BASE_DIR / "data" / "chiaki_products.json"
CORPUS_PATH = BASE_DIR / "data" / "corpus.json"
STATS_PATH = BASE_DIR / "data" / "corpus_stats.json"


# ---------------------------------------------------------------------------
# Xử lý từng sản phẩm
# ---------------------------------------------------------------------------

def make_doc_id(url: str) -> str:
    """Tạo ID ngắn gọn từ URL (hash 8 ký tự)."""
    return hashlib.md5(url.encode()).hexdigest()[:8]


def extract_ingredients(description: str) -> list[str]:
    """
    Trích xuất danh sách thành phần chính từ description.
    Tìm section 'Thành phần chính' hoặc 'Thành phần'.
    """
    ingredients = []
    # Pattern: sau "Thành phần chính" hoặc "Thành phần:" là danh sách
    pattern = r"(?:Thành phần chính|Thành phần)\s*\n((?:.+\n?)+?)(?:\n[A-ZÁÀẢÃẠ]|\Z)"
    # Pattern linh hoạt hơn cho header, hỗ trợ các ký tự bullet point
    pattern = r"(?:Thành phần chính|Thành phần|Thành phần sản phẩm)\s*[:\-]?\s*\n((?:[\+\-\*\•]?\s*.+\n?)+?)(?:\n[A-ZÁÀẢÃẠ]|\Z)"
    match = re.search(pattern, description, re.IGNORECASE)
    if match:
        block = match.group(1)
        # Tách từng dòng thành phần
        lines = [l.strip() for l in block.split("\n") if l.strip()]
        ingredients = [l for l in lines if len(l) > 2]
        lines = [re.sub(r"^[\+\-\*\•]\s*", "", l).strip() for l in block.split("\n") if l.strip()]
        ingredients = [l for l in lines if 2 < len(l) < 100]
    return ingredients[:10]  # giới hạn 10 thành phần


def extract_target_users(description: str) -> str:
    """Trích xuất đối tượng sử dụng từ description."""
    pattern = r"Đối tượng sử dụng\s*\n(.+?)(?:\n[A-ZÁÀẢÃẠ]|\Z)"
    match = re.search(pattern, description, re.IGNORECASE | re.DOTALL)
    if match:
        return normalize_whitespace(match.group(1))
    return ""


def extract_usage(description: str) -> str:
    """Trích xuất hướng dẫn sử dụng từ description."""
    pattern = r"Hướng dẫn sử dụng\s*\n(.+?)(?:\n[A-ZÁÀẢÃẠ]|\Z)"
    match = re.search(pattern, description, re.IGNORECASE | re.DOTALL)
    if match:
        return normalize_whitespace(match.group(1))
    return ""


def process_comments(comments: list[dict]) -> dict:
    """
    Tổng hợp thông tin từ comments:
    - avg_rating, total_reviews
    - Gộp nội dung comment thành text để search
    """
    if not comments:
        return {
            "avg_rating": None,
            "total_reviews": 0,
            "review_text": "",
            "review_text_clean": "",
        }

    ratings = [c.get("rating", 0) for c in comments if c.get("rating")]
    avg_rating = round(sum(ratings) / len(ratings), 1) if ratings else None

    # Gộp tất cả nội dung review (bỏ tên tác giả)
    review_contents = [
        normalize_whitespace(normalize_unicode(c.get("content", "")))
        for c in comments
        if c.get("content")
    ]
    review_text = " | ".join(review_contents)
    review_text_clean = clean_for_search(review_text)

    return {
        "avg_rating": avg_rating,
        "total_reviews": len(comments),
        "review_text": review_text,
        "review_text_clean": review_text_clean,
    }


def process_product(raw: dict, idx: int) -> Optional[dict]:
    """
    Chuyển đổi 1 sản phẩm raw → document chuẩn.
    Trả về None nếu dữ liệu không hợp lệ.
    """
    name = raw.get("name", "").strip()
    url = raw.get("url", "").strip()
    description = raw.get("description", "").strip()
    category_raw = raw.get("category", "").strip()
    price_raw = raw.get("price", "").strip()

    # Validate tối thiểu
    if not name or not url:
        return None

    # --- Parse các trường ---
    doc_id = make_doc_id(url)
    price_int = normalize_price(price_raw)
    category_info = normalize_category(category_raw)
    ingredients = extract_ingredients(description)
    target_users = extract_target_users(description)
    usage = extract_usage(description)
    comments_info = process_comments(raw.get("comments", []))

    # --- Text thuần để hiển thị ---
    name_display = clean_for_display(name)
    description_display = clean_for_display(description)

    # --- Text đã chuẩn hóa để search ---
    name_clean = clean_for_search(name)
    description_clean = clean_for_search(description)
    category_clean = clean_for_search(category_raw)
    ingredients_clean = clean_for_search(" ".join(ingredients))

    # --- Text tổng hợp để index (trường quan trọng nhất) ---
    # Ghép theo độ ưu tiên: name > category > ingredients > description > reviews
    search_text = " ".join(filter(None, [
        name_clean,           # weight cao nhất
        name_clean,           # lặp để tăng trọng số khi BM25
        category_clean,
        ingredients_clean,
        description_clean,
        comments_info["review_text_clean"],
    ]))

    return {
        # --- Định danh ---
        "id": doc_id,
        "idx": idx,
        "url": url,
        "source": raw.get("source", "chiaki.vn"),

        # --- Hiển thị ---
        "name": name_display,
        "price": price_raw,
        "price_int": price_int,
        "category": category_info,
        "description": description_display,
        "description_short": description_display[:300] + "..." if len(description_display) > 300 else description_display,
        "ingredients": ingredients,
        "target_users": target_users,
        "usage": usage,

        # --- Review ---
        "avg_rating": comments_info["avg_rating"],
        "total_reviews": comments_info["total_reviews"],
        "review_text": comments_info["review_text"],

        # --- Search fields ---
        "name_clean": name_clean,
        "category_clean": category_clean,
        "description_clean": description_clean,
        "ingredients_clean": ingredients_clean,
        "search_text": search_text,  # field chính để BM25 và semantic search

        # --- Metadata ---
        "processed_at": datetime.now().isoformat(),
    }


# ---------------------------------------------------------------------------
# Build toàn bộ corpus
# ---------------------------------------------------------------------------

def build_corpus() -> list[dict]:
    print(f"[1/4] Đọc dữ liệu từ {RAW_PATH}...")
    with open(RAW_PATH, encoding="utf-8") as f:
        raw_data = json.load(f)
    print(f"      → {len(raw_data)} sản phẩm raw")

    print("[2/4] Xử lý từng sản phẩm...")
    corpus = []
    skipped = 0
    for idx, raw in enumerate(raw_data):
        doc = process_product(raw, idx)
        if doc is None:
            skipped += 1
            continue
        corpus.append(doc)

    print(f"      → {len(corpus)} sản phẩm hợp lệ, {skipped} bị bỏ qua")

    # Dedup theo URL (dự phòng)
    seen_ids = set()
    deduped = []
    for doc in corpus:
        if doc["id"] not in seen_ids:
            seen_ids.add(doc["id"])
            deduped.append(doc)
    if len(deduped) < len(corpus):
        print(f"      → Loại {len(corpus) - len(deduped)} bản ghi trùng lặp")
    corpus = deduped

    return corpus


def compute_stats(corpus: list[dict]) -> dict:
    """Tính thống kê corpus để kiểm tra chất lượng."""
    prices = [d["price_int"] for d in corpus if d["price_int"]]
    ratings = [d["avg_rating"] for d in corpus if d["avg_rating"]]
    review_counts = [d["total_reviews"] for d in corpus]

    # Phân bố category level 1
    cat_dist = {}
    for d in corpus:
        cat = d["category"]["level1"]
        cat_dist[cat] = cat_dist.get(cat, 0) + 1

    # Độ dài search_text
    text_lens = [len(d["search_text"].split()) for d in corpus]

    return {
        "total_products": len(corpus),
        "price_range": {
            "min": min(prices) if prices else None,
            "max": max(prices) if prices else None,
            "avg": round(sum(prices) / len(prices)) if prices else None,
        },
        "rating_avg": round(sum(ratings) / len(ratings), 2) if ratings else None,
        "reviews_avg": round(sum(review_counts) / len(review_counts), 1),
        "category_distribution": dict(sorted(cat_dist.items(), key=lambda x: -x[1])),
        "search_text_words": {
            "min": min(text_lens),
            "max": max(text_lens),
            "avg": round(sum(text_lens) / len(text_lens)),
        },
        "products_with_ingredients": sum(1 for d in corpus if d["ingredients"]),
        "products_with_reviews": sum(1 for d in corpus if d["total_reviews"] > 0),
        "generated_at": datetime.now().isoformat(),
    }


def save_corpus(corpus: list[dict], stats: dict):
    print(f"[3/4] Lưu corpus → {CORPUS_PATH}...")
    with open(CORPUS_PATH, "w", encoding="utf-8") as f:
        json.dump(corpus, f, ensure_ascii=False, indent=2)

    print(f"[4/4] Lưu stats → {STATS_PATH}...")
    with open(STATS_PATH, "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)


def main():
    print("=" * 50)
    print("  BUILD CORPUS")
    print("=" * 50)

    corpus = build_corpus()
    stats = compute_stats(corpus)
    save_corpus(corpus, stats)

    print()
    print("=== THỐNG KÊ CORPUS ===")
    print(f"  Tổng sản phẩm  : {stats['total_products']}")
    print(f"  Giá (min/max)  : {stats['price_range']['min']:,} – {stats['price_range']['max']:,} VNĐ")
    print(f"  Rating trung bình: {stats['rating_avg']}")
    print(f"  Review trung bình: {stats['reviews_avg']}/sản phẩm")
    print(f"  Có ingredients : {stats['products_with_ingredients']}")
    print(f"  Search text avg: {stats['search_text_words']['avg']} từ/sản phẩm")
    print()
    print("✅ Done!")


if __name__ == "__main__":
    main()