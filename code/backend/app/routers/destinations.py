from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.dependencies.db import get_db
from app.dependencies.auth import get_current_user_optional
from app.models.user import User
from app.schemas.destination import DestinationMinimal, DestinationPopular, DestinationPublic
from app.schemas.post import PostPublic
from app.schemas.user import UserListItem
from app.services import destination_service

router = APIRouter(prefix="/api/destinations", tags=["destinations"])


@router.get("", response_model=list[DestinationMinimal])
def search_destinations(search: str | None = Query(default=None), db: Session = Depends(get_db)):
    return destination_service.search_destinations(db, query=search or "")


@router.get("/popular", response_model=list[DestinationPopular])
def get_popular_destinations(limit: int = Query(default=10, ge=1, le=50),
                             db: Session = Depends(get_db)):
    return destination_service.popular_destinations(db, limit)


@router.get("/{destination_id}", response_model=DestinationPublic)
def get_destination(destination_id: int, db: Session = Depends(get_db)):
    return destination_service.get_destination_detail(db, destination_id)


@router.get("/{destination_id}/posts", response_model=list[PostPublic])
def get_destination_posts(
    destination_id: int,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    db: Session = Depends(get_db),
    viewer: User | None = Depends(get_current_user_optional),
):
    return destination_service.get_posts_for_destination(db, destination_id, viewer, skip, limit)


@router.get("/{destination_id}/travelers", response_model=list[UserListItem])
def get_destination_travelers(
    destination_id: int,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    db: Session = Depends(get_db),
    viewer: User | None = Depends(get_current_user_optional),
):
    return destination_service.get_travelers_for_destination(db, destination_id, skip, limit, viewer)
