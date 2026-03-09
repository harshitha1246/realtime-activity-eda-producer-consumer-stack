import json

from api_service.services.activity_service import ActivityService


class FakePipeline:
    def __init__(self, store):
        self.store = store
        self.current_key = None

    def delete(self, key):
        self.store[key] = []
        self.current_key = key
        return self

    def rpush(self, key, value):
        self.store.setdefault(key, []).append(value)
        return self

    def expire(self, key, ttl):
        return self

    def execute(self):
        return None


class FakeRedis:
    def __init__(self):
        self.store = {}

    def exists(self, key):
        return 1 if key in self.store else 0

    def lrange(self, key, start, end):
        values = self.store.get(key, [])
        if end == -1:
            return values[start:]
        return values[start : end + 1]

    def pipeline(self):
        return FakePipeline(self.store)


def test_user_activities_cache_aside_on_miss(monkeypatch):
    service = ActivityService()
    fake_redis = FakeRedis()
    monkeypatch.setattr(service, "redis_client", fake_redis)

    expected = [
        {
            "event_id": "1",
            "user_id": "u1",
            "activity_type": "login",
            "timestamp": "2026-03-01 10:00:00",
            "details": {"ip": "x"},
        }
    ]
    monkeypatch.setattr(service, "_query_user_activities_from_db", lambda user_id, limit: expected)

    result_first = service.get_user_activities("u1", 10)
    result_second = service.get_user_activities("u1", 10)

    assert result_first["source"] == "database"
    assert result_second["source"] == "cache"
    assert json.loads(fake_redis.store["user_activities:u1"][0])["event_id"] == "1"
