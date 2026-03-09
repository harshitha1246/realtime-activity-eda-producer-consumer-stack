import json

import pymysql

from consumer_service.services.event_processor import EventProcessor


class FakeCursor:
    def __init__(self, duplicate=False):
        self.duplicate = duplicate
        self.calls = 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, query, params):
        self.calls += 1
        if self.duplicate and self.calls == 1:
            raise pymysql.err.IntegrityError(1062, "Duplicate entry")


class FakeDB:
    def __init__(self, duplicate=False):
        self.duplicate = duplicate
        self.committed = False
        self.rolled_back = False

    def cursor(self):
        return FakeCursor(duplicate=self.duplicate)

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True


class FakePipeline:
    def lpush(self, *args, **kwargs):
        return self

    def ltrim(self, *args, **kwargs):
        return self

    def expire(self, *args, **kwargs):
        return self

    def execute(self):
        return None


class FakeRedis:
    def ping(self):
        return True

    def pipeline(self):
        return FakePipeline()


def test_process_event_inserts_and_caches(monkeypatch):
    fake_db = FakeDB(duplicate=False)
    fake_redis = FakeRedis()

    monkeypatch.setattr(EventProcessor, "_connect_db", lambda self: fake_db)
    monkeypatch.setattr(EventProcessor, "_connect_redis", lambda self: fake_redis)

    processor = EventProcessor()
    ok = processor.process_event(
        json.dumps(
            {
                "event_id": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
                "user_id": "user-1",
                "activity_type": "login",
                "timestamp": "2026-03-01T10:00:00Z",
                "details": {"ip": "10.0.0.1"},
            }
        ).encode("utf-8")
    )

    assert ok is True
    assert fake_db.committed is True
    assert fake_db.rolled_back is False


def test_process_event_duplicate_is_idempotent(monkeypatch):
    fake_db = FakeDB(duplicate=True)
    fake_redis = FakeRedis()

    monkeypatch.setattr(EventProcessor, "_connect_db", lambda self: fake_db)
    monkeypatch.setattr(EventProcessor, "_connect_redis", lambda self: fake_redis)

    processor = EventProcessor()
    ok = processor.process_event(
        json.dumps(
            {
                "event_id": "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
                "user_id": "user-1",
                "activity_type": "login",
                "timestamp": "2026-03-01T10:00:00Z",
                "details": {},
            }
        ).encode("utf-8")
    )

    assert ok is False
    assert fake_db.rolled_back is True
