from typing import Any, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.deps import CurrentUser, get_current_user, require_permission
from app.core.response import ApiResponse
from app.db.session import get_db
from app.models import KnowledgePoint, Paper, PaperQuestion, Question, QuestionBank, Tenant, User, UserQuestionBank
from app.schemas.common import KnowledgePointPayload, PaperPayload, QuestionBankPayload, QuestionPayload, UserCreatePayload, UserUpdatePayload, BankAuthorizePayload
from app.core.security import generate_strong_password, hash_password, validate_password_strength
from app.core.deps import AppError
from app.services.business_services import QuestionService, DashboardService
from app.services.bank_access_service import QuestionBankAccessService
from app.utils.paging import empty_to_none, has_pagination, page_params, page_result, parse_optional_int, parse_optional_str
from decimal import Decimal
from sqlalchemy import delete, func

router = APIRouter(tags=["admin-content"])

@router.get("/api/question-banks")
def list_banks(
    name: Optional[str] = None,
    tenantId: Optional[Any] = None,
    ownerUserId: Optional[Any] = None,
    current: Optional[Any] = None,
    size: Optional[Any] = None,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    access = QuestionBankAccessService(db, user)
    ids = access.current_authorized_bank_ids()
    manage_ids = set(access.current_authorized_bank_ids(manage=True))
    name = parse_optional_str(name)
    tenant_id = parse_optional_int(tenantId)
    owner_user_id = parse_optional_int(ownerUserId)
    query = select(QuestionBank)
    # Admin management page needs disabled banks too; non-admin still only sees authorized ones.
    if user.role_code != "ADMIN":
        query = query.where(QuestionBank.status == 1)
        query = query.where(QuestionBank.id.in_(ids)) if ids else query.where(QuestionBank.id == -1)
    if name:
        query = query.where(QuestionBank.name.like(f"%{name}%"))
    if tenant_id is not None and user.role_code == "ADMIN":
        query = query.where(QuestionBank.tenant_id == tenant_id)
    if owner_user_id is not None and user.role_code == "ADMIN":
        query = query.where(QuestionBank.owner_user_id == owner_user_id)
    if has_pagination(current, size):
        page, page_size, offset = page_params(parse_optional_int(current), parse_optional_int(size))
        total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = db.scalars(query.order_by(QuestionBank.sort_order.asc(), QuestionBank.id.asc()).offset(offset).limit(page_size)).all()
    else:
        page = page_size = None
        total = None
        rows = db.scalars(query.order_by(QuestionBank.sort_order.asc(), QuestionBank.id.asc())).all()
    tenant_ids = {r.tenant_id for r in rows if r.tenant_id}
    owner_ids = {r.owner_user_id for r in rows if r.owner_user_id}
    tenants = {t.id: t for t in db.scalars(select(Tenant).where(Tenant.id.in_(tenant_ids))).all()} if tenant_ids else {}
    owners = {u.id: u for u in db.scalars(select(User).where(User.id.in_(owner_ids))).all()} if owner_ids else {}
    data = []
    for r in rows:
        owner = owners.get(r.owner_user_id)
        tenant = tenants.get(r.tenant_id)
        manageable = user.role_code == "ADMIN" or r.id in manage_ids
        data.append({
            "id": r.id,
            "tenantId": r.tenant_id,
            "tenantName": tenant.name if tenant else "",
            "ownerUserId": r.owner_user_id,
            "ownerName": (owner.real_name or owner.username) if owner else "",
            "name": r.name,
            "description": r.description,
            "status": r.status,
            "sortOrder": r.sort_order,
            "manageable": manageable,
            "authorized": True,
            "accessType": "MANAGE" if manageable else "VIEW",
        })
    return ApiResponse.ok(page_result(data, total, page, page_size) if total is not None else data)

@router.post("/api/question-banks")
def create_bank(payload: QuestionBankPayload, user: CurrentUser = Depends(require_permission("QUESTION_BANK")), db: Session = Depends(get_db)):
    if user.role_code != "ADMIN" and payload.tenant_id not in (None, user.tenant_id):
        raise AppError("无权创建其他租户题库", 403)
    row = QuestionBank(tenant_id=payload.tenant_id or user.tenant_id, owner_user_id=user.id, name=payload.name, description=payload.description, status=payload.status if payload.status is not None else 1, sort_order=payload.sort_order or 0)
    db.add(row); db.flush()
    # Ensure creator can manage the bank immediately, even if role is not ADMIN.
    exists = db.scalar(select(UserQuestionBank).where(UserQuestionBank.user_id == user.id, UserQuestionBank.bank_id == row.id, UserQuestionBank.access_type == "MANAGE"))
    if exists is None:
        db.add(UserQuestionBank(user_id=user.id, bank_id=row.id, access_type="MANAGE"))
    db.commit(); db.refresh(row)
    return ApiResponse.ok({"id": row.id, "name": row.name})

@router.put("/api/question-banks/{bank_id}")
def update_bank(bank_id: int, payload: QuestionBankPayload, user: CurrentUser = Depends(require_permission("QUESTION_BANK")), db: Session = Depends(get_db)):
    row = db.get(QuestionBank, bank_id)
    if row is None: raise AppError("题库不存在")
    QuestionBankAccessService(db, user).require_bank(bank_id, manage=True)
    row.name = payload.name; row.description = payload.description
    if payload.status is not None: row.status = payload.status
    if payload.sort_order is not None: row.sort_order = payload.sort_order
    db.commit(); return ApiResponse.ok(None)

@router.delete("/api/question-banks/{bank_id}")
def delete_bank(bank_id: int, user: CurrentUser = Depends(require_permission("QUESTION_BANK")), db: Session = Depends(get_db)):
    row = db.get(QuestionBank, bank_id)
    if row is None: raise AppError("题库不存在")
    QuestionBankAccessService(db, user).require_bank(bank_id, manage=True)
    row.status = 0; db.commit(); return ApiResponse.ok(None)

@router.get("/api/question-banks/users/{user_id}")
def get_user_banks(user_id: int, user: CurrentUser = Depends(require_permission("USER_READ")), db: Session = Depends(get_db)):
    target = db.get(User, user_id)
    if target is None or (user.role_code != "ADMIN" and target.tenant_id != user.tenant_id): raise AppError("用户不存在")
    rows = db.scalars(select(UserQuestionBank).where(UserQuestionBank.user_id == user_id)).all()
    return ApiResponse.ok([{"bankId": r.bank_id, "accessType": r.access_type} for r in rows])

@router.post("/api/question-banks/users/{user_id}")
def set_user_banks(user_id: int, payload: Any, user: CurrentUser = Depends(require_permission("USER_WRITE")), db: Session = Depends(get_db)):
    target = db.get(User, user_id)
    if target is None or (user.role_code != "ADMIN" and target.tenant_id != user.tenant_id): raise AppError("用户不存在")
    if isinstance(payload, list):
        bank_ids = payload
        access_type = "VIEW"
    elif isinstance(payload, dict):
        bank_ids = payload.get("bankIds") or payload.get("bank_ids") or []
        access_type = payload.get("accessType") or payload.get("access_type") or "VIEW"
    else:
        bank_ids = getattr(payload, "bank_ids", []) or []
        access_type = getattr(payload, "access_type", None) or "VIEW"
    db.execute(delete(UserQuestionBank).where(UserQuestionBank.user_id == user_id))
    for bank_id in bank_ids:
        QuestionBankAccessService(db, user).require_bank(int(bank_id), manage=True)
        db.add(UserQuestionBank(user_id=user_id, bank_id=int(bank_id), access_type=access_type))
    db.commit(); return ApiResponse.ok(None)


@router.get("/api/knowledge-points")
def list_kps(
    bankId: Optional[Any] = None,
    name: Optional[str] = None,
    description: Optional[str] = None,
    current: Optional[Any] = None,
    size: Optional[Any] = None,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    access = QuestionBankAccessService(db, user)
    authorized = access.current_authorized_bank_ids()
    bank_id = parse_optional_int(bankId)
    name = parse_optional_str(name)
    description = parse_optional_str(description)
    query = select(KnowledgePoint)
    if bank_id is not None:
        access.require_bank(bank_id)
        query = query.where(KnowledgePoint.bank_id == bank_id)
    elif user.role_code != "ADMIN":
        query = query.where(KnowledgePoint.bank_id.in_(authorized)) if authorized else query.where(KnowledgePoint.id == -1)
    if name:
        query = query.where(KnowledgePoint.name.like(f"%{name}%"))
    if description:
        query = query.where(KnowledgePoint.description.like(f"%{description}%"))
    if has_pagination(current, size):
        page, page_size, offset = page_params(parse_optional_int(current), parse_optional_int(size))
        total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = db.scalars(query.order_by(KnowledgePoint.sort_order.asc(), KnowledgePoint.id.asc()).offset(offset).limit(page_size)).all()
    else:
        page = page_size = None
        total = None
        rows = db.scalars(query.order_by(KnowledgePoint.sort_order.asc(), KnowledgePoint.id.asc())).all()
    data = [{"id": r.id, "bankId": r.bank_id, "parentId": r.parent_id, "name": r.name, "description": r.description, "sortOrder": r.sort_order} for r in rows]
    return ApiResponse.ok(page_result(data, total, page, page_size) if total is not None else data)

@router.post("/api/knowledge-points")
def create_kp(payload: KnowledgePointPayload, user: CurrentUser = Depends(require_permission("KNOWLEDGE_POINT")), db: Session = Depends(get_db)):
    QuestionBankAccessService(db, user).require_bank(payload.bank_id or 1, manage=True)
    row = KnowledgePoint(bank_id=payload.bank_id or 1, parent_id=payload.parent_id or 0, name=payload.name, description=payload.description, sort_order=payload.sort_order or 0)
    db.add(row); db.commit(); db.refresh(row)
    return ApiResponse.ok({"id": row.id, "name": row.name})

@router.put("/api/knowledge-points/{kp_id}")
def update_kp(kp_id: int, payload: KnowledgePointPayload, user: CurrentUser = Depends(require_permission("KNOWLEDGE_POINT")), db: Session = Depends(get_db)):
    row = db.get(KnowledgePoint, kp_id)
    if row is None: raise AppError("知识点不存在")
    QuestionBankAccessService(db, user).require_bank(row.bank_id, manage=True)
    if payload.bank_id and payload.bank_id != row.bank_id:
        QuestionBankAccessService(db, user).require_bank(payload.bank_id, manage=True)
    row.bank_id = payload.bank_id or row.bank_id; row.parent_id = payload.parent_id or 0; row.name = payload.name; row.description = payload.description; row.sort_order = payload.sort_order or 0
    db.commit(); return ApiResponse.ok(None)

@router.delete("/api/knowledge-points/{kp_id}")
def delete_kp(kp_id: int, user: CurrentUser = Depends(require_permission("KNOWLEDGE_POINT")), db: Session = Depends(get_db)):
    row = db.get(KnowledgePoint, kp_id)
    if row is None: raise AppError("知识点不存在")
    QuestionBankAccessService(db, user).require_bank(row.bank_id, manage=True)
    if db.scalar(select(func.count()).select_from(Question).where(Question.knowledge_point_id == kp_id)):
        raise AppError("知识点下存在题目，不能删除")
    db.delete(row); db.commit(); return ApiResponse.ok(None)

@router.get("/api/questions")
def list_questions(
    bankId: Optional[Any] = None,
    knowledgePointId: Optional[Any] = None,
    type: Optional[str] = None,
    difficulty: Optional[str] = None,
    keyword: Optional[str] = None,
    title: Optional[str] = None,
    current: Optional[Any] = None,
    size: Optional[Any] = None,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = QuestionService(db, user).list_questions(
        parse_optional_int(bankId),
        parse_optional_int(knowledgePointId),
        parse_optional_str(type),
        parse_optional_str(difficulty),
        parse_optional_str(keyword) or parse_optional_str(title),
        parse_optional_int(current),
        parse_optional_int(size),
    )
    return ApiResponse.ok(data)

@router.get("/api/questions/{question_id}")
def get_question(question_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(QuestionService(db, user).get_question(question_id))

@router.post("/api/questions")
def create_question(payload: QuestionPayload, user: CurrentUser = Depends(require_permission("QUESTION")), db: Session = Depends(get_db)):
    body = payload.model_dump(by_alias=False)
    if body.get("options"):
        body["options"] = [o if isinstance(o, dict) else o for o in body["options"]]
    # convert nested
    opts = []
    for o in (payload.options or []):
        opts.append({"option_key": o.option_key, "option_text": o.option_text, "sort_order": o.sort_order})
    body["options"] = opts
    return ApiResponse.ok(QuestionService(db, user).create_question(body))

@router.put("/api/questions/{question_id}")
def update_question(question_id: int, payload: QuestionPayload, user: CurrentUser = Depends(require_permission("QUESTION")), db: Session = Depends(get_db)):
    body = payload.model_dump(by_alias=False)
    opts = []
    for o in (payload.options or []):
        opts.append({"option_key": o.option_key, "option_text": o.option_text, "sort_order": o.sort_order})
    body["options"] = opts
    return ApiResponse.ok(QuestionService(db, user).update_question(question_id, body))

@router.delete("/api/questions/{question_id}")
def delete_question(question_id: int, user: CurrentUser = Depends(require_permission("QUESTION")), db: Session = Depends(get_db)):
    QuestionService(db, user).delete_question(question_id); return ApiResponse.ok(None)

@router.get("/api/papers")
def list_papers(
    bankId: Optional[Any] = None,
    name: Optional[str] = None,
    status: Optional[Any] = None,
    current: Optional[Any] = None,
    size: Optional[Any] = None,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    access = QuestionBankAccessService(db, user)
    ids = access.current_authorized_bank_ids()
    bank_id = parse_optional_int(bankId)
    name = parse_optional_str(name)
    status_value = parse_optional_int(status)
    query = select(Paper)
    if user.role_code != "ADMIN":
        query = query.where(Paper.bank_id.in_(ids)) if ids else query.where(Paper.id == -1)
    if bank_id is not None:
        access.require_bank(bank_id)
        query = query.where(Paper.bank_id == bank_id)
    if name:
        query = query.where(Paper.name.like(f"%{name}%"))
    if status_value is not None:
        query = query.where(Paper.status == status_value)
    elif not has_pagination(current, size):
        # Non-paginated callers (student exam list / task paper options) keep enabled papers only.
        query = query.where(Paper.status == 1)
    if has_pagination(current, size):
        page, page_size, offset = page_params(parse_optional_int(current), parse_optional_int(size))
        total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = db.scalars(query.order_by(Paper.id.desc()).offset(offset).limit(page_size)).all()
    else:
        page = page_size = None
        total = None
        rows = db.scalars(query.order_by(Paper.id.desc())).all()
    paper_ids = [r.id for r in rows]
    question_map = {pid: [] for pid in paper_ids}
    if paper_ids:
        links = db.scalars(
            select(PaperQuestion).where(PaperQuestion.paper_id.in_(paper_ids)).order_by(PaperQuestion.sort_order.asc(), PaperQuestion.id.asc())
        ).all()
        for link in links:
            question_map.setdefault(link.paper_id, []).append(link.question_id)
    data = [{
        "id": r.id,
        "bankId": r.bank_id,
        "name": r.name,
        "durationMinutes": r.duration_minutes,
        "totalScore": float(r.total_score or 0),
        "status": r.status,
        "questionIds": question_map.get(r.id, []),
        "questionCount": len(question_map.get(r.id, [])),
    } for r in rows]
    return ApiResponse.ok(page_result(data, total, page, page_size) if total is not None else data)

@router.post("/api/papers")
def create_paper(payload: PaperPayload, user: CurrentUser = Depends(require_permission("PAPER")), db: Session = Depends(get_db)):
    access = QuestionBankAccessService(db, user); bank_id = payload.bank_id or 1; access.require_bank(bank_id, manage=True)
    row = Paper(bank_id=bank_id, name=payload.name, duration_minutes=payload.duration_minutes or 45, total_score=Decimal(str(payload.total_score or 0)), status=payload.status if payload.status is not None else 1)
    db.add(row); db.flush()
    total = Decimal("0")
    for idx, qid in enumerate(payload.question_ids or []):
        q = db.get(Question, qid)
        if q is None or q.bank_id != bank_id or q.status != 1: raise AppError("试卷包含无效题目")
        score = Decimal(str(q.score if q else 1))
        total += score
        db.add(PaperQuestion(paper_id=row.id, question_id=qid, score=score, sort_order=idx + 1))
    row.total_score = total if total > 0 else Decimal(str(payload.total_score or 0))
    db.commit(); db.refresh(row)
    return ApiResponse.ok({"id": row.id, "name": row.name, "totalScore": float(row.total_score or 0)})

@router.put("/api/papers/{paper_id}")
def update_paper(paper_id: int, payload: PaperPayload, user: CurrentUser = Depends(require_permission("PAPER")), db: Session = Depends(get_db)):
    row = db.get(Paper, paper_id)
    if row is None: raise AppError("试卷不存在")
    QuestionBankAccessService(db, user).require_bank(row.bank_id, manage=True)
    row.name = payload.name
    if payload.duration_minutes is not None: row.duration_minutes = payload.duration_minutes
    if payload.status is not None: row.status = payload.status
    if payload.question_ids is not None:
        db.execute(delete(PaperQuestion).where(PaperQuestion.paper_id == paper_id))
        total = Decimal("0")
        for idx, qid in enumerate(payload.question_ids):
            q = db.get(Question, qid)
            if q is None or q.bank_id != row.bank_id or q.status != 1: raise AppError("试卷包含无效题目")
            score = Decimal(str(q.score)); total += score
            db.add(PaperQuestion(paper_id=paper_id, question_id=qid, score=score, sort_order=idx + 1))
        row.total_score = total
    db.commit(); return ApiResponse.ok(None)

@router.delete("/api/papers/{paper_id}")
def delete_paper(paper_id: int, user: CurrentUser = Depends(require_permission("PAPER")), db: Session = Depends(get_db)):
    row = db.get(Paper, paper_id)
    if row is None: raise AppError("试卷不存在")
    QuestionBankAccessService(db, user).require_bank(row.bank_id, manage=True)
    row.status = 0; db.commit(); return ApiResponse.ok(None)

@router.get("/api/users")
def list_users(username: Optional[str] = None, realName: Optional[str] = None, roleCode: Optional[str] = None, tenantId: Optional[int] = None, status: Optional[int] = None, current: Optional[int] = 1, size: Optional[int] = 10, user: CurrentUser = Depends(require_permission("USER_READ")), db: Session = Depends(get_db)):
    page = current if current and current > 0 else 1; page_size = min(size or 10, 100); offset = (page - 1) * page_size
    query = select(User); count_query = select(func.count()).select_from(User)
    filters = []
    if user.role_code != "ADMIN": filters.append(User.tenant_id == user.tenant_id)
    if username: filters.append(User.username.like(f"%{username}%"))
    if realName: filters.append(User.real_name.like(f"%{realName}%"))
    if roleCode: filters.append(User.role_code == roleCode)
    if tenantId is not None and user.role_code == "ADMIN": filters.append(User.tenant_id == tenantId)
    if status is not None: filters.append(User.status == status)
    if filters: query = query.where(*filters); count_query = count_query.where(*filters)
    total = db.scalar(count_query) or 0
    rows = db.scalars(query.order_by(User.id.desc()).offset(offset).limit(page_size)).all()
    records = [{"id": r.id, "username": r.username, "realName": r.real_name, "roleCode": r.role_code, "tenantId": r.tenant_id, "status": r.status, "aiEnabled": r.ai_enabled, "createdAt": r.created_at.isoformat(sep=" ") if r.created_at else None} for r in rows]
    return ApiResponse.ok({"records": records, "total": total, "current": page, "size": page_size})

@router.post("/api/users")
def create_user(payload: UserCreatePayload, user: CurrentUser = Depends(require_permission("USER_WRITE")), db: Session = Depends(get_db)):
    exists = db.scalar(select(User).where(User.username == payload.username))
    if exists: raise AppError("用户名已存在")
    try:
        validate_password_strength(payload.password, payload.username)
    except ValueError as exc:
        raise AppError(str(exc)) from exc
    if user.role_code != "ADMIN" and payload.tenant_id not in (None, user.tenant_id): raise AppError("无权创建其他租户用户", 403)
    if user.role_code != "ADMIN" and payload.role_code == "ADMIN": raise AppError("无权创建超级管理员", 403)
    row = User(username=payload.username, password_hash=hash_password(payload.password), real_name=payload.real_name, role_code=payload.role_code, tenant_id=payload.tenant_id or 1, status=payload.status if payload.status is not None else 1, ai_enabled=payload.ai_enabled or 0)
    db.add(row); db.commit(); db.refresh(row)
    return ApiResponse.ok({"id": row.id, "username": row.username})

@router.put("/api/users/{user_id}")
def update_user(user_id: int, payload: UserUpdatePayload, user: CurrentUser = Depends(require_permission("USER_WRITE")), db: Session = Depends(get_db)):
    row = db.get(User, user_id)
    if row is None: raise AppError("用户不存在")
    if user.role_code != "ADMIN" and row.tenant_id != user.tenant_id: raise AppError("无权操作该用户", 403)
    if user.role_code != "ADMIN" and payload.tenant_id is not None and payload.tenant_id != user.tenant_id: raise AppError("无权转移其他租户", 403)
    if user.role_code != "ADMIN" and payload.role_code == "ADMIN": raise AppError("无权设置超级管理员", 403)
    if payload.real_name is not None: row.real_name = payload.real_name
    if payload.role_code is not None: row.role_code = payload.role_code
    if payload.tenant_id is not None: row.tenant_id = payload.tenant_id
    if payload.status is not None: row.status = payload.status
    if payload.ai_enabled is not None: row.ai_enabled = payload.ai_enabled
    db.commit(); return ApiResponse.ok(None)

@router.post("/api/users/{user_id}/reset-password")
def reset_password(user_id: int, user: CurrentUser = Depends(require_permission("USER_WRITE")), db: Session = Depends(get_db)):
    row = db.get(User, user_id)
    if row is None: raise AppError("用户不存在")
    if user.role_code != "ADMIN" and row.tenant_id != user.tenant_id: raise AppError("无权操作该用户", 403)
    temporary_password = generate_strong_password()
    row.password_hash = hash_password(temporary_password); db.commit()
    return ApiResponse.ok({"password": temporary_password, "temporary": True})

@router.delete("/api/users/{user_id}")
def delete_user(user_id: int, user: CurrentUser = Depends(require_permission("USER_WRITE")), db: Session = Depends(get_db)):
    row = db.get(User, user_id)
    if row is None: raise AppError("用户不存在")
    if user.role_code != "ADMIN" and row.tenant_id != user.tenant_id: raise AppError("无权操作该用户", 403)
    if row.username == "admin": raise AppError("不能删除超级管理员")
    row.status = 0; db.commit(); return ApiResponse.ok(None)

@router.get("/api/admin/dashboard/summary")
def dashboard_summary(user: CurrentUser = Depends(require_permission("DASHBOARD")), db: Session = Depends(get_db)):
    return ApiResponse.ok(DashboardService(db, user).summary())
