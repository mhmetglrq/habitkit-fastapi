import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.exc import OperationalError

from app.core.config import Settings
from app.core.db import get_db
from app.main import create_app


def make_app(environment: str):
    return create_app(Settings.model_validate({"database_url": "x", "environment": environment}))


def test_production_only_serves_suggestions_and_health():
    client = TestClient(make_app("production"))

    for path in ["/docs", "/redoc", "/openapi.json", "/api/habits/", "/api/habits/1"]:
        assert client.get(path).status_code == 404, path
    # 422, not 404: the route exists
    assert client.post("/api/suggestions", json={"count": 0}).status_code == 422


def test_development_serves_everything():
    client = TestClient(make_app("development"))

    assert client.get("/docs").status_code == 200
    paths = client.get("/openapi.json").json()["paths"]
    assert {"/health", "/api/suggestions", "/api/habits/"} <= set(paths)
    assert any("completions" in path for path in paths)


def test_production_has_no_completion_routes():
    paths = make_app("production").openapi()["paths"]
    assert set(paths) == {"/health", "/api/suggestions"}


def test_unknown_environment_is_rejected():
    with pytest.raises(ValidationError):
        make_app("prod")


def test_total_timeout_cannot_exceed_45_seconds():
    with pytest.raises(ValidationError):
        Settings.model_validate({"database_url": "x", "llm_total_timeout": 46})


class FakeSession:
    def __init__(self, error: Exception | None = None):
        self.error = error

    def execute(self, _):
        if self.error:
            raise self.error


@pytest.mark.parametrize(
    ("error", "status_code", "value"),
    [
        (None, 200, "ok"),
        (OperationalError("SELECT 1", {}, Exception("host secret")), 503, "error"),
    ],
)
def test_health(error, status_code, value):
    app = make_app("production")
    app.dependency_overrides[get_db] = lambda: FakeSession(error)

    response = TestClient(app).get("/health")

    assert response.status_code == status_code
    assert response.json() == {"status": value, "database": value}
