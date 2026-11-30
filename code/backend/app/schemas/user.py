from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.schemas.destination import DestinationMinimal


class UserMinimal(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    full_name: str
    profile_picture_url: str | None = None


class UserListItem(UserMinimal):
    is_following: bool = False
    is_me: bool = False


class UserSuggestion(UserListItem):
    mutual_count: int = 0


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=255)
    bio: str | None = Field(default=None, max_length=500)
    profile_picture_url: str | None = Field(default=None, max_length=500)

    @field_validator("full_name")
    @classmethod
    def full_name_must_not_be_null(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("full_name cannot be null")
        return value


class UserProfile(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    full_name: str
    bio: str | None = None
    profile_picture_url: str | None = None
    post_count: int = 0
    destinations_visited: list[DestinationMinimal] = []
    followers_count: int = 0
    following_count: int = 0
    is_following: bool = False
    is_me: bool = False


class UserPublic(UserMinimal):
    email: EmailStr
