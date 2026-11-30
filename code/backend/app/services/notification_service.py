from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models.notification import Notification
from app.schemas.notification import NotificationPost, NotificationPublic


PREVIEW_LENGTH = 100


def create_notification(db: Session, recipient_id: int, actor_id: int, event_type: str,
                        post_id: int | None = None, comment_id: int | None = None) -> None:
    """Enqueue in the caller's transaction; never commit or notify self."""
    if recipient_id != actor_id:
        db.add(Notification(recipient_id=recipient_id, actor_id=actor_id, type=event_type,
                            post_id=post_id, comment_id=comment_id))


def remove_action_notification(db: Session, recipient_id: int, actor_id: int,
                               event_type: str, post_id: int | None = None) -> None:
    db.query(Notification).filter(
        Notification.recipient_id == recipient_id, Notification.actor_id == actor_id,
        Notification.type == event_type, Notification.post_id == post_id,
    ).delete(synchronize_session=False)


def _public(notification: Notification) -> NotificationPublic:
    post = None
    if notification.post is not None:
        content = notification.post.content
        preview = content[:PREVIEW_LENGTH] + ("…" if len(content) > PREVIEW_LENGTH else "")
        post = NotificationPost(id=notification.post.id, content_preview=preview,
                                image_url=notification.post.image_url)
    return NotificationPublic(
        id=notification.id, type=notification.type, actor=notification.actor,
        post=post, comment_id=notification.comment_id, is_read=notification.is_read,
        created_at=notification.created_at,
    )


def _with_related(query):
    return query.options(joinedload(Notification.actor), joinedload(Notification.post).lazyload("*"))


def get_unread_count(db: Session, recipient_id: int) -> int:
    return db.query(func.count(Notification.id)).filter(
        Notification.recipient_id == recipient_id, Notification.is_read.is_(False)
    ).scalar()


def list_notifications(db: Session, recipient_id: int, skip: int = 0, limit: int = 20,
                       unread_only: bool = False) -> dict:
    query = db.query(Notification).filter(Notification.recipient_id == recipient_id)
    if unread_only:
        query = query.filter(Notification.is_read.is_(False))
    total = query.count()
    unread_count = get_unread_count(db, recipient_id)
    rows = (_with_related(query).order_by(Notification.created_at.desc(), Notification.id.desc())
            .offset(skip).limit(limit).all())
    return {"items": [_public(row) for row in rows], "total": total, "unread_count": unread_count}


def mark_read(db: Session, recipient_id: int, notification_id: int) -> NotificationPublic:
    query = db.query(Notification).filter(Notification.id == notification_id,
                                          Notification.recipient_id == recipient_id)
    if not query.update({Notification.is_read: True}, synchronize_session=False):
        raise HTTPException(status_code=404, detail="notification not found")
    db.commit()
    notification = _with_related(query).first()
    if notification is None:
        raise HTTPException(status_code=404, detail="notification not found")
    return _public(notification)


def mark_all_read(db: Session, recipient_id: int) -> dict:
    updated = db.query(Notification).filter(
        Notification.recipient_id == recipient_id, Notification.is_read.is_(False)
    ).update({Notification.is_read: True}, synchronize_session=False)
    db.commit()
    return {"updated": updated}
