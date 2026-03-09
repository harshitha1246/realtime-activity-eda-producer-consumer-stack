import json
import os
from typing import Any

import redis

from api_service.database import get_db_connection


class ActivityService:
    def __init__(self) -> None:
        self.redis_client = redis.Redis(
            host=os.getenv("REDIS_HOST", "redis"),
            port=int(os.getenv("REDIS_PORT", "6379")),
            decode_responses=True,
        )
        self.cache_ttl_seconds = int(os.getenv("CACHE_TTL_SECONDS", "300"))

    def _cache_exists(self, key: str) -> bool:
        return bool(self.redis_client.exists(key))

    def _read_list_cache(self, key: str, limit: int) -> list[dict[str, Any]]:
        values = self.redis_client.lrange(key, 0, limit - 1)
        return [json.loads(item) for item in values]

    def _write_list_cache(self, key: str, events: list[dict[str, Any]]) -> None:
        if not events:
            return
        pipe = self.redis_client.pipeline()
        pipe.delete(key)
        for event in events:
            pipe.rpush(key, json.dumps(event, default=str))
        pipe.expire(key, self.cache_ttl_seconds)
        pipe.execute()

    def _query_user_activities_from_db(self, user_id: str, limit: int) -> list[dict[str, Any]]:
        query = """
            SELECT id, event_id, user_id, activity_type, timestamp, details, created_at
            FROM user_activities
            WHERE user_id = %s
            ORDER BY timestamp DESC
            LIMIT %s
        """
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, (user_id, limit))
                rows = cursor.fetchall()

        for row in rows:
            if isinstance(row.get("details"), str):
                row["details"] = json.loads(row["details"] or "{}")
            elif row.get("details") is None:
                row["details"] = {}
        return rows

    def _query_recent_activities_from_db(self, limit: int) -> list[dict[str, Any]]:
        query = """
            SELECT id, event_id, user_id, activity_type, timestamp, details, created_at
            FROM user_activities
            ORDER BY timestamp DESC
            LIMIT %s
        """
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, (limit,))
                rows = cursor.fetchall()

        for row in rows:
            if isinstance(row.get("details"), str):
                row["details"] = json.loads(row["details"] or "{}")
            elif row.get("details") is None:
                row["details"] = {}
        return rows

    def get_user_activities(self, user_id: str, limit: int) -> dict[str, Any]:
        key = f"user_activities:{user_id}"
        if self._cache_exists(key):
            return {"source": "cache", "activities": self._read_list_cache(key, limit)}

        activities = self._query_user_activities_from_db(user_id, limit)
        self._write_list_cache(key, activities)
        return {"source": "database", "activities": activities}

    def get_recent_activities(self, limit: int) -> dict[str, Any]:
        key = "recent_activities"
        if self._cache_exists(key):
            return {"source": "cache", "activities": self._read_list_cache(key, limit)}

        activities = self._query_recent_activities_from_db(limit)
        self._write_list_cache(key, activities)
        return {"source": "database", "activities": activities}
