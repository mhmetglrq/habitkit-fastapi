from fastapi import FastAPI

from app.api.habits import router as habits_router

app = FastAPI()

app.include_router(habits_router, prefix="/api")
