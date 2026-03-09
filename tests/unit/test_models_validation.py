from datetime import timezone

import pytest

from api_service.models import ActivityEvent


def test_activity_event_requires_timestamp():
    with pytest.raises(Exception):
        ActivityEvent(user_id="user-1", activity_type="login")


def test_activity_event_normalizes_timestamp_to_utc():
    event = ActivityEvent(
        user_id="user-1",
        activity_type="login",
        timestamp="2026-03-01T10:00:00+05:30",
    )
    assert event.timestamp.tzinfo == timezone.utc
