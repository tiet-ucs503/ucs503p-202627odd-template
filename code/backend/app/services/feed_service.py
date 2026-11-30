from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.follow import Follow
from app.models.post import Post
from app.models.user import User
from app.services.post_service import build_post_public_list


def get_feed(db: Session, user_id: int, skip: int = 0, limit: int = 20,
             include_own: bool = False, viewer: User | None = None) -> dict:
    followed = select(Follow.followed_id).where(Follow.follower_id == user_id)
    predicate = Post.user_id.in_(followed)
    if include_own:
        predicate = or_(predicate, Post.user_id == user_id)
    else:
        predicate = predicate & (Post.user_id != user_id)
    query = db.query(Post).filter(predicate)
    total = query.count()
    items = (query.options(joinedload(Post.user), joinedload(Post.destination))
             .order_by(Post.created_at.desc(), Post.id.desc()).offset(skip).limit(limit).all())
    return {"items": build_post_public_list(db, items, viewer), "total": total}
