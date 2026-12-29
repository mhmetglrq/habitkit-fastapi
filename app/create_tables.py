from sqlalchemy import text

import app.models  # noqa: F401  -> modellerin Base'e kaydolması için şart
from app.core.db import Base, engine

with engine.begin() as connection: 
    connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))

Base.metadata.create_all(bind=engine)
