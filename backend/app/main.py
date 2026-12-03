"""
NutriMind AI - Main FastAPI Application
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import structlog

from app.core.config import settings
from app.api import users, chat, food, meals, dashboard, diet, health

log = structlog.get_logger()

app = FastAPI(
    title="NutriMind AI",
    description="AI-powered Nutrition Agent — Understand Your Food. Improve Your Health.",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------
# Allow any vercel.app subdomain + configured frontend URL + localhost
import re

class RegexCORSMiddleware:
    pass  # handled below via explicit list

ALLOWED_ORIGINS = [
    settings.frontend_url,
    "http://localhost:5173",
    "http://localhost:3000",
    "https://nutrimind-ai.vercel.app",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
app.include_router(users.router, prefix="/api", tags=["users"])
app.include_router(chat.router, prefix="/api", tags=["chat"])
app.include_router(food.router, prefix="/api", tags=["food"])
app.include_router(meals.router, prefix="/api", tags=["meals"])
app.include_router(dashboard.router, prefix="/api", tags=["dashboard"])
app.include_router(diet.router, prefix="/api", tags=["diet"])
app.include_router(health.router, prefix="/api", tags=["health"])


@app.get("/api/health-check")
async def health_check():
    return {"status": "ok", "app": "NutriMind AI", "version": "1.0.0"}


@app.on_event("startup")
async def startup_event():
    log.info("NutriMind AI starting up", env=settings.environment)
