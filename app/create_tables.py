import app.models  # noqa: F401  -> modellerin Base'e kaydolması için şart
from app.core.db import Base, engine

Base.metadata.create_all(bind=engine)
