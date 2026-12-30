import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.completions import router as completions_router
from app.api.habits import router as habits_router
from app.api.health import router as health_router
from app.api.suggestions import router as suggestion_router
from app.core.config import Settings, get_settings

# At DEBUG level the SDK logs request bodies, which hold the user's goal and habits.
logging.getLogger("openai").setLevel(logging.INFO)


def create_app(settings: Settings) -> FastAPI:
    is_production = settings.environment == "production"

    app = FastAPI(
        title=settings.app_name,
        docs_url=None if is_production else "/docs",
        redoc_url=None if is_production else "/redoc",
        openapi_url=None if is_production else "/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(suggestion_router, prefix="/api")
    if not is_production:
        # No real authentication yet, every request acts as user 1.
        app.include_router(habits_router, prefix="/api")
        app.include_router(completions_router, prefix="/api")

    return app


app = create_app(get_settings())
