from fastapi.testclient import TestClient

from app.main import app


def test_health() -> None:
    # Using TestClient as a context manager runs the lifespan, so init_db() executes too.
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}
