import os

# Set before app modules are imported: tests must never reach the real database or OpenAI.
os.environ["DATABASE_URL"] = "postgresql+psycopg://test:test@127.0.0.1:1/test"
os.environ["OPENAI_API_KEY"] = "test"
os.environ["LLM_BASE_URL"] = "http://127.0.0.1:1/v1"
os.environ["ENVIRONMENT"] = "development"
os.environ["QUOTA_SECRET"] = "test-secret-that-is-32-chars-long"
