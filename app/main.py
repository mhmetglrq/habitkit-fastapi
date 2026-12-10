from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.completions import router as completions_router
from app.api.habits import router as habits_router
from app.api.suggestions import router as suggestion_router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(habits_router, prefix="/api")
app.include_router(completions_router, prefix="/api")
app.include_router(suggestion_router, prefix="/api")
