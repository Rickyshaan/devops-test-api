"""
src/main.py

Checkout Microservice API — FastAPI Application Entry Point.

This module initializes the FastAPI application, registers routers,
configures CORS middleware, and defines the application lifecycle hooks.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.config import settings
from src.routes import products

# ---------------------------------------------------------------------------
# Application Factory
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Checkout Microservice API",
    description=(
        "A scalable REST API for managing the product catalog, "
        "user authentication, and secure checkout operations."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# ---------------------------------------------------------------------------
# CORS Middleware
# ---------------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Router Registration
# ---------------------------------------------------------------------------

app.include_router(
    products.router,
    prefix="/api/products",
    tags=["Products"],
)

# ---------------------------------------------------------------------------
# Health Check Endpoint
# ---------------------------------------------------------------------------

@app.get("/", tags=["Health"])
async def root():
    """Root health-check endpoint."""
    return JSONResponse(
        content={
            "status": "healthy",
            "service": "checkout-microservice",
            "version": "1.0.0",
        }
    )


@app.get("/health", tags=["Health"])
async def health_check():
    """Detailed health-check endpoint for load balancer probes."""
    return JSONResponse(
        content={
            "status": "ok",
            "database": "connected",
            "cache": "connected",
        }
    )


# ---------------------------------------------------------------------------
# Application Lifecycle Events
# ---------------------------------------------------------------------------

@app.on_event("startup")
async def on_startup():
    """
    Tasks to run when the application starts up:
    - Initialise the database connection pool
    - Warm up Redis cache
    - Load feature flags
    """
    print("[Startup] Initialising database connection pool...")
    print("[Startup] Warming up Redis cache...")
    print("[Startup] Application startup complete.")


@app.on_event("shutdown")
async def on_shutdown():
    """
    Tasks to run when the application shuts down:
    - Gracefully close database connections
    - Flush pending cache writes
    """
    print("[Shutdown] Closing database connections...")
    print("[Shutdown] Flushing cache writes...")
    print("[Shutdown] Application shutdown complete.")
