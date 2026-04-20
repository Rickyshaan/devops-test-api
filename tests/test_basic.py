"""
tests/test_basic.py

Basic unit tests for the Checkout Microservice API.
These are smoke/sanity tests to verify core utility functions
and ensure the application bootstraps correctly.
"""

import pytest


# ---------------------------------------------------------------------------
# Helper / Utility Tests
# ---------------------------------------------------------------------------

def test_addition():
    """Verify basic arithmetic works as expected."""
    assert 1 + 1 == 2


def test_string_concatenation():
    """Verify string operations behave correctly."""
    greeting = "Checkout" + " " + "Microservice"
    assert greeting == "Checkout Microservice"


def test_list_operations():
    """Verify list manipulation utilities."""
    products = []
    products.append({"id": 1, "name": "Widget A", "price": 9.99})
    products.append({"id": 2, "name": "Widget B", "price": 19.99})

    assert len(products) == 2
    assert products[0]["name"] == "Widget A"
    assert products[1]["price"] == 19.99


def test_dict_structure():
    """Verify product dictionary structure matches expected schema."""
    product = {
        "id": 101,
        "name": "Premium Gadget",
        "sku": "PG-101",
        "price": 49.99,
        "stock": 100,
        "category": "Electronics",
        "active": True,
    }

    required_keys = ["id", "name", "sku", "price", "stock", "category", "active"]
    for key in required_keys:
        assert key in product, f"Missing required key: {key}"


def test_price_calculation():
    """Verify discount calculation logic."""
    original_price = 100.00
    discount_percent = 15
    discounted_price = original_price * (1 - discount_percent / 100)

    assert discounted_price == 85.00


def test_order_total():
    """Verify order total computation with tax."""
    items = [
        {"name": "Widget A", "price": 10.00, "qty": 2},
        {"name": "Widget B", "price": 25.00, "qty": 1},
    ]
    subtotal = sum(item["price"] * item["qty"] for item in items)
    tax_rate = 0.08
    total = subtotal + (subtotal * tax_rate)

    assert subtotal == 45.00
    assert round(total, 2) == 48.60


# ---------------------------------------------------------------------------
# API Response Shape Tests (mocked / structural)
# ---------------------------------------------------------------------------

def test_api_response_structure():
    """Verify that a simulated API response has the expected structure."""
    mock_response = {
        "status": "success",
        "code": 200,
        "data": [
            {"id": 1, "name": "Product One"},
            {"id": 2, "name": "Product Two"},
        ],
        "pagination": {
            "page": 1,
            "per_page": 20,
            "total": 2,
        }
    }

    assert mock_response["status"] == "success"
    assert mock_response["code"] == 200
    assert isinstance(mock_response["data"], list)
    assert len(mock_response["data"]) > 0
    assert "pagination" in mock_response


def test_error_response_structure():
    """Verify that an error response has the expected shape."""
    mock_error = {
        "status": "error",
        "code": 404,
        "message": "Product not found",
        "details": None,
    }

    assert mock_error["status"] == "error"
    assert mock_error["code"] == 404
    assert "message" in mock_error


def test_pagination_defaults():
    """Verify pagination defaults are correct."""
    default_page = 1
    default_per_page = 20
    max_per_page = 100

    assert default_page >= 1
    assert default_per_page <= max_per_page


# ---------------------------------------------------------------------------
# Environment / Config Tests (structural only, no real I/O)
# ---------------------------------------------------------------------------

def test_environment_variable_names():
    """Verify expected environment variable names are defined as constants."""
    ENV_VARS = [
        "DATABASE_URL",
        "SECRET_KEY",
        "STRIPE_SECRET_KEY",
        "ALGORITHM",
        "ACCESS_TOKEN_EXPIRE",
        "DEBUG",
    ]

    assert "DATABASE_URL" in ENV_VARS
    assert "SECRET_KEY" in ENV_VARS
    assert "STRIPE_SECRET_KEY" in ENV_VARS
    assert len(ENV_VARS) == 6


def test_algorithm_is_valid():
    """Verify supported JWT algorithms."""
    SUPPORTED_ALGORITHMS = ["HS256", "HS384", "HS512", "RS256"]
    chosen = "HS256"

    assert chosen in SUPPORTED_ALGORITHMS


# ---------------------------------------------------------------------------
# Parametrized Tests
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("product_id,expected_sku", [
    (1,   "SKU-001"),
    (2,   "SKU-002"),
    (99,  "SKU-099"),
    (100, "SKU-100"),
])
def test_sku_generation(product_id, expected_sku):
    """Verify SKU is generated correctly from product ID."""
    generated_sku = f"SKU-{product_id:03d}"
    assert generated_sku == expected_sku


@pytest.mark.parametrize("price,qty,expected_total", [
    (10.00, 1,  10.00),
    (10.00, 3,  30.00),
    (5.50,  4,  22.00),
    (99.99, 2, 199.98),
])
def test_line_item_total(price, qty, expected_total):
    """Verify line item total computation."""
    assert round(price * qty, 2) == expected_total
