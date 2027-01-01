from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_github_pages_origin_can_preflight_hybrid_chat():
    response = client.options(
        "/api/chat",
        headers={
            "Origin": "https://ggntanishgupta-ai.github.io",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-nexus-key",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "https://ggntanishgupta-ai.github.io"
