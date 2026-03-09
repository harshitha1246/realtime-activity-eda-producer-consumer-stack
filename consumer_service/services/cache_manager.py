import json
import os

import redis


class CacheManager:
    def __init__(self, redis_client: redis.Redis) -> None:
        self.redis_client = redis_client
        self.max_recent = int(os.getenv("MAX_RECENT_ACTIVITIES", "50"))
        self.ttl_seconds = int(os.getenv("CACHE_TTL_SECONDS", "300"))

    def cache_activity(self, event: dict) -> None:
        user_id = event["user_id"]
        serialized = json.dumps(event)

        user_key = f"user_activities:{user_id}"
        global_key = "recent_activities"

        pipe = self.redis_client.pipeline()
        pipe.lpush(user_key, serialized)
        pipe.ltrim(user_key, 0, self.max_recent - 1)
        pipe.expire(user_key, self.ttl_seconds)

        pipe.lpush(global_key, serialized)
        pipe.ltrim(global_key, 0, self.max_recent - 1)
        pipe.expire(global_key, self.ttl_seconds)
        pipe.execute()
