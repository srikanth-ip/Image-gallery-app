"""
main.py
FastAPI application entry point for Lumina Gallery backend.

Run with:
    uvicorn main:app --reload --port 8000
"""

from datetime import datetime, timezone

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import get_settings
from s3_client import BUCKET
from models.schemas import HealthResponse
from routers import albums, images

# ── App ───────────────────────────────────────────────────────────────────────

settings = get_settings()

app = FastAPI(
    title="Gallery API",
    description="FastAPI backend — all images stored in and served from AWS S3.",
    version="1.0.0",
    docs_url="/docs",        # Swagger UI
    redoc_url="/redoc",      # ReDoc UI
)

# ── CORS ──────────────────────────────────────────────────────────────────────

allowed_origins = [o.strip() for o in settings.allowed_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────

app.include_router(albums.router)
app.include_router(images.router)

# ── Health check ─────────────────────────────────────────────────────────────

@app.get(
    "/api/health",
    response_model=HealthResponse,
    tags=["Health"],
    summary="Server + S3 connectivity check",
)
def health():
    return HealthResponse(
        status="ok",
        bucket=BUCKET,
        region=settings.aws_region,
        prefix=settings.aws_folder_prefix,
        timestamp=datetime.now(timezone.utc),
    )


# ── Dev runner ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=settings.port, reload=True)
