import os
import time
import uuid

import httpx
import pytest


def _must_run_live() -> bool:
    return os.getenv("RUN_LIVE_INTEGRATION", "0") == "1"


pytestmark = pytest.mark.skipif(
    not _must_run_live(),
    reason="Set RUN_LIVE_INTEGRATION=1 to run live stack integration tests",
)


def _api_base_url() -> str:
    return os.getenv("API_BASE_URL", "http://localhost:8000")


def _poll_user_event_count(client: httpx.Client, user_id: str, event_id: str, timeout_seconds: int = 20) -> int:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        response = client.get(f"/users/{user_id}/activities", params={"limit": 50})
        response.raise_for_status()
        data = response.json()
        matches = [a for a in data["activities"] if a.get("event_id") == event_id]
        if matches:
            return len(matches)
        time.sleep(1)
    return 0


def test_live_event_flow_idempotency_and_queries():
    event_id = str(uuid.uuid4())
    user_id = f"live-user-{uuid.uuid4().hex[:8]}"

    payload = {
        "event_id": event_id,
        "user_id": user_id,
        "activity_type": "live_integration_test",
        "timestamp": "2026-03-09T10:00:00Z",
        "details": {"suite": "integration", "kind": "e2e"},
    }

    with httpx.Client(base_url=_api_base_url(), timeout=10.0) as client:
        invalid = client.post("/activities", json={"user_id": "", "activity_type": "x"})
        assert invalid.status_code == 400

        first = client.post("/activities", json=payload)
        second = client.post("/activities", json=payload)
        assert first.status_code == 202
        assert second.status_code == 202

        count = _poll_user_event_count(client, user_id=user_id, event_id=event_id)
        assert count == 1

        user_response = client.get(f"/users/{user_id}/activities", params={"limit": 1})
        assert user_response.status_code == 200
        user_data = user_response.json()
        assert user_data["count"] == 1
        assert user_data["activities"][0]["event_id"] == event_id

        recent_response = client.get("/activities/recent", params={"limit": 50})
        assert recent_response.status_code == 200
        recent_data = recent_response.json()
        assert any(item.get("event_id") == event_id for item in recent_data["activities"])
