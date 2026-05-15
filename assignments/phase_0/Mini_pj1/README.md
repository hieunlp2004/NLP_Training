# 🔍 Drug Search System

Hệ thống tìm kiếm thực phẩm chức năng / thuốc crawl từ [Chiaki.vn](https://chiaki.vn), hỗ trợ tìm kiếm theo keyword (BM25) và ngữ nghĩa (Semantic Search).

---

## 📦 Tính năng

- **Crawl tự động** dữ liệu sản phẩm từ Chiaki.vn (tên, mô tả, bình luận, giá, category)
- **Tìm kiếm BM25** — keyword search nhanh, hiểu tiếng Việt
- **Tìm kiếm Semantic** — hiểu ngữ nghĩa, đồng nghĩa (magie ↔ magnesium)
- **Hybrid Search** — kết hợp BM25 + Semantic qua RRF Fusion
- **Filter** theo category, giá, rating
- **REST API** với FastAPI, có Swagger UI
- **Docker** — đóng gói và chạy 1 lệnh

---

## 📊 Dữ liệu

| Thông tin | Giá trị |
|---|---|
| Tổng sản phẩm | 400 |
| Nguồn | chiaki.vn |
| Giá | 35.000đ – 3.699.000đ |
| Rating trung bình | 4.98 ⭐ |
| Sản phẩm có review | 381 / 400 |

---

## 🗂️ Cấu trúc project

```
PHASE_0/
├── crwal.py                        # Crawl dữ liệu từ Chiaki.vn
│
├── preprocessing/
│   ├── clean_text.py               # Chuẩn hóa text tiếng Việt
│   └── build_corpus.py             # Tạo corpus từ raw JSON
│
├── indexing/
│   ├── build_bm25_index.py         # Build BM25 index
│   └── build_vector_index.py       # Build FAISS vector index (Semantic)
│
├── search/
│   ├── name_search.py              # Tìm kiếm theo tên (exact/fuzzy)
│   ├── bm25_search.py              # Keyword search
│   ├── semantic_search.py          # Semantic search
│   └── hybrid_search.py            # Hybrid = BM25 + Semantic (RRF)
│
├── api/
│   ├── main.py                     # FastAPI app, định nghĩa endpoints
│   ├── schemas.py                  # Pydantic request/response schemas
│   └── search_service.py           # Wrapper gộp các search module
│
├── data/
│   ├── chiaki_products.json        # Raw data sau crawl
│   ├── corpus.json                 # Corpus đã xử lý
│   ├── bm25_index.pkl              # BM25 index (tự sinh)
│   └── vector_index.faiss          # Vector index (tự sinh, nếu build)
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── test_api.py                     # Test API qua HTTP
```

---

## ⚙️ Cài đặt

### Yêu cầu
- Python 3.10+
- pip

### Cài thư viện

```bash
pip install -r requirements.txt
```

---

## 🚀 Chạy hệ thống

### Bước 1 — Crawl dữ liệu

```bash
python crwal.py
# Output: data/chiaki_products.json
```

### Bước 2 — Preprocessing

```bash
python preprocessing/build_corpus.py
# Output: data/corpus.json, data/corpus_stats.json
```

### Bước 3 — Build BM25 Index

```bash
python indexing/build_bm25_index.py
# Output: data/bm25_index.pkl, data/bm25_meta.json
```

### Bước 4 — Build Vector Index *(tuỳ chọn — cần ~10 phút lần đầu)*

```bash
python indexing/build_vector_index.py
# Output: data/vector_index.faiss, data/embeddings.npy
# Model mặc định: paraphrase-multilingual-MiniLM-L12-v2 (~120MB)
```

> Nếu bỏ qua bước này, hệ thống tự fallback về BM25.

### Bước 5 — Chạy API

```bash
uvicorn api.main:app --reload --port 8001
```

Truy cập Swagger UI: [http://localhost:8001/docs](http://localhost:8001/docs)

---

## 🐳 Chạy bằng Docker

```bash
# Build và chạy
docker-compose up --build

# Chạy nền
docker-compose up -d --build
```

> **Lưu ý:** Cần có `data/bm25_index.pkl` và `data/bm25_meta.json` trước khi build Docker (chạy Bước 2–3 ở trên).

---

## 🔌 API Endpoints

Base URL: `http://localhost:8001`

### `GET /health`
Kiểm tra trạng thái server.

```bash
curl http://localhost:8001/health
```

```json
{
  "status": "ok",
  "total_products": 400,
  "indexes_loaded": ["bm25_index.pkl", "bm25_meta.json", "corpus.json"]
}
```

---

### `GET /search`
Tìm kiếm sản phẩm theo từ khóa.

| Param | Bắt buộc | Mô tả |
|---|---|---|
| `q` | ✅ | Từ khóa tìm kiếm |
| `top_k` | ❌ | Số kết quả trả về (mặc định: 10, tối đa: 50) |
| `category` | ❌ | Lọc theo nhóm sản phẩm |
| `min_price` | ❌ | Giá tối thiểu (VNĐ) |
| `max_price` | ❌ | Giá tối đa (VNĐ) |
| `min_rating` | ❌ | Điểm đánh giá tối thiểu (0–5) |

**Ví dụ:**

```bash
# Tìm cơ bản
curl "http://localhost:8001/search?q=vitamin+c+tăng+đề+kháng"

# Tìm + filter giá + rating
curl "http://localhost:8001/search?q=collagen&max_price=500000&min_rating=4.5"

# Tìm trong nhóm sản phẩm cụ thể
curl "http://localhost:8001/search?q=omega+3&category=Hỗ+trợ+tim+mạch&top_k=5"
```

**Response:**

```json
{
  "query": "vitamin c tăng đề kháng",
  "total": 10,
  "results": [
    {
      "id": "2f487c59",
      "rank": 1,
      "name": "Viên uống Vitamin C Nhật Bản DHC Hỗ Trợ Sáng Da Tăng Đề Kháng",
      "price": "120.000đ",
      "price_int": 120000,
      "category": {
        "level1": "Thực phẩm chức năng",
        "level2": "Vitamin Tổng Hợp Và Khoáng Chất",
        "level3": "Vitamin C",
        "full": "Thực phẩm chức năng > Vitamin Tổng Hợp Và Khoáng Chất > Vitamin C"
      },
      "description_short": "Viên uống DHC Vitamin C bổ sung 1000mg...",
      "ingredients": ["Vitamin C 1000mg"],
      "avg_rating": 5.0,
      "total_reviews": 10,
      "url": "https://chiaki.vn/..."
    }
  ]
}
```

---

### `GET /products`
Lấy danh sách sản phẩm có phân trang.

```bash
curl "http://localhost:8001/products?page=1&page_size=20"
curl "http://localhost:8001/products?category=Collagen&page=1"
```

---

### `GET /products/{id}`
Lấy chi tiết 1 sản phẩm (có đầy đủ mô tả + review).

```bash
curl "http://localhost:8001/products/2f487c59"
```

---

## 🧪 Test

```bash
# Cần server đang chạy
python test_api.py
```

---

## 📝 Ghi chú

- Các file index (`*.pkl`, `*.faiss`, `embeddings.npy`) **không nên push lên git** vì nặng — tự build lại từ data.
- Thêm vào `.gitignore`:
  ```
  data/bm25_index.pkl
  data/bm25_meta.json
  data/embeddings.npy
  data/vector_index.faiss
  data/corpus.json
  __pycache__/
  venv/
  ```
