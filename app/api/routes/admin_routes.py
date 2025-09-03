"""
Admin management API routes.
"""
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, Query

from app.controllers.admin_controller import AdminController
from app.core.auth_utils import get_current_user
from app.core.authorization import require_super_admin, require_admin_or_higher, get_current_user_with_permission
from app.common.enums.permissions import Permission
from app.common.base_schema import DataResponse
from app.helpers.paging import PaginationParams, Page
from app.models.user_model import User
from app.schemas.user_schema import UserCreateRequest, UserItemResponse, UserUpdateRequest
from app.services.user_service import UserService
from app.services.permission_service import PermissionService
from app.core.dependencies import get_db
from sqlalchemy.orm import Session


router = APIRouter(prefix="/admin", tags=["Admin Management"])


def get_admin_controller(db: Session = Depends(get_db)) -> AdminController:
    """Dependency to get admin controller instance."""
    user_service = UserService(db)
    permission_service = PermissionService(db)
    return AdminController(user_service, permission_service)


@router.get("/users", response_model=Page[UserItemResponse])
async def list_all_admins(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    sort_by: str = Query("id"),
    order: str = Query("asc"),
    current_user: User = Depends(require_super_admin),
    controller: AdminController = Depends(get_admin_controller)
):
    """
    Get paginated list of all administrators.
    Requires SUPER_ADMIN role.
    """
    params = PaginationParams(
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        order=order
    )
    return controller.get_all_admins(params, current_user)


@router.post("/create", response_model=DataResponse[UserItemResponse])
async def create_admin(
    user_data: UserCreateRequest,
    current_user: User = Depends(require_super_admin),
    controller: AdminController = Depends(get_admin_controller)
):
    """
    Create a new administrator.
    Requires SUPER_ADMIN role.
    """
    return controller.create_admin(user_data, current_user)


@router.put("/{admin_id}", response_model=DataResponse[UserItemResponse])
async def update_admin(
    admin_id: int,
    user_data: UserUpdateRequest,
    current_user: User = Depends(require_super_admin),
    controller: AdminController = Depends(get_admin_controller)
):
    """
    Update an administrator.
    Requires SUPER_ADMIN role.
    """
    return controller.update_admin(admin_id, user_data, current_user)


@router.delete("/{admin_id}", response_model=DataResponse[dict])
async def delete_admin(
    admin_id: int,
    current_user: User = Depends(require_super_admin),
    controller: AdminController = Depends(get_admin_controller)
):
    """
    Delete an administrator.
    Requires SUPER_ADMIN role.
    """
    return controller.delete_admin(admin_id, current_user)


@router.get("/permissions/summary", response_model=DataResponse[List[Dict[str, Any]]])
async def get_permission_summary(
    current_user: User = Depends(require_admin_or_higher),
    controller: AdminController = Depends(get_admin_controller)
):
    """
    Get permission summary for all roles.
    Requires ADMIN role or higher.
    """
    return controller.get_permission_summary(current_user)


@router.get("/users/{user_id}/permissions", response_model=DataResponse[List[str]])
async def get_user_permissions(
    user_id: int,
    current_user: User = Depends(require_super_admin),
    controller: AdminController = Depends(get_admin_controller)
):
    """
    Get specific user's permissions.
    Requires SUPER_ADMIN role.
    """
    return controller.get_user_permissions(user_id, current_user)


@router.get("/system/stats", response_model=DataResponse[Dict[str, Any]])
async def get_system_stats(
    current_user: User = Depends(require_admin_or_higher),
    controller: AdminController = Depends(get_admin_controller)
):
    """
    Get system statistics and user counts.
    Requires ADMIN role or higher.
    """
    return controller.get_system_stats(current_user)


@router.post("/users/{user_id}/change-role", response_model=DataResponse[UserItemResponse])
async def change_user_role(
    user_id: int,
    new_role: str = Query(..., description="New role for the user"),
    current_user: User = Depends(require_super_admin),
    controller: AdminController = Depends(get_admin_controller)
):
    """
    Change a user's role.
    Requires SUPER_ADMIN role.
    """
    return controller.change_user_role(user_id, new_role, current_user)
