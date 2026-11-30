from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models.destination import Destination
from app.models.post import Post
from app.models.follow import Follow
from app.models.user import User
from app.services.post_service import build_post_public_list
from app.schemas.user import UserListItem, UserProfile, UserUpdate


def get_user_profile(db: Session, user_id: int, viewer: User | None = None) -> UserProfile:
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")

    post_count = db.query(func.count(Post.id)).filter(Post.user_id == user_id).scalar()

    destinations_visited = (
        db.query(Destination)
        .join(Post, Post.destination_id == Destination.id)
        .filter(Post.user_id == user_id)
        .distinct()
        .all()
    )

    followers_count = db.query(func.count(Follow.id)).filter(Follow.followed_id == user_id).scalar()
    following_count = db.query(func.count(Follow.id)).filter(Follow.follower_id == user_id).scalar()
    flags = build_user_list(db, [user], viewer)[0]

    return UserProfile(
        id=user.id,
        username=user.username,
        full_name=user.full_name,
        bio=user.bio,
        profile_picture_url=user.profile_picture_url,
        post_count=post_count,
        destinations_visited=destinations_visited,
        followers_count=followers_count,
        following_count=following_count,
        is_following=flags.is_following,
        is_me=flags.is_me,
    )


def update_current_user(db: Session, user: User, payload: UserUpdate) -> User:
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)
    return user


def build_user_list(db: Session, users: list[User], viewer: User | None = None) -> list[UserListItem]:
    followed_ids = set()
    if viewer is not None and users:
        followed_ids = {row[0] for row in db.query(Follow.followed_id).filter(
            Follow.follower_id == viewer.id, Follow.followed_id.in_([user.id for user in users])
        ).all()}
    return [UserListItem(
        id=user.id, username=user.username, full_name=user.full_name,
        profile_picture_url=user.profile_picture_url,
        is_following=user.id in followed_ids,
        is_me=viewer is not None and viewer.id == user.id,
    ) for user in users]


def get_user_posts(db: Session, user_id: int, skip: int = 0, limit: int = 20, viewer: User | None = None) -> dict:
    if db.query(User.id).filter(User.id == user_id).first() is None:
        raise HTTPException(status_code=404, detail="user not found")
    query = db.query(Post).filter(Post.user_id == user_id)
    total = query.count()
    items = (query.options(joinedload(Post.user), joinedload(Post.destination))
             .order_by(Post.created_at.desc(), Post.id.desc()).offset(skip).limit(limit).all())
    return {"items": build_post_public_list(db, items, viewer), "total": total}
