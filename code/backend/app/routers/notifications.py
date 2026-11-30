from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.dependencies.auth import get_current_user
from app.dependencies.db import get_db
from app.models.user import User
from app.schemas.notification import NotificationList, NotificationPublic, ReadAllResponse, UnreadCount
from app.services import notification_service

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("", response_model=NotificationList)
def list_notifications(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=50),
    unread_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return notification_service.list_notifications(db, current_user.id, skip, limit, unread_only)


@router.get("/unread-count", response_model=UnreadCount)
def unread_count(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return {"unread_count": notification_service.get_unread_count(db, current_user.id)}


@router.post("/read-all", response_model=ReadAllResponse)
def read_all(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return notification_service.mark_all_read(db, current_user.id)


@router.post("/{notification_id}/read", response_model=NotificationPublic)
def mark_read(notification_id: int, db: Session = Depends(get_db),
              current_user: User = Depends(get_current_user)):
    return notification_service.mark_read(db, current_user.id, notification_id)
