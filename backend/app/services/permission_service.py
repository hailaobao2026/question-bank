from typing import List, Optional, Set

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import MenuItem, RoleMenu, RolePermission


class PermissionService:
    DASHBOARD = "DASHBOARD"
    QUESTION_BANK = "QUESTION_BANK"
    KNOWLEDGE_POINT = "KNOWLEDGE_POINT"
    QUESTION = "QUESTION"
    PAPER = "PAPER"
    NOTICE = "NOTICE"
    USER_READ = "USER_READ"
    USER_WRITE = "USER_WRITE"
    OPERATION_LOG = "OPERATION_LOG"
    AI_CHAT = "AI_CHAT"
    ROLE_MANAGE = "ROLE_MANAGE"
    FUNCTION_MANAGE = "FUNCTION_MANAGE"
    MENU_MANAGE = "MENU_MANAGE"
    TENANT_MANAGE = "TENANT_MANAGE"
    EXAM_TASK = "EXAM_TASK"
    STUDENT_HOME = "STUDENT_HOME"
    STUDENT_PRACTICE = "STUDENT_PRACTICE"
    STUDENT_EXAM = "STUDENT_EXAM"
    STUDENT_WRONG_BOOK = "STUDENT_WRONG_BOOK"
    STUDENT_RECOMMENDATION = "STUDENT_RECOMMENDATION"
    STUDENT_STATISTICS = "STUDENT_STATISTICS"
    STUDENT_NOTICE = "STUDENT_NOTICE"
    STUDENT_TASK = "STUDENT_TASK"

    ADMIN_CODES = {
        DASHBOARD, QUESTION_BANK, KNOWLEDGE_POINT, QUESTION, PAPER, NOTICE,
        USER_READ, USER_WRITE, OPERATION_LOG, AI_CHAT, ROLE_MANAGE,
        FUNCTION_MANAGE, MENU_MANAGE, TENANT_MANAGE, EXAM_TASK,
    }
    STUDENT_CODES = {
        STUDENT_HOME, STUDENT_PRACTICE, STUDENT_EXAM, STUDENT_WRONG_BOOK,
        STUDENT_RECOMMENDATION, STUDENT_STATISTICS, STUDENT_NOTICE, STUDENT_TASK, AI_CHAT,
    }

    def __init__(self, db: Session):
        self.db = db

    def function_codes(self, role_code: str) -> List[str]:
        if role_code == "ADMIN":
            return sorted(self.ADMIN_CODES | self.STUDENT_CODES)
        rows = self.db.scalars(
            select(RolePermission.function_code).where(RolePermission.role_code == role_code)
        ).all()
        return sorted(set(rows))

    def has_permission(self, role_code: str, code: str) -> bool:
        if role_code == "ADMIN":
            return True
        return code in set(self.function_codes(role_code))

    def has_workspace(self, role_code: str, workspace: str) -> bool:
        codes = set(self.function_codes(role_code))
        if workspace == "ADMIN":
            return bool(codes & self.ADMIN_CODES) or role_code in {"ADMIN", "MANAGER"}
        if workspace == "STUDENT":
            return bool(codes & self.STUDENT_CODES) or role_code == "STUDENT"
        return False

    def menus_for_role(self, role_code: str, menu_type: Optional[str] = None) -> List[dict]:
        normalized_type = (menu_type or "").strip().upper()
        filters = [MenuItem.status == 1]
        if normalized_type in {"ADMIN", "STUDENT"}:
            filters.append(MenuItem.menu_type == normalized_type)
        if role_code == "ADMIN":
            menus = self.db.scalars(
                select(MenuItem).where(*filters).order_by(MenuItem.sort_order.asc())
            ).all()
        else:
            menu_ids = self.db.scalars(
                select(RoleMenu.menu_id).where(RoleMenu.role_code == role_code)
            ).all()
            if not menu_ids:
                return []
            menus = self.db.scalars(
                select(MenuItem)
                .where(MenuItem.id.in_(menu_ids), *filters)
                .order_by(MenuItem.sort_order.asc())
            ).all()
        return [
            {
                "id": m.id,
                "parentId": m.parent_id,
                "name": m.name,
                "path": m.path,
                "component": m.component,
                "icon": m.icon,
                "permissionCode": m.permission_code,
                "menuKind": m.menu_kind,
                "menuType": m.menu_type,
                "sortOrder": m.sort_order,
                "status": m.status,
            }
            for m in menus
        ]
