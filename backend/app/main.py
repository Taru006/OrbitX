"""
FastAPI Application Entry Point
================================
"""

from __future__ import annotations
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers.api import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup / shutdown events."""
    print("OrbitX Collision Avoidance System starting...")
    yield
    print("OrbitX shutting down.")


app = FastAPI(
    title="OrbitX — Satellite Collision Avoidance System",
    description=(
        "Real-time LEO satellite collision detection using sweep line algorithm, "
        "interval tree, and greedy manoeuvre scheduling."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS — allow frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "OrbitX"}
