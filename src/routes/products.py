"""
src/routes/products.py

Product Catalog API Routes.

Provides GET endpoints for retrieving the product catalog,
including listing all products and fetching a single product by ID.
These endpoints are read-only and do not require authentication.
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional

router = APIRouter()

# ---------------------------------------------------------------------------
# Pydantic Schemas
# ---------------------------------------------------------------------------

class ProductSummary(BaseModel):
    id: int
    name: str
    sku: str
    price: float
    category: str
    stock: int
    active: bool


class ProductDetail(ProductSummary):
    description: str
    image_url: Optional[str] = None
    tags: List[str] = []
    rating: float = 0.0
    review_count: int = 0


class PaginatedProductResponse(BaseModel):
    status: str = "success"
    data: List[ProductSummary]
    pagination: dict


# ---------------------------------------------------------------------------
# Fake In-Memory Product Catalog (for demonstration only)
# ---------------------------------------------------------------------------

FAKE_PRODUCT_CATALOG = [
    {
        "id": 1,
        "name": "Wireless Noise-Cancelling Headphones",
        "sku": "WNC-HDPH-001",
        "price": 249.99,
        "category": "Electronics",
        "stock": 85,
        "active": True,
        "description": "Premium wireless headphones with active noise cancellation, 30-hour battery life, and foldable design.",
        "image_url": "https://cdn.example.com/products/WNC-HDPH-001.jpg",
        "tags": ["audio", "wireless", "noise-cancelling", "premium"],
        "rating": 4.7,
        "review_count": 1243,
    },
    {
        "id": 2,
        "name": "Mechanical Gaming Keyboard",
        "sku": "MCH-KBD-002",
        "price": 149.95,
        "category": "Peripherals",
        "stock": 52,
        "active": True,
        "description": "Full-size mechanical keyboard with Cherry MX Red switches, RGB backlighting, and aluminium top plate.",
        "image_url": "https://cdn.example.com/products/MCH-KBD-002.jpg",
        "tags": ["gaming", "keyboard", "mechanical", "rgb"],
        "rating": 4.5,
        "review_count": 876,
    },
    {
        "id": 3,
        "name": "4K USB-C Monitor 27\"",
        "sku": "4K-MON-027",
        "price": 599.00,
        "category": "Monitors",
        "stock": 18,
        "active": True,
        "description": "27-inch 4K IPS display with USB-C connectivity, 60Hz refresh rate, and 99% sRGB colour accuracy.",
        "image_url": "https://cdn.example.com/products/4K-MON-027.jpg",
        "tags": ["4k", "monitor", "usb-c", "ips"],
        "rating": 4.8,
        "review_count": 432,
    },
    {
        "id": 4,
        "name": "Ergonomic Office Chair",
        "sku": "ERG-CHR-004",
        "price": 399.00,
        "category": "Furniture",
        "stock": 30,
        "active": True,
        "description": "Fully adjustable ergonomic chair with lumbar support, breathable mesh back, and 5-year warranty.",
        "image_url": "https://cdn.example.com/products/ERG-CHR-004.jpg",
        "tags": ["ergonomic", "chair", "office", "comfort"],
        "rating": 4.6,
        "review_count": 654,
    },
    {
        "id": 5,
        "name": "Portable SSD 1TB",
        "sku": "SSD-PORT-1TB",
        "price": 99.99,
        "category": "Storage",
        "stock": 120,
        "active": True,
        "description": "Ultra-fast portable SSD with 1050MB/s read speed, USB 3.2 Gen 2 interface, and shock-resistant casing.",
        "image_url": "https://cdn.example.com/products/SSD-PORT-1TB.jpg",
        "tags": ["ssd", "portable", "storage", "usb"],
        "rating": 4.9,
        "review_count": 2109,
    },
]


# ---------------------------------------------------------------------------
# Route 1: GET /api/products — Retrieve Full Product Catalog
# ---------------------------------------------------------------------------

@router.get("/", response_model=PaginatedProductResponse, summary="List all products")
async def get_product_catalog(
    page: int = Query(default=1, ge=1, description="Page number (1-indexed)"),
    per_page: int = Query(default=20, ge=1, le=100, description="Items per page"),
    category: Optional[str] = Query(default=None, description="Filter by category"),
    active_only: bool = Query(default=True, description="Return only active products"),
):
    """
    Retrieve a paginated list of all products in the catalog.

    Supports optional filtering by:
    - **category**: Filter results to a specific product category.
    - **active_only**: When `true`, returns only products with `active=true`.

    Returns a paginated JSON response with product summaries.
    """
    filtered = FAKE_PRODUCT_CATALOG

    if active_only:
        filtered = [p for p in filtered if p["active"]]

    if category:
        filtered = [p for p in filtered if p["category"].lower() == category.lower()]

    total = len(filtered)
    start = (page - 1) * per_page
    end = start + per_page
    paginated = filtered[start:end]

    return {
        "status": "success",
        "data": paginated,
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": -(-total // per_page),  # ceil division
        },
    }


# ---------------------------------------------------------------------------
# Route 2: GET /api/products/{product_id} — Retrieve Single Product
# ---------------------------------------------------------------------------

@router.get("/{product_id}", response_model=ProductDetail, summary="Get a product by ID")
async def get_product_by_id(product_id: int):
    """
    Retrieve the full details of a single product by its unique ID.

    Returns the complete product record including description, image URL,
    tags, rating, and review count.

    Raises a **404 Not Found** error if the product does not exist.
    """
    product = next(
        (p for p in FAKE_PRODUCT_CATALOG if p["id"] == product_id),
        None,
    )

    if product is None:
        raise HTTPException(
            status_code=404,
            detail={
                "status": "error",
                "code": 404,
                "message": f"Product with ID {product_id} was not found.",
            },
        )

    return product
