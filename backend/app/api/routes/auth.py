from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.deps import AppError, CurrentUser, get_current_user
from app.core.response import ApiResponse
from app.db.session import get_db
from app.schemas.common import ChangePasswordRequest, LoginRequest, UpdateProfileRequest
from app.services.business_services import AuthService

router = APIRouter(prefix="/api/auth", tags=["auth"])

@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    data = AuthService(db).login(payload.username, payload.password)
    return ApiResponse.ok(data)

@router.post("/change-password")
def change_password(payload: ChangePasswordRequest, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    AuthService(db).change_password(user.id, payload.old_password, payload.new_password)
    return ApiResponse.ok(None)

@router.post("/profile")
def update_profile(payload: UpdateProfileRequest, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    data = AuthService(db).update_profile(user.id, payload.real_name, payload.avatar_url)
    return ApiResponse.ok(data)
