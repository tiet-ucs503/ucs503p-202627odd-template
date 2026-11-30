from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.destination import DestinationMinimal
from app.schemas.user import UserMinimal


class PostCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=2000)
    destination_name: str = Field(..., min_length=1, max_length=255)
    image_url: str | None = Field(default=None, max_length=500)

    @field_validator("destination_name", mode="before")
    @classmethod
    def trim_destination(cls, value):
        return value.strip() if isinstance(value, str) else value


class PostPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user: UserMinimal
    content: str
    image_url: str | None = None
    destination: DestinationMinimal
    created_at: datetime

    like_count: int = 0
    comment_count: int = 0
    liked_by_me: bool = False
    saved_by_me: bool = False

    @field_validator("created_at")
    @classmethod
    def timestamp_in_utc(cls, value: datetime) -> datetime:
        return value.astimezone(timezone.utc)


class LikeResponse(BaseModel):
    post_id: int
    like_count: int
    liked_by_me: bool


class SaveResponse(BaseModel):
    post_id: int
    saved_by_me: bool
