from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.dependencies.auth import get_current_user, get_current_user_optional
from app.dependencies.db import get_db
from app.models.user import User
from app.schemas.auth import UserPublic
from app.schemas.feed import FeedResponse
from app.schemas.user import UserListItem, UserProfile, UserSuggestion, UserUpdate
from app.services import follow_service
from app.services.post_service import get_saved_posts
from app.services.user_service import get_user_posts, get_user_profile, update_current_user

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("", response_model=list[UserListItem])
def search_users(
    search: str | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    db: Session = Depends(get_db),
    viewer: User | None = Depends(get_current_user_optional),
):
    return follow_service.search_users(db, query=search or "", skip=skip, limit=limit, viewer=viewer)


@router.get("/me", response_model=UserPublic)
def get_current_user_profile(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me", response_model=UserProfile, status_code=status.HTTP_200_OK)
def update_user_profile(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = update_current_user(db, current_user, payload)
    return get_user_profile(db, user.id, viewer=user)


@router.get("/suggestions", response_model=list[UserSuggestion])
def get_suggestions(
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return follow_service.suggest_users(db, current_user, limit)


@router.get("/me/saved", response_model=FeedResponse)
def get_current_user_saved_posts(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_saved_posts(db, current_user, skip, limit)


@router.get("/{user_id}", response_model=UserProfile)
def get_user_by_id(user_id: int, db: Session = Depends(get_db),
                   viewer: User | None = Depends(get_current_user_optional)):
    return get_user_profile(db, user_id, viewer=viewer)


@router.get("/{user_id}/posts", response_model=FeedResponse)
def get_profile_posts(
    user_id: int,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
    viewer: User | None = Depends(get_current_user_optional),
):
    return get_user_posts(db, user_id, skip, limit, viewer)


@router.get("/{user_id}/followers", response_model=list[UserListItem])
def get_followers(
    user_id: int,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    db: Session = Depends(get_db),
    viewer: User | None = Depends(get_current_user_optional),
):
    return follow_service.list_followers(db, user_id, skip, limit, viewer)


@router.get("/{user_id}/following", response_model=list[UserListItem])
def get_following(
    user_id: int,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    db: Session = Depends(get_db),
    viewer: User | None = Depends(get_current_user_optional),
):
    return follow_service.list_following(db, user_id, skip, limit, viewer)
