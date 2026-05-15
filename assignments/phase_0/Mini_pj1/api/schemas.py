"""
schemas.py
----------
Pydantic models cho request và response của API.
"""

from typing import Optional
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Nested schemas
# ---------------------------------------------------------------------------

class CategorySchema(BaseModel):
    level1: str = ""
    level2: str = ""
    level3: str = ""
    full: str = ""


class ProductBase(BaseModel):
    id: str
    name: str
    price: str
    price_int: Optional[int] = None
    category: CategorySchema
    description_short: str
    ingredients: list[str] = []
    avg_rating: Optional[float] = None
    total_reviews: int = 0
    url: str


# ---------------------------------------------------------------------------
# Search response
# ---------------------------------------------------------------------------

class SearchResultItem(ProductBase):
    rank: int


class SearchResponse(BaseModel):
    query: str
    total: int
    results: list[SearchResultItem]


# ---------------------------------------------------------------------------
# Product detail response
# ---------------------------------------------------------------------------

class ProductDetail(ProductBase):
    description: str
    source: str
    review_text: Optional[str] = None


# ---------------------------------------------------------------------------
# List response
# ---------------------------------------------------------------------------

class ProductListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    results: list[ProductBase]


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

class HealthResponse(BaseModel):
    status: str
    total_products: int
    indexes_loaded: list[str]