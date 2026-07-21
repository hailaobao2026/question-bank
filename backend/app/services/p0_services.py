from __future__ import annotations

import csv
import io
import json
import random
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from openpyxl import Workbook, load_workbook
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from app.core.deps import AppError, CurrentUser
from app.models import (
    ExamRecord,
    ExamTask,
    ExamTaskAiReport,
    ExamTaskQuestionSnapshot,
    ExamTaskUser,
    FunctionPermission,
    KnowledgePoint,
    MenuItem,
    Notice,
    Paper,
    PaperQuestion,
    Question,
    QuestionBank,
    QuestionComment,
    QuestionOption,
    Role,
    RoleMenu,
    RolePermission,
    Tenant,
    User,
    UserOperationLog,
    UserQuestionBank,
)
from app.services.ai_service import AiService
from app.services.bank_access_service import QuestionBankAccessService
from app.services.business_services import ExamService, QuestionService, serialize_question
from app.utils import answer_evaluator
from app.utils.paging import page_params, page_result


def _decimal(v) -> Decimal:
    return Decimal("0") if v is None else Decimal(str(v))


def _parse_dt(value):
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value
    text = str(value).replace("T", " ").strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(text[:19], fmt)
        except ValueError:
            continue
    raise AppError(f"时间格式不正确: {value}")


class NoticeService:
    def __init__(self, db: Session):
        self.db = db

    def visible_list(self):
        rows = self.db.scalars(
            select(Notice)
            .where(Notice.status == 1)
            .order_by(Notice.recommended.desc(), Notice.sort_order.asc(), Notice.id.desc())
            .limit(100)
        ).all()
        return [self._ser(r) for r in rows]

    def visible_detail(self, notice_id: int):
        row = self.db.get(Notice, notice_id)
        if row is None or row.status != 1:
            raise AppError("公告不存在或未展示")
        return self._ser(row)

    def admin_list(self, title=None, status=None, recommended=None, current=None, size=None):
        query = select(Notice)
        count_q = select(func.count()).select_from(Notice)
        if title:
            like = f"%{title.strip()}%"
            query = query.where(Notice.title.like(like))
            count_q = count_q.where(Notice.title.like(like))
        if status is not None:
            query = query.where(Notice.status == status)
            count_q = count_q.where(Notice.status == status)
        if recommended is not None:
            query = query.where(Notice.recommended == recommended)
            count_q = count_q.where(Notice.recommended == recommended)
        query = query.order_by(Notice.recommended.desc(), Notice.sort_order.asc(), Notice.id.desc())
        if current is not None or size is not None:
            page, page_size, offset = page_params(current, size)
            total = self.db.scalar(count_q) or 0
            rows = self.db.scalars(query.offset(offset).limit(page_size)).all()
            return page_result([self._ser(r) for r in rows], total, page, page_size)
        return [self._ser(r) for r in self.db.scalars(query).all()]

    def create(self, payload: dict):
        title = (payload.get("title") or "").strip()
        content = (payload.get("content") or "").strip()
        if not title or not content:
            raise AppError("公告标题和内容不能为空")
        row = Notice(
            title=title,
            content=content,
            recommended=int(payload.get("recommended") or 0),
            status=int(payload.get("status") if payload.get("status") is not None else 1),
            sort_order=int(payload.get("sortOrder") or payload.get("sort_order") or 0),
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return self._ser(row)

    def update(self, notice_id: int, payload: dict):
        row = self.db.get(Notice, notice_id)
        if row is None:
            raise AppError("公告不存在")
        if payload.get("title") is not None:
            row.title = str(payload.get("title")).strip()
        if payload.get("content") is not None:
            row.content = str(payload.get("content")).strip()
        if payload.get("recommended") is not None:
            row.recommended = int(payload.get("recommended"))
        if payload.get("status") is not None:
            row.status = int(payload.get("status"))
        if payload.get("sortOrder") is not None or payload.get("sort_order") is not None:
            row.sort_order = int(payload.get("sortOrder") if payload.get("sortOrder") is not None else payload.get("sort_order"))
        self.db.commit()
        self.db.refresh(row)
        return self._ser(row)

    def delete(self, notice_id: int):
        row = self.db.get(Notice, notice_id)
        if row is None:
            return
        self.db.delete(row)
        self.db.commit()

    def _ser(self, r: Notice):
        return {
            "id": r.id,
            "title": r.title,
            "content": r.content,
            "recommended": r.recommended,
            "status": r.status,
            "sortOrder": r.sort_order,
            "createdAt": r.created_at.isoformat(sep=" ") if r.created_at else None,
            "updatedAt": r.updated_at.isoformat(sep=" ") if r.updated_at else None,
        }


class SystemManageService:
    def __init__(self, db: Session, user: Optional[CurrentUser] = None):
        self.db = db
        self.user = user

    def role_options(self):
        rows = self.db.scalars(select(Role).where(Role.status == 1).order_by(Role.id.asc())).all()
        return [{"code": r.code, "name": r.name} for r in rows]

    def function_options(self):
        rows = self.db.scalars(select(FunctionPermission).where(FunctionPermission.status == 1).order_by(FunctionPermission.sort_order.asc())).all()
        return [{"code": r.code, "name": r.name, "module": r.module} for r in rows]

    def tenant_options(self):
        rows = self.db.scalars(select(Tenant).where(Tenant.status == 1).order_by(Tenant.id.asc())).all()
        return [{"id": r.id, "code": r.code, "name": r.name} for r in rows]

    def list_roles(self, code=None, name=None, status=None, current=None, size=None):
        query = select(Role)
        count_q = select(func.count()).select_from(Role)
        if code:
            query = query.where(Role.code.like(f"%{code}%")); count_q = count_q.where(Role.code.like(f"%{code}%"))
        if name:
            query = query.where(Role.name.like(f"%{name}%")); count_q = count_q.where(Role.name.like(f"%{name}%"))
        if status is not None:
            query = query.where(Role.status == status); count_q = count_q.where(Role.status == status)
        query = query.order_by(Role.id.desc())
        if current is not None or size is not None:
            page, page_size, offset = page_params(current, size)
            rows = self.db.scalars(query.offset(offset).limit(page_size)).all()
            total = self.db.scalar(count_q) or 0
            return page_result([self._role_ser(r) for r in rows], total, page, page_size)
        return [self._role_ser(r) for r in self.db.scalars(query).all()]

    def save_role(self, payload: dict, role_id: Optional[int] = None):
        menu_ids = payload.get("menuIds") or payload.get("menu_ids") or []
        if role_id is None:
            code = (payload.get("code") or "").strip().upper()
            name = (payload.get("name") or "").strip()
            if not code or not name:
                raise AppError("角色编码和名称不能为空")
            exists = self.db.scalar(select(Role).where(Role.code == code))
            if exists:
                raise AppError("角色编码已存在")
            role = Role(code=code, name=name, description=payload.get("description"), status=payload.get("status") if payload.get("status") is not None else 1)
            self.db.add(role)
        else:
            role = self.db.get(Role, role_id)
            if role is None:
                raise AppError("角色不存在")
            if payload.get("name"):
                role.name = payload.get("name")
            if "description" in payload:
                role.description = payload.get("description")
            if payload.get("status") is not None:
                role.status = payload.get("status")
        self.db.flush()
        self._save_role_menus(role.code, menu_ids)
        self.db.commit()
        self.db.refresh(role)
        return self._role_ser(role)

    def delete_role(self, role_id: int):
        role = self.db.get(Role, role_id)
        if role is None:
            return
        if role.code == "ADMIN":
            raise AppError("默认管理员角色不能删除")
        if self.db.scalar(select(func.count()).select_from(User).where(User.role_code == role.code)):
            raise AppError("角色仍被用户使用，不能删除")
        self.db.execute(delete(RolePermission).where(RolePermission.role_code == role.code))
        self.db.execute(delete(RoleMenu).where(RoleMenu.role_code == role.code))
        self.db.delete(role)
        self.db.commit()

    def _save_role_menus(self, role_code: str, menu_ids: List[int]):
        self.db.execute(delete(RoleMenu).where(RoleMenu.role_code == role_code))
        self.db.execute(delete(RolePermission).where(RolePermission.role_code == role_code))
        menu_ids = list(dict.fromkeys([int(x) for x in menu_ids if x is not None]))
        for mid in menu_ids:
            self.db.add(RoleMenu(role_code=role_code, menu_id=mid))
        if menu_ids:
            menus = self.db.scalars(select(MenuItem).where(MenuItem.id.in_(menu_ids))).all()
            codes = sorted({m.permission_code for m in menus if m.permission_code})
            for code in codes:
                self.db.add(RolePermission(role_code=role_code, function_code=code))

    def _role_ser(self, role: Role):
        menu_ids = self.db.scalars(select(RoleMenu.menu_id).where(RoleMenu.role_code == role.code)).all()
        permission_codes = self.db.scalars(select(RolePermission.function_code).where(RolePermission.role_code == role.code)).all()
        return {
            "id": role.id,
            "code": role.code,
            "name": role.name,
            "description": role.description,
            "status": role.status,
            "menuIds": list(menu_ids),
            "permissionCodes": list(permission_codes),
        }

    def list_functions(self, code=None, name=None, module=None, current=None, size=None):
        query = select(FunctionPermission)
        count_q = select(func.count()).select_from(FunctionPermission)
        if code:
            query = query.where(FunctionPermission.code.like(f"%{code}%")); count_q = count_q.where(FunctionPermission.code.like(f"%{code}%"))
        if name:
            query = query.where(FunctionPermission.name.like(f"%{name}%")); count_q = count_q.where(FunctionPermission.name.like(f"%{name}%"))
        if module:
            query = query.where(FunctionPermission.module.like(f"%{module}%")); count_q = count_q.where(FunctionPermission.module.like(f"%{module}%"))
        query = query.order_by(FunctionPermission.sort_order.asc(), FunctionPermission.id.desc())
        if current is not None or size is not None:
            page, page_size, offset = page_params(current, size)
            rows = self.db.scalars(query.offset(offset).limit(page_size)).all()
            total = self.db.scalar(count_q) or 0
            return page_result([self._fn_ser(r) for r in rows], total, page, page_size)
        return [self._fn_ser(r) for r in self.db.scalars(query).all()]

    def save_function(self, payload: dict, fn_id: Optional[int] = None):
        if fn_id is None:
            code = (payload.get("code") or "").strip().upper()
            name = (payload.get("name") or "").strip()
            module = (payload.get("module") or "").strip()
            if not code or not name or not module:
                raise AppError("权限编码、名称、模块不能为空")
            if self.db.scalar(select(FunctionPermission).where(FunctionPermission.code == code)):
                raise AppError("权限编码已存在")
            row = FunctionPermission(
                code=code, name=name, module=module, path=payload.get("path"),
                description=payload.get("description"),
                sort_order=int(payload.get("sortOrder") or payload.get("sort_order") or 0),
                status=payload.get("status") if payload.get("status") is not None else 1,
            )
            self.db.add(row)
        else:
            row = self.db.get(FunctionPermission, fn_id)
            if row is None:
                raise AppError("权限标识不存在")
            for k, attr in [("name", "name"), ("module", "module"), ("path", "path"), ("description", "description")]:
                if payload.get(k) is not None:
                    setattr(row, attr, payload.get(k))
            if payload.get("sortOrder") is not None or payload.get("sort_order") is not None:
                row.sort_order = int(payload.get("sortOrder") if payload.get("sortOrder") is not None else payload.get("sort_order"))
            if payload.get("status") is not None:
                row.status = payload.get("status")
        self.db.commit()
        self.db.refresh(row)
        return self._fn_ser(row)

    def delete_function(self, fn_id: int):
        row = self.db.get(FunctionPermission, fn_id)
        if row is None:
            return
        self.db.execute(delete(RolePermission).where(RolePermission.function_code == row.code))
        self.db.delete(row)
        self.db.commit()

    def _fn_ser(self, r: FunctionPermission):
        return {
            "id": r.id, "code": r.code, "name": r.name, "module": r.module, "path": r.path,
            "description": r.description, "sortOrder": r.sort_order, "status": r.status,
        }

    def list_menus(self):
        rows = self.db.scalars(select(MenuItem).order_by(MenuItem.menu_type.asc(), MenuItem.sort_order.asc(), MenuItem.id.asc())).all()
        return [self._menu_ser(r) for r in rows]

    def save_menu(self, payload: dict, menu_id: Optional[int] = None):
        if menu_id is None:
            row = MenuItem(
                parent_id=int(payload.get("parentId") or payload.get("parent_id") or 0),
                name=(payload.get("name") or "").strip(),
                path=(payload.get("path") or "").strip(),
                component=payload.get("component"),
                icon=payload.get("icon"),
                permission_code=payload.get("permissionCode") or payload.get("permission_code"),
                menu_kind=payload.get("menuKind") or payload.get("menu_kind") or "MENU",
                menu_type=payload.get("menuType") or payload.get("menu_type") or "ADMIN",
                sort_order=int(payload.get("sortOrder") or payload.get("sort_order") or 0),
                status=payload.get("status") if payload.get("status") is not None else 1,
            )
            if not row.name or not row.path:
                raise AppError("菜单名称和路径不能为空")
            self.db.add(row)
        else:
            row = self.db.get(MenuItem, menu_id)
            if row is None:
                raise AppError("菜单不存在")
            mapping = {
                "parentId": "parent_id", "parent_id": "parent_id", "name": "name", "path": "path",
                "component": "component", "icon": "icon", "permissionCode": "permission_code",
                "permission_code": "permission_code", "menuKind": "menu_kind", "menu_kind": "menu_kind",
                "menuType": "menu_type", "menu_type": "menu_type", "sortOrder": "sort_order",
                "sort_order": "sort_order", "status": "status",
            }
            for k, attr in mapping.items():
                if k in payload and payload[k] is not None:
                    setattr(row, attr, payload[k])
        self.db.commit()
        self.db.refresh(row)
        return self._menu_ser(row)

    def delete_menu(self, menu_id: int):
        children = self.db.scalar(select(func.count()).select_from(MenuItem).where(MenuItem.parent_id == menu_id)) or 0
        if children:
            raise AppError("请先删除子菜单")
        self.db.execute(delete(RoleMenu).where(RoleMenu.menu_id == menu_id))
        row = self.db.get(MenuItem, menu_id)
        if row:
            self.db.delete(row)
            self.db.commit()

    def _menu_ser(self, m: MenuItem):
        return {
            "id": m.id, "parentId": m.parent_id, "name": m.name, "path": m.path, "component": m.component,
            "icon": m.icon, "permissionCode": m.permission_code, "menuKind": m.menu_kind, "menuType": m.menu_type,
            "sortOrder": m.sort_order, "status": m.status,
        }

    def list_tenants(self, keyword=None, status=None, current=None, size=None):
        query = select(Tenant)
        count_q = select(func.count()).select_from(Tenant)
        if keyword:
            like = f"%{keyword}%"
            query = query.where(or_(Tenant.code.like(like), Tenant.name.like(like)))
            count_q = count_q.where(or_(Tenant.code.like(like), Tenant.name.like(like)))
        if status is not None:
            query = query.where(Tenant.status == status); count_q = count_q.where(Tenant.status == status)
        query = query.order_by(Tenant.id.desc())
        if current is not None or size is not None:
            page, page_size, offset = page_params(current, size)
            rows = self.db.scalars(query.offset(offset).limit(page_size)).all()
            total = self.db.scalar(count_q) or 0
            return page_result([self._tenant_ser(r) for r in rows], total, page, page_size)
        return [self._tenant_ser(r) for r in self.db.scalars(query).all()]

    def save_tenant(self, payload: dict, tenant_id: Optional[int] = None):
        if tenant_id is None:
            code = (payload.get("code") or "").strip().upper()
            name = (payload.get("name") or "").strip()
            if not code or not name:
                raise AppError("租户编码和名称不能为空")
            if self.db.scalar(select(Tenant).where(Tenant.code == code)):
                raise AppError("租户编码已存在")
            row = Tenant(code=code, name=name, status=payload.get("status") if payload.get("status") is not None else 1)
            self.db.add(row)
        else:
            row = self.db.get(Tenant, tenant_id)
            if row is None:
                raise AppError("租户不存在")
            if payload.get("name"):
                row.name = payload.get("name")
            if payload.get("status") is not None:
                row.status = payload.get("status")
        self.db.commit()
        self.db.refresh(row)
        return self._tenant_ser(row)

    def delete_tenant(self, tenant_id: int):
        if tenant_id == 1:
            raise AppError("默认租户不能删除")
        row = self.db.get(Tenant, tenant_id)
        if row is None:
            return
        if self.db.scalar(select(func.count()).select_from(User).where(User.tenant_id == tenant_id)):
            raise AppError("租户下仍有用户，不能删除")
        if self.db.scalar(select(func.count()).select_from(QuestionBank).where(QuestionBank.tenant_id == tenant_id)):
            raise AppError("租户下仍有题库，不能删除")
        self.db.delete(row)
        self.db.commit()

    def _tenant_ser(self, t: Tenant):
        return {"id": t.id, "code": t.code, "name": t.name, "status": t.status, "createdAt": t.created_at.isoformat(sep=" ") if t.created_at else None}

    def list_logs(self, username=None, module=None, method=None, success=None, current=None, size=None):
        page, page_size, offset = page_params(current, size)
        query = select(UserOperationLog)
        count_q = select(func.count()).select_from(UserOperationLog)
        if self.user and self.user.role_code != "ADMIN":
            query = query.where(UserOperationLog.tenant_id == self.user.tenant_id)
            count_q = count_q.where(UserOperationLog.tenant_id == self.user.tenant_id)
        if username:
            query = query.where(UserOperationLog.username.like(f"%{username}%")); count_q = count_q.where(UserOperationLog.username.like(f"%{username}%"))
        if module:
            query = query.where(UserOperationLog.module.like(f"%{module}%")); count_q = count_q.where(UserOperationLog.module.like(f"%{module}%"))
        if method:
            query = query.where(UserOperationLog.method == method); count_q = count_q.where(UserOperationLog.method == method)
        if success is not None:
            query = query.where(UserOperationLog.success == success); count_q = count_q.where(UserOperationLog.success == success)
        total = self.db.scalar(count_q) or 0
        rows = self.db.scalars(query.order_by(UserOperationLog.id.desc()).offset(offset).limit(page_size)).all()
        records = [{
            "id": r.id, "userId": r.user_id, "tenantId": r.tenant_id, "username": r.username, "roleCode": r.role_code, "module": r.module,
            "action": r.action, "method": r.method, "uri": r.uri, "queryString": r.query_string, "ip": r.ip,
            "success": r.success, "statusCode": r.status_code, "durationMs": r.duration_ms,
            "createdAt": r.created_at.isoformat(sep=" ") if r.created_at else None,
        } for r in rows]
        return page_result(records, total, page, page_size)
