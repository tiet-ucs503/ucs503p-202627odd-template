from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, field_validator

from app.schemas.user import UserMinimal


class NotificationPost(BaseModel):
    id: int
    content_preview: str
    image_url: str | None = None


class NotificationPublic(BaseModel):
    id: int
    type: Literal["follow", "like", "comment"]
    actor: UserMinimal
    post: NotificationPost | None = None
    comment_id: int | None = None
    is_read: bool
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def timestamp_in_utc(cls, value: datetime) -> datetime:
        return value.astimezone(timezone.utc)


class NotificationList(BaseModel):
    items: list[NotificationPublic]
    total: int
    unread_count: int


class UnreadCount(BaseModel):
    unread_count: int


class ReadAllResponse(BaseModel):
    updated: int
