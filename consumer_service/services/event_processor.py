import json
import os
from datetime import datetime, timezone

import pymysql
import redis

from consumer_service.services.cache_manager import CacheManager
from consumer_service.services.retry import retry


def _required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


class EventProcessor:
    def __init__(self) -> None:
        self.db = retry(self._connect_db)
        self.redis_client = retry(self._connect_redis)
        self.cache_manager = CacheManager(self.redis_client)

    def _connect_db(self):
        return pymysql.connect(
            host=_required_env("MYSQL_HOST"),
            port=int(_required_env("MYSQL_PORT")),
            user=_required_env("MYSQL_USER"),
            password=_required_env("MYSQL_PASSWORD"),
            database=_required_env("MYSQL_DATABASE"),
            autocommit=False,
        )

    def _connect_redis(self):
        client = redis.Redis(
            host=_required_env("REDIS_HOST"),
            port=int(_required_env("REDIS_PORT")),
            decode_responses=True,
        )
        client.ping()
        return client

    def _normalize_event(self, event: dict) -> dict:
        if "event_id" not in event:
            raise ValueError("event_id is required")
        if "timestamp" not in event:
            raise ValueError("timestamp is required")

        if isinstance(event.get("details"), str):
            try:
                event["details"] = json.loads(event["details"])
            except json.JSONDecodeError:
                event["details"] = {"raw": event["details"]}

        if event.get("details") is None:
            event["details"] = {}

        timestamp = event["timestamp"]
        if isinstance(timestamp, str):
            # Support both Z and offset timestamps.
            timestamp = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)

        event["timestamp"] = timestamp.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        return event

    def process_event(self, raw_message: bytes) -> bool:
        event = self._normalize_event(json.loads(raw_message))

        insert_event_sql = """
            INSERT INTO processed_events (event_id)
            VALUES (%s)
        """
        insert_activity_sql = """
            INSERT INTO user_activities (id, event_id, user_id, activity_type, timestamp, details)
            VALUES (UUID(), %s, %s, %s, %s, %s)
        """

        with self.db.cursor() as cursor:
            try:
                cursor.execute(insert_event_sql, (event["event_id"],))
                cursor.execute(
                    insert_activity_sql,
                    (
                        event["event_id"],
                        event["user_id"],
                        event["activity_type"],
                        event["timestamp"],
                        json.dumps(event["details"]),
                    ),
                )
                self.db.commit()
            except pymysql.err.IntegrityError:
                self.db.rollback()
                return False
            except Exception:
                self.db.rollback()
                raise

        self.cache_manager.cache_activity(event)
        return True
