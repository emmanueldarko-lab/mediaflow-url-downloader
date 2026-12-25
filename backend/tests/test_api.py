from fastapi.testclient import TestClient
from app.main import app
client = TestClient(app)
def test_health(): assert client.get("/health").json()["status"] == "ok"
def test_validate_youtube():
    r = client.post("/api/videos/validate", json={"url":"https://youtu.be/abc123"})
    assert r.status_code == 200 and r.json()["platform"] == "youtube"
def test_reject_unsupported_domain():
    r = client.post("/api/videos/validate", json={"url":"https://example.com"})
    assert r.status_code == 422
