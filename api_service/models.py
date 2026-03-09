from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator


class ActivityEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str = Field(min_length=1, max_length=255)
    activity_type: str = Field(min_length=1, max_length=255)
    timestamp: datetime
    details: dict[str, Any] = Field(default_factory=dict)

    @field_validator("activity_type")
    @classmethod
    def validate_activity_type(cls, value: str) -> str:
        allowed = {
            "login",
            "logout",
            "post_created",
            "comment_added",
            "product_viewed",
            "view_dashboard",
            "create_project",
            "open_page",
            "click_button",
            "purchase",
        }
        if value not in allowed:
            raise ValueError("activity_type is not allowed")
        return value

    @field_validator("timestamp")
    @classmethod
    def normalize_timestamp(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
