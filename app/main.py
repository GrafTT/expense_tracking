from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.api import (
    analytics,
    auth,
    categories,
    export,
    groups,
    health,
    notifications,
    recurring,
    transactions,
    users,
    ws,
)

settings = get_settings()

app = FastAPI(title=settings.app_name, version="1.0.0", docs_url="/docs", redoc_url="/redoc")

# CORS middleware for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for module in (
    health,
    auth,
    users,
    categories,
    transactions,
    groups,
    analytics,
    recurring,
    notifications,
    ws,
    export,
):
    app.include_router(module.router, prefix=settings.api_prefix)
