import logging
from typing import Any

from fastapi import APIRouter, Depends

from app.helpers.paging import Page, PaginationParams
from app.common.base_schema import DataResponse
from app.schemas.user_schema import UserItemResponse, UserCreateRequest, UserUpdateMeRequest, UserUpdateRequest
from app.schemas.upload_schema import ConfirmAvatarUploadRequest, PresignedURLRequest, PresignedURLResponse
from app.controllers import UserController
from app.core.dependencies import get_user_controller, get_current_user
from app.core.authorization import require_admin_or_higher, get_current_user_with_permission
from app.common.enums.permissions import Permission
from app.models.user_model import User

logger = logging.getLogger()
router = APIRouter()


@router.get("/users", response_model=Page[UserItemResponse])
def get(params: PaginationParams = Depends(), current_user: User = Depends(require_admin_or_higher), controller: UserController = Depends(get_user_controller)) -> Any:
    """
    API Get list User (Admin only)
    """
    return controller.list_users(params, current_user)


@router.post("/users", response_model=DataResponse[UserItemResponse])
def create(user_data: UserCreateRequest, current_user: User = Depends(require_admin_or_higher), controller: UserController = Depends(get_user_controller)) -> Any:
    """
    API Create User (Admin only)
    """
    return controller.create_user(user_data, current_user)


@router.get("/users/me", response_model=DataResponse[UserItemResponse])
def get_me(current_user: User = Depends(get_current_user), controller: UserController = Depends(get_user_controller)) -> Any:
    """
    API get Detail current user
    """
    return controller.get_user_by_id(current_user.id, current_user)


@router.put("/users/me", response_model=DataResponse[UserItemResponse])
def update_me(user_data: UserUpdateMeRequest, current_user: User = Depends(get_current_user),
              controller: UserController = Depends(get_user_controller)) -> Any:
    """
    API update current user
    """
    return controller.update_user(current_user.id, user_data, current_user)


@router.get("/users/{user_id}", response_model=DataResponse[UserItemResponse])
def detail(user_id: int, current_user: User = Depends(require_admin_or_higher), controller: UserController = Depends(get_user_controller)) -> Any:
    """
    API get Detail User (Admin only)
    """
    return controller.get_user_by_id(user_id, current_user)


@router.put("/users/{user_id}", response_model=DataResponse[UserItemResponse])
def update(user_id: int, user_data: UserUpdateRequest, current_user: User = Depends(require_admin_or_higher), controller: UserController = Depends(get_user_controller)) -> Any:
    """
    API update User (Admin only)
    """
    return controller.update_user(user_id, user_data, current_user)


@router.delete("/users/{user_id}", response_model=DataResponse[dict])
def delete(user_id: int, current_user: User = Depends(require_admin_or_higher), controller: UserController = Depends(get_user_controller)) -> Any:
    """
    API delete User (Admin only)
    """
    return controller.delete_user(user_id, current_user)


@router.post("/users/me/avatar/presigned-url", response_model=DataResponse[PresignedURLResponse])
def get_presigned_url(
    data: PresignedURLRequest,
    current_user: User = Depends(get_current_user),
    controller: UserController = Depends(get_user_controller)
) -> Any:
    """
    API to get a presigned URL for avatar upload
    """
    return controller.generate_presigned_url(current_user, data)


@router.post("/users/me/avatar/confirm", response_model=DataResponse[UserItemResponse])
def confirm_avatar_upload(
    data: ConfirmAvatarUploadRequest,
    current_user: User = Depends(get_current_user),
    controller: UserController = Depends(get_user_controller)
) -> Any:
    """
    API to confirm avatar upload and update user profile
    """
    return controller.confirm_avatar_upload(current_user, data)


@router.delete("/users/me/avatar", response_model=DataResponse[UserItemResponse])
def delete_avatar(
    current_user: User = Depends(get_current_user),
    controller: UserController = Depends(get_user_controller)
) -> Any:
    """
    API Delete avatar for current user
    """
    return controller.delete_avatar(current_user)

