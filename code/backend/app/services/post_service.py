import logging

from fastapi import HTTPException, status
from sqlalchemy import func, literal
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.utils import map_api
from app.models.destination import Destination
from app.models.post import Post
from app.schemas.post import PostCreate, PostPublic
from app.models.like import Like
from app.models.comment import Comment
from app.models.saved_post import SavedPost
from app.models.user import User
from app.services.notification_service import create_notification, remove_action_notification


logger = logging.getLogger(__name__)


def find_or_create_destination(db: Session, name: str) -> Destination:
    """Find existing destination by name (case-insensitive) or create a new one."""
    destination = db.query(Destination).filter(
        func.lower(Destination.name) == name.strip().lower()
    ).first()

    if destination is not None:
        return destination

    destination = Destination(name=name.strip())
    db.add(destination)
    db.flush()
    if settings.MAP_API_ENABLED:
        try:
            enrichment = map_api.geocode_destination(destination.name)
            if enrichment is not None:
                destination.country, destination.latitude, destination.longitude = (
                    enrichment["country"], enrichment["latitude"], enrichment["longitude"])
        except Exception as exc:
            # An enrichment-provider failure must not roll back a valid post.
            logger.warning("Destination enrichment skipped (%s)", type(exc).__name__)
    return destination


def create_post(db: Session, user_id: int, payload: PostCreate) -> Post:
    destination = find_or_create_destination(db, payload.destination_name)

    post = Post(
        user_id=user_id,
        destination_id=destination.id,
        content=payload.content,
        image_url=payload.image_url,
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return post


def get_post(db: Session, post_id: int) -> Post:
    post = (
        db.query(Post)
        .options(joinedload(Post.user), joinedload(Post.destination))
        .filter(Post.id == post_id)
        .first()
    )
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="post not found")
    return post


def list_posts(db: Session) -> list[Post]:
    return (
        db.query(Post)
        .options(joinedload(Post.user), joinedload(Post.destination))
        .order_by(Post.created_at.desc())
        .all()
    )


def delete_post(db: Session, post_id: int, user_id: int) -> None:
    post = db.query(Post).filter(Post.id == post_id).first()
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="post not found")
    if post.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="not the post owner")

    db.delete(post)
    db.commit()


def build_post_public_list(db: Session, posts: list[Post], viewer: User | None = None) -> list[PostPublic]:
    """Enrich a whole eager-loaded page with three grouped/batched queries at most."""
    if not posts:
        return []
    post_ids = [post.id for post in posts]
    liked = func.bool_or(Like.user_id == viewer.id) if viewer is not None else literal(False)
    counts = {post_id: (count, mine) for post_id, count, mine in (
        db.query(Like.post_id, func.count(Like.id), liked)
        .filter(Like.post_id.in_(post_ids)).group_by(Like.post_id).all()
    )}
    comment_counts = dict(db.query(Comment.post_id, func.count(Comment.id))
                          .filter(Comment.post_id.in_(post_ids)).group_by(Comment.post_id).all())
    saved_ids = set()
    if viewer is not None:
        saved_ids = {row[0] for row in db.query(SavedPost.post_id).filter(
            SavedPost.user_id == viewer.id, SavedPost.post_id.in_(post_ids)
        ).all()}
    return [PostPublic.model_validate(post).model_copy(update={
        "like_count": counts.get(post.id, (0, False))[0],
        "comment_count": comment_counts.get(post.id, 0),
        "liked_by_me": bool(counts.get(post.id, (0, False))[1]),
        "saved_by_me": post.id in saved_ids,
    }) for post in posts]


def _lock_post(db: Session, post_id: int) -> int:
    # Serialize concurrent actions on the same post and protect against deletion.
    row = db.query(Post.user_id).filter(Post.id == post_id).with_for_update().first()
    if row is None:
        raise HTTPException(status_code=404, detail="post not found")
    return row[0]


def set_post_like(db: Session, post_id: int, user_id: int, liked: bool) -> dict:
    owner_id = _lock_post(db, post_id)
    if liked:
        inserted = db.execute(insert(Like).values(user_id=user_id, post_id=post_id)
                              .on_conflict_do_nothing(index_elements=[Like.user_id, Like.post_id])
                              .returning(Like.id)).scalar_one_or_none()
        if inserted is not None:
            create_notification(db, owner_id, user_id, "like", post_id=post_id)
    else:
        db.query(Like).filter(Like.user_id == user_id, Like.post_id == post_id).delete()
        remove_action_notification(db, owner_id, user_id, "like", post_id=post_id)
    count = db.query(func.count(Like.id)).filter(Like.post_id == post_id).scalar()
    db.commit()
    return {"post_id": post_id, "like_count": count, "liked_by_me": liked}


def set_post_save(db: Session, post_id: int, user_id: int, saved: bool) -> dict:
    _lock_post(db, post_id)
    if saved:
        db.execute(insert(SavedPost).values(user_id=user_id, post_id=post_id)
                   .on_conflict_do_nothing(index_elements=[SavedPost.user_id, SavedPost.post_id]))
    else:
        db.query(SavedPost).filter(SavedPost.user_id == user_id, SavedPost.post_id == post_id).delete()
    db.commit()
    return {"post_id": post_id, "saved_by_me": saved}


def get_saved_posts(db: Session, viewer: User, skip: int = 0, limit: int = 20) -> dict:
    query = db.query(Post).join(SavedPost, SavedPost.post_id == Post.id).filter(SavedPost.user_id == viewer.id)
    total = query.count()
    posts = (query.options(joinedload(Post.user), joinedload(Post.destination))
             .order_by(SavedPost.created_at.desc(), SavedPost.id.desc()).offset(skip).limit(limit).all())
    return {"items": build_post_public_list(db, posts, viewer), "total": total}
