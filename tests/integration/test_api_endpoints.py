from fastapi.testclient import TestClient

from api_service.main import app
from api_service import routes


class FakePublisher:
    def __init__(self):
        self.published = []

    def publish_event(self, event):
        self.published.append(event)


class FakeActivityService:
    def get_user_activities(self, user_id: str, limit: int):
        return {
            "source": "cache",
            "activities": [
                {
                    "event_id": "1",
                    "user_id": user_id,
                    "activity_type": "login",
                    "timestamp": "2026-03-01 10:00:00",
                    "details": {},
                }
            ][:limit],
        }

    def get_recent_activities(self, limit: int):
        return {
            "source": "database",
            "activities": [
                {
                    "event_id": "2",
                    "user_id": "user-2",
                    "activity_type": "logout",
                    "timestamp": "2026-03-01 10:10:00",
                    "details": {},
                }
            ][:limit],
        }


def test_post_activities_returns_202(monkeypatch):
    fake_publisher = FakePublisher()
    monkeypatch.setattr(routes, "publisher", fake_publisher)

    client = TestClient(app)
    response = client.post(
        "/activities",
        json={
            "user_id": "user-1",
            "activity_type": "login",
            "timestamp": "2026-03-01T10:00:00Z",
            "details": {"ip": "10.0.0.1"},
        },
    )

    assert response.status_code == 202
    assert response.json()["status"] == "accepted"
    assert len(fake_publisher.published) == 1


def test_get_user_activities(monkeypatch):
    monkeypatch.setattr(routes, "activity_service", FakeActivityService())
    client = TestClient(app)

    response = client.get("/users/user-1/activities?limit=1")

    assert response.status_code == 200
    data = response.json()
    assert data["source"] == "cache"
    assert data["count"] == 1


def test_get_recent_activities(monkeypatch):
    monkeypatch.setattr(routes, "activity_service", FakeActivityService())
    client = TestClient(app)

    response = client.get("/activities/recent?limit=1")

    assert response.status_code == 200
    data = response.json()
    assert data["source"] == "database"
    assert data["count"] == 1
