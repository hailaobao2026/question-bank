from dataclasses import dataclass
from typing import Callable, Optional

from fastapi import Depends, Header, Request
from sqlalchemy.orm import Session

from app.core.response import ApiResponse
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import User
from app.services.permission_service import PermissionService
from fastapi.responses import JSONResponse


@dataclass
class CurrentUser:
    id: int
    username: str
    role_code: str
    tenant_id: int


class AppError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def get_current_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> CurrentUser:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AppError("请先登录", 401)
    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = decode_access_token(token)
        user_id = int(payload.get("sub"))
    except Exception as exc:  # noqa: BLE001
        raise AppError("请先登录", 401) from exc

    user = db.get(User, user_id)
    if user is None or user.status != 1:
        raise AppError("请先登录", 401)
    return CurrentUser(
        id=user.id,
        username=user.username,
        role_code=user.role_code,
        tenant_id=user.tenant_id or 1,
    )


def require_permission(code: str) -> Callable:
    def _checker(
        user: CurrentUser = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> CurrentUser:
        service = PermissionService(db)
        if not service.has_permission(user.role_code, code):
            raise AppError("没有访问该功能的权限", 403)
        return user

    return _checker


def optional_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> Optional[CurrentUser]:
    if not authorization:
        return None
    try:
        return get_current_user(authorization, db)
    except AppError:
        return None
