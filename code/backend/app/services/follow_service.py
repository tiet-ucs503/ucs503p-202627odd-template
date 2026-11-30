from fastapi import HTTPException, status
from sqlalchemy.orm import Session, aliased
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func, or_, select

from app.models.follow import Follow
from app.models.user import User
from app.models.post import Post
from app.schemas.user import UserSuggestion
from app.services.user_service import build_user_list
from app.services.notification_service import create_notification, remove_action_notification


def search_users(db: Session, query: str = "", skip: int = 0, limit: int = 100,
                 viewer: User | None = None):
    users = db.query(User)
    if query:
        pattern = f"%{query}%"
        users = users.filter(or_(User.username.ilike(pattern), User.full_name.ilike(pattern)))
    return build_user_list(db, users.order_by(User.id).offset(skip).limit(limit).all(), viewer)


def follow_user(db: Session, follower_id: int, followed_id: int) -> Follow:
    if follower_id == followed_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot follow yourself"
        )
    
    target_user = db.query(User).filter(User.id == followed_id).first()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    existing_follow = db.query(Follow).filter(
        Follow.follower_id == follower_id,
        Follow.followed_id == followed_id
    ).first()
    if existing_follow:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Already following this user"
        )
    
    follow = Follow(follower_id=follower_id, followed_id=followed_id)
    db.add(follow)
    create_notification(db, followed_id, follower_id, "follow")
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
        if constraint == "uq_follower_followed":
            raise HTTPException(status_code=400, detail="Already following this user") from exc
        raise
    db.refresh(follow)
    return follow


def unfollow_user(db: Session, follower_id: int, followed_id: int) -> None:
    follow = db.query(Follow).filter(
        Follow.follower_id == follower_id,
        Follow.followed_id == followed_id
    ).first()
    if not follow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Not currently following this user"
        )
    
    remove_action_notification(db, followed_id, follower_id, "follow")
    db.delete(follow)
    db.commit()


def list_followers(db: Session, user_id: int, skip: int = 0, limit: int = 100, viewer: User | None = None):
    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    users = (db.query(User).join(Follow, Follow.follower_id == User.id)
             .filter(Follow.followed_id == user_id).order_by(User.id).offset(skip).limit(limit).all())
    return build_user_list(db, users, viewer)


def list_following(db: Session, user_id: int, skip: int = 0, limit: int = 100, viewer: User | None = None):
    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    users = (db.query(User).join(Follow, Follow.followed_id == User.id)
             .filter(Follow.follower_id == user_id).order_by(User.id).offset(skip).limit(limit).all())
    return build_user_list(db, users, viewer)


def suggest_users(db: Session, viewer: User, limit: int = 10) -> list[UserSuggestion]:
    followed = select(Follow.followed_id).where(Follow.follower_id == viewer.id)
    connection = aliased(Follow)
    mutuals = (db.query(connection.followed_id.label("user_id"), func.count().label("mutual_count"))
               .filter(connection.follower_id.in_(followed))
               .group_by(connection.followed_id).subquery())
    activity = (db.query(Post.user_id, func.count().label("post_count"),
                         func.max(Post.created_at).label("latest_post"))
                .group_by(Post.user_id).subquery())
    mutual_count = func.coalesce(mutuals.c.mutual_count, 0)
    post_count = func.coalesce(activity.c.post_count, 0)
    candidates = (db.query(User, mutual_count.label("mutual_count"))
                  .outerjoin(mutuals, mutuals.c.user_id == User.id)
                  .outerjoin(activity, activity.c.user_id == User.id)
                  .filter(User.id != viewer.id, User.id.not_in(followed)))
    ranked = (candidates.filter(mutual_count > 0)
              .order_by(mutual_count.desc(), post_count.desc(), User.id).limit(limit).all())
    if len(ranked) < limit:
        ranked += (candidates.filter(mutual_count == 0)
                   .order_by(activity.c.latest_post.desc().nullslast(), post_count.desc(), User.id)
                   .limit(limit - len(ranked)).all())
    return [UserSuggestion(
        id=user.id, username=user.username, full_name=user.full_name,
        profile_picture_url=user.profile_picture_url, is_following=False,
        is_me=False, mutual_count=count,
    ) for user, count in ranked]
