"""
main.py
-------
FastAPI app — entry point chính.

Chạy local:
  uvicorn api.main:app --reload --port 8001

Endpoints:
  GET /health
  GET /search?q=...&top_k=10&category=...&min_price=...&max_price=...&min_rating=...
  GET /products?page=1&page_size=20&category=...
  GET /products/{id}
"""

import sys
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional

# Thêm root vào path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from api.schemas import (
    SearchResponse, SearchResultItem,
    ProductDetail, ProductListResponse, ProductBase,
    HealthResponse, CategorySchema,
)
from api.search_service import search_service


# ---------------------------------------------------------------------------
# Startup / Shutdown
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Warm up search index khi server khởi động."""
    print("[startup] Warming up search index...")
    search_service._ensure_ready()
    print("[startup] Ready!")
    yield
    print("[shutdown] Bye!")


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Drug Search API",
    description="Hệ thống tìm kiếm thực phẩm chức năng / thuốc từ Chiaki.vn",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — cho phép frontend gọi API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _to_category(cat: dict) -> CategorySchema:
    return CategorySchema(
        level1=cat.get("level1", ""),
        level2=cat.get("level2", ""),
        level3=cat.get("level3", ""),
        full=cat.get("full", ""),
    )

def _to_product_base(doc: dict) -> ProductBase:
    return ProductBase(
        id=doc["id"],
        name=doc["name"],
        price=doc["price"],
        price_int=doc.get("price_int"),
        category=_to_category(doc.get("category", {})),
        description_short=doc.get("description_short", ""),
        ingredients=doc.get("ingredients", []),
        avg_rating=doc.get("avg_rating"),
        total_reviews=doc.get("total_reviews", 0),
        url=doc["url"],
    )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/health", response_model=HealthResponse, tags=["System"])
def health():
    """Kiểm tra trạng thái server và index."""
    return search_service.health()


@app.get("/search", response_model=SearchResponse, tags=["Search"])
def search(
    q: str = Query(..., min_length=1, max_length=200, description="Từ khóa tìm kiếm"),
    top_k: int = Query(10, ge=1, le=50, description="Số kết quả trả về (mặc định 10)"),
    category: Optional[str] = Query(None, description="Lọc theo nhóm sản phẩm (ví dụ: Collagen, Vitamin D)"),
    min_price: Optional[int] = Query(None, ge=0, description="Giá tối thiểu (VNĐ)"),
    max_price: Optional[int] = Query(None, ge=0, description="Giá tối đa (VNĐ)"),
    min_rating: Optional[float] = Query(None, ge=0, le=5, description="Điểm đánh giá tối thiểu (0–5)"),
):
    """
    Tìm kiếm sản phẩm theo từ khóa.

    **Ví dụ:**
    - `/search?q=vitamin+c+tăng+đề+kháng`
    - `/search?q=collagen&category=Collagen&max_price=500000`
    - `/search?q=omega+3&top_k=5`
    - `/search?q=canxi&min_price=200000&max_price=800000&min_rating=4.5`
    """
    results, _ = search_service.search(
        query=q,
        mode="auto",
        top_k=top_k,
        filter_category=category,
        filter_min_price=min_price,
        filter_max_price=max_price,
        filter_min_rating=min_rating,
    )

    items = [
        SearchResultItem(
            **_to_product_base(r).model_dump(),
            rank=r.get("rank", i + 1),
        )
        for i, r in enumerate(results)
    ]

    return SearchResponse(
        query=q,
        total=len(items),
        results=items,
    )


@app.get("/products", response_model=ProductListResponse, tags=["Products"])
def list_products(
    page: int = Query(1, ge=1, description="Trang hiện tại"),
    page_size: int = Query(20, ge=1, le=100, description="Số sản phẩm mỗi trang"),
    category: Optional[str] = Query(None, description="Lọc theo category"),
):
    """
    Lấy danh sách tất cả sản phẩm có phân trang.

    **Ví dụ:**
    - `/products?page=1&page_size=20`
    - `/products?category=Collagen&page=1`
    """
    docs, total = search_service.list_products(
        page=page,
        page_size=page_size,
        filter_category=category,
    )
    return ProductListResponse(
        total=total,
        page=page,
        page_size=page_size,
        results=[_to_product_base(d) for d in docs],
    )


@app.get("/products/{product_id}", response_model=ProductDetail, tags=["Products"])
def get_product(product_id: str):
    """
    Lấy chi tiết 1 sản phẩm theo ID.

    ID lấy từ trường `id` trong kết quả search hoặc list.
    """
    doc = search_service.get_by_id(product_id)
    if not doc:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy sản phẩm id={product_id}")

    return ProductDetail(
        **_to_product_base(doc).model_dump(),
        description=doc.get("description", ""),
        source=doc.get("source", ""),
        review_text=doc.get("review_text"),
    )