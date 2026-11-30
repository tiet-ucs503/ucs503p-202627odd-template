from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, or_

from app.models.destination import Destination
from app.schemas.destination import DestinationPublic
from app.models.post import Post
from app.models.user import User
from app.services.post_service import build_post_public_list
from app.services.user_service import build_user_list


def search_destinations(db: Session, query: str = "") -> list[Destination]:
    if not query:
        return db.query(Destination).all()
    pattern = f"%{query}%"
    return db.query(Destination).filter(
        or_(
            Destination.name.ilike(pattern),
            Destination.country.ilike(pattern)
        )
    ).all()


def get_destination(db: Session, destination_id: int) -> Destination:
    dest = db.query(Destination).filter(Destination.id == destination_id).first()
    if not dest:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Destination not found"
        )
    return dest


def get_destination_detail(db: Session, destination_id: int) -> DestinationPublic:
    destination = get_destination(db, destination_id)
    post_count, traveler_count = (db.query(func.count(Post.id), func.count(func.distinct(Post.user_id)))
                                  .filter(Post.destination_id == destination_id).one())
    return DestinationPublic.model_validate(destination).model_copy(
        update={"post_count": post_count, "traveler_count": traveler_count})


def popular_destinations(db: Session, limit: int = 10) -> list[dict]:
    rows = (db.query(Destination, func.count(Post.id).label("post_count"))
            .outerjoin(Post, Post.destination_id == Destination.id)
            .group_by(Destination.id)
            .order_by(func.count(Post.id).desc(), Destination.id.asc()).limit(limit).all())
    return [{"id": dest.id, "name": dest.name, "country": dest.country, "post_count": count}
            for dest, count in rows]


def get_posts_for_destination(db: Session, destination_id: int, viewer: User | None = None,
                              skip: int = 0, limit: int = 100):
    get_destination(db, destination_id)
    posts = (
        db.query(Post)
        .options(joinedload(Post.user), joinedload(Post.destination))
        .filter(Post.destination_id == destination_id)
        .order_by(Post.created_at.desc(), Post.id.desc()).offset(skip).limit(limit)
        .all()
    )
    return build_post_public_list(db, posts, viewer)


def get_travelers_for_destination(db: Session, destination_id: int, skip: int = 0, limit: int = 100,
                                  viewer: User | None = None):
    get_destination(db, destination_id)
    users = (
        db.query(User)
        .join(Post, Post.user_id == User.id)
        .filter(Post.destination_id == destination_id)
        .distinct()
        .order_by(User.id).offset(skip).limit(limit)
        .all()
    )
    return build_user_list(db, users, viewer)
