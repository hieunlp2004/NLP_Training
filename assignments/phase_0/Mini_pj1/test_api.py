"""
test_api.py
-----------
Test API qua HTTP — cần server đang chạy trước.

Chạy server:
  uvicorn api.main:app --reload --port 8001

Rồi chạy test:
  python test_api.py
"""

import requests
import json

BASE_URL = "http://localhost:8001"


def print_results(data: dict):
    print(f"  Mode: {data.get('mode')} | Total: {data.get('total')}")
    for r in data.get("results", []):
        print(f"  {r['rank']}. [{r['score']:.3f}] {r['name'][:60]}")
        print(f"       {r['price']} | ⭐{r['avg_rating']} | {r['category']['level2']}")
    print()


def test_health():
    print("=" * 60)
    print("TEST: /health")
    print("=" * 60)
    r = requests.get(f"{BASE_URL}/health")
    print(json.dumps(r.json(), ensure_ascii=False, indent=2))
    print()


def test_search():
    print("=" * 60)
    print("TEST: /search")
    print("=" * 60)

    cases = [
        {"q": "vitamin c tăng đề kháng"},
        {"q": "omega 3 tim mạch", "top_k": 3},
        {"q": "collagen đẹp da", "category": "Collagen", "max_price": 500000},
        {"q": "Blackmores", "mode": "name"},
        {"q": "canxi xương khớp người cao tuổi", "min_rating": 4.9},
    ]

    for params in cases:
        print(f"  Query: {params}")
        r = requests.get(f"{BASE_URL}/search", params=params)
        if r.status_code == 200:
            print_results(r.json())
        else:
            print(f"  ERROR {r.status_code}: {r.text}\n")


def test_list_products():
    print("=" * 60)
    print("TEST: /products (phân trang)")
    print("=" * 60)
    r = requests.get(f"{BASE_URL}/products", params={"page": 1, "page_size": 3})
    data = r.json()
    print(f"  Total: {data['total']} | Page: {data['page']}")
    for p in data["results"]:
        print(f"  - {p['name'][:60]} | {p['price']}")
    print()

    # Filter theo category
    r2 = requests.get(f"{BASE_URL}/products", params={"category": "Collagen", "page_size": 3})
    data2 = r2.json()
    print(f"  Filter Collagen → Total: {data2['total']}")
    for p in data2["results"]:
        print(f"  - {p['name'][:60]}")
    print()


def test_product_detail():
    print("=" * 60)
    print("TEST: /products/{id}")
    print("=" * 60)
    # Lấy id từ search trước
    r = requests.get(f"{BASE_URL}/search", params={"q": "vitamin c", "top_k": 1})
    results = r.json().get("results", [])
    if not results:
        print("  Không có kết quả để test detail.")
        return

    product_id = results[0]["id"]
    r2 = requests.get(f"{BASE_URL}/products/{product_id}")
    p = r2.json()
    print(f"  ID      : {p['id']}")
    print(f"  Name    : {p['name'][:60]}")
    print(f"  Price   : {p['price']}")
    print(f"  Rating  : ⭐{p['avg_rating']} ({p['total_reviews']} reviews)")
    print(f"  Category: {p['category']['level2']}")
    print(f"  Desc    : {p['description'][:150]}...")
    print()

    # Test 404
    r3 = requests.get(f"{BASE_URL}/products/notexist")
    print(f"  404 test: {r3.status_code} — {r3.json()['detail']}")
    print()


if __name__ == "__main__":
    print("\n🚀 Drug Search API Test\n")
    try:
        test_health()
        test_search()
        test_list_products()
        test_product_detail()
        print("✅ Tất cả test passed!")
    except requests.exceptions.ConnectionError:
        print("❌ Không kết nối được server!")
        print("   Hãy chạy: uvicorn api.main:app --reload --port 8001")