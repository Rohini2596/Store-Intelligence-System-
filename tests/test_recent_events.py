from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_recent_events_empty():
    response = client.get("/stores/ST1008/events/recent")

    assert response.status_code == 200

    body = response.json()

    assert body["store_id"] == "ST1008"
    assert "events" in body
    assert isinstance(body["events"], list)