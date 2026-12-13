from fastapi import FastAPI

from app.core.config import get_settings
from app.routers import analytics, auth, categories, groups, health, transactions, users, recurring, notifications, ws

settings = get_settings()

app = FastAPI(title=settings.app_name, version="1.0.0", docs_url="/docs", redoc_url="/redoc")

for module in (health, auth, users, categories, transactions, groups, analytics, recurring, notifications, ws):
    app.include_router(module.router, prefix=settings.api_prefix)
