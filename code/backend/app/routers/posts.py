from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.dependencies.auth import get_current_user, get_current_user_optional
from app.dependencies.db import get_db
from app.models.user import User
from app.schemas.post import LikeResponse, PostCreate, PostPublic, SaveResponse
from app.services.post_service import (build_post_public_list, create_post, delete_post,
                                       get_post, list_posts, set_post_like, set_post_save)

router = APIRouter(prefix="/api/posts", tags=["posts"])


@router.post("", response_model=PostPublic, status_code=status.HTTP_201_CREATED)
def create_new_post(
    payload: PostCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = create_post(db, current_user.id, payload)
    return build_post_public_list(db, [post], current_user)[0]


@router.get("", response_model=list[PostPublic])
def get_all_posts(db: Session = Depends(get_db),
                  viewer: User | None = Depends(get_current_user_optional)):
    return build_post_public_list(db, list_posts(db), viewer)


@router.get("/{post_id}", response_model=PostPublic)
def get_single_post(post_id: int, db: Session = Depends(get_db),
                    viewer: User | None = Depends(get_current_user_optional)):
    return build_post_public_list(db, [get_post(db, post_id)], viewer)[0]


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_single_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    delete_post(db, post_id, current_user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{post_id}/like", response_model=LikeResponse)
def like_post(post_id: int, db: Session = Depends(get_db),
              current_user: User = Depends(get_current_user)):
    return set_post_like(db, post_id, current_user.id, True)


@router.delete("/{post_id}/like", response_model=LikeResponse)
def unlike_post(post_id: int, db: Session = Depends(get_db),
                current_user: User = Depends(get_current_user)):
    return set_post_like(db, post_id, current_user.id, False)


@router.post("/{post_id}/save", response_model=SaveResponse)
def save_post(post_id: int, db: Session = Depends(get_db),
              current_user: User = Depends(get_current_user)):
    return set_post_save(db, post_id, current_user.id, True)


@router.delete("/{post_id}/save", response_model=SaveResponse)
def unsave_post(post_id: int, db: Session = Depends(get_db),
                current_user: User = Depends(get_current_user)):
    return set_post_save(db, post_id, current_user.id, False)
