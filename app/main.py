from fastapi import FastAPI

from app.api.completions import router as completions_router
from app.api.habits import router as habits_router

app = FastAPI()

app.include_router(habits_router, prefix="/api")

app.include_router(completions_router, prefix="/api")
