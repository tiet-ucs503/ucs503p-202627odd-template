from fastapi import HTTPException
from sqlalchemy.orm import Session, joinedload

from app.models.comment import Comment
from app.models.post import Post
from app.schemas.comment import CommentCreate, CommentPublic
from app.services.notification_service import create_notification


def create_comment(db: Session, post_id: int, user_id: int, payload: CommentCreate) -> CommentPublic:
    # Coordinate with post deletion so a concurrent removal cannot cause an FK error.
    owner = db.query(Post.user_id).filter(Post.id == post_id).with_for_update().first()
    if owner is None:
        raise HTTPException(status_code=404, detail="post not found")
    comment = Comment(post_id=post_id, user_id=user_id, content=payload.content)
    db.add(comment)
    db.flush()
    create_notification(db, owner[0], user_id, "comment", post_id=post_id, comment_id=comment.id)
    db.commit()
    db.refresh(comment)
    return CommentPublic.model_validate(comment)


def list_comments(db: Session, post_id: int, skip: int = 0, limit: int = 20) -> dict:
    if db.query(Post.id).filter(Post.id == post_id).first() is None:
        raise HTTPException(status_code=404, detail="post not found")
    query = db.query(Comment).filter(Comment.post_id == post_id)
    total = query.count()
    items = (query.options(joinedload(Comment.user))
             .order_by(Comment.created_at.asc(), Comment.id.asc()).offset(skip).limit(limit).all())
    return {"items": items, "total": total}


def delete_comment(db: Session, comment_id: int, user_id: int) -> None:
    row = (db.query(Comment, Post.user_id).join(Post, Post.id == Comment.post_id)
           .filter(Comment.id == comment_id).first())
    if row is None:
        raise HTTPException(status_code=404, detail="comment not found")
    comment, post_owner_id = row
    if user_id not in (comment.user_id, post_owner_id):
        raise HTTPException(status_code=403, detail="not the comment author or post owner")
    db.delete(comment)
    db.commit()
