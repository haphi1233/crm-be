import logging
from typing import Any

from fastapi import APIRouter, Depends

from app.helpers.paging import Page, PaginationParams
from app.helpers.permissions import require_permission, Permission
from app.common.base_schema import DataResponse
from app.schemas.user_schema import UserItemResponse, UserCreateRequest, UserUpdateMeRequest, UserUpdateRequest
from app.controllers import UserController
from app.models.user_model import User
from app.core.dependencies import get_current_user
from app.core.dependencies import get_user_controller

logger = logging.getLogger()
router = APIRouter()


@router.get("", dependencies=[Depends(require_permission(Permission.READ_USER))], response_model=Page[UserItemResponse])
def get(params: PaginationParams = Depends(), controller: UserController = Depends(get_user_controller)) -> Any:
    """
    API Get list User (Admin only)
    """
    return controller.list_users(params)


@router.post("", dependencies=[Depends(require_permission(Permission.CREATE_USER))], response_model=DataResponse[UserItemResponse])
def create(user_data: UserCreateRequest, controller: UserController = Depends(get_user_controller)) -> Any:
    """
    API Create User (Admin only)
    """
    return controller.create_user(user_data)


@router.get("/me", dependencies=[Depends(require_permission(Permission.READ_SELF))], response_model=DataResponse[UserItemResponse])
def detail_me(current_user: User = Depends(get_current_user),
              controller: UserController = Depends(get_user_controller)) -> Any:
    """
    API get detail current User
    """
    return controller.get_current_user_profile(current_user)


@router.put("/me", dependencies=[Depends(require_permission(Permission.UPDATE_SELF))], response_model=DataResponse[UserItemResponse])
def update_me(user_data: UserUpdateMeRequest,
              current_user: User = Depends(get_current_user),
              controller: UserController = Depends(get_user_controller)) -> Any:
    """
    API Update current User
    """
    return controller.update_current_user_profile(user_data, current_user)


@router.get("/{user_id}", dependencies=[Depends(require_permission(Permission.READ_USER))], response_model=DataResponse[UserItemResponse])
def detail(user_id: int, controller: UserController = Depends(get_user_controller)) -> Any:
    """
    API get Detail User (Admin only)
    """
    return controller.get_user_by_id(user_id)


@router.put("/{user_id}", dependencies=[Depends(require_permission(Permission.UPDATE_USER))],
            response_model=DataResponse[UserItemResponse])
def update(user_id: int, user_data: UserUpdateRequest, controller: UserController = Depends(get_user_controller)) -> Any:
    """
    API update User (Admin only)
    """
    return controller.update_user(user_id, user_data)


@router.delete("/{user_id}", dependencies=[Depends(require_permission(Permission.DELETE_USER))],
               response_model=DataResponse[dict])
def delete(user_id: int, controller: UserController = Depends(get_user_controller)) -> Any:
    """
    API delete User (Admin only)
    """
    return controller.delete_user(user_id)
