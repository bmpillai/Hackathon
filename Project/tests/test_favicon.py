from fastapi.testclient import TestClient

from backend.main import app


client = TestClient(app)


def test_favicon_endpoint_returns_no_content() -> None:
    response = client.get("/favicon.ico")
    assert response.status_code == 204
