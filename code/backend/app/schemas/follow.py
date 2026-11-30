from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, field_validator


class FollowCreate(BaseModel):
    followed_id: int


class FollowPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    follower_id: int
    followed_id: int
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def timestamp_in_utc(cls, value: datetime) -> datetime:
        return value.astimezone(timezone.utc)
