from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from datetime import datetime
import time

from app.api.routes import auth, content, student, p0, ai_chat
from app.core.config import get_settings
from app.core.deps import AppError
from app.core.response import ApiResponse
from app.core.security import decode_access_token
from app.core.rate_limit import rate_limiter
from app.db.session import SessionLocal
from app.models import User, UserOperationLog
from app.services.exam_task_scheduler import start_exam_task_scheduler

settings = get_settings()
app = FastAPI(title=settings.app_name, version="1.1.0")

origins = settings.cors_origin_list
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins if origins != ["*"] else ["*"],
    allow_credentials=origins != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

upload_dir = Path(settings.upload_dir)
upload_dir.mkdir(parents=True, exist_ok=True)
(upload_dir / "question-analysis").mkdir(parents=True, exist_ok=True)
app.mount("/api/public/media", StaticFiles(directory=str(upload_dir)), name="media")

app.include_router(auth.router)
app.include_router(p0.router)
app.include_router(ai_chat.router)
app.include_router(content.router)
app.include_router(student.router)


def _module_name(uri: str) -> str:
    mapping = [
        ("/api/question-banks", "题库管理"),
        ("/api/knowledge-points", "知识点管理"),
        ("/api/questions", "题目管理"),
        ("/api/papers", "试卷管理"),
        ("/api/users", "用户管理"),
        ("/api/admin/roles", "角色管理"),
        ("/api/admin/functions", "权限标识管理"),
        ("/api/admin/menus", "菜单管理"),
        ("/api/admin/tenants", "租户管理"),
        ("/api/admin/notices", "公告管理"),
        ("/api/admin/exam-tasks", "考试任务"),
        ("/api/exam-tasks", "考试任务"),
        ("/api/exams", "模拟考试"),
        ("/api/practice", "章节练习"),
        ("/api/wrong-questions", "错题本"),
        ("/api/recommendations", "智能推荐"),
        ("/api/statistics", "成绩分析"),
        ("/api/ai", "AI功能"),
        ("/api/auth", "账号"),
    ]
    for prefix, name in mapping:
        if uri.startswith(prefix):
            return name
    return "系统"


def _action_name(method: str) -> str:
    method = (method or "").upper()
    return {"GET": "查看", "POST": "新增/提交", "PUT": "编辑", "DELETE": "删除"}.get(method, method)


@app.middleware("http")
async def operation_log_middleware(request: Request, call_next):
    import os
    if os.getenv("SMOKE_TEST") == "1":
        return await call_next(request)
    start = time.time()
    response = await call_next(request)
    try:
        uri = request.url.path
        if uri.startswith("/api/auth/login") or uri.startswith("/api/admin/operation-logs") or not uri.startswith("/api/"):
            return response
        auth = request.headers.get("Authorization") or ""
        if not auth.lower().startswith("bearer "):
            return response
        token = auth.split(" ", 1)[1].strip()
        payload = decode_access_token(token)
        user_id = int(payload.get("sub"))
        db = SessionLocal()
        try:
            user = db.get(User, user_id)
            if user is None:
                return response
            duration_ms = int((time.time() - start) * 1000)
            ip = request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or (request.client.host if request.client else "")
            db.add(UserOperationLog(
                user_id=user.id,
                tenant_id=user.tenant_id or 1,
                username=user.username,
                role_code=user.role_code,
                module=_module_name(uri),
                action=_action_name(request.method),
                method=request.method,
                uri=uri[:255],
                query_string=(str(request.url.query)[:500] if request.url.query else None),
                ip=(ip or "")[:64],
                success=1 if response.status_code < 400 else 0,
                status_code=response.status_code,
                duration_ms=duration_ms,
                created_at=datetime.now(),
            ))
            db.commit()
        finally:
            db.close()
    except Exception:
        pass
    return response


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    if request.method == "OPTIONS":
        return await call_next(request)
    path = request.url.path
    client_ip = request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or (request.client.host if request.client else "unknown")
    if path == "/api/auth/login":
        limit, window = 10, 60
    elif path.startswith("/api/ai") or path.startswith("/api/questions/generate-ai"):
        limit, window = 30, 60
    elif path in {"/api/questions/import", "/api/questions/analysis-video"}:
        limit, window = 10, 60
    else:
        limit, window = 300, 60
    if not rate_limiter.allow(f"{client_ip}:{path}", limit, window):
        return JSONResponse(status_code=429, content=ApiResponse.fail("请求过于频繁，请稍后再试").model_dump())
    return await call_next(request)


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError):
    status = exc.status_code if exc.status_code in (401, 403) else 200
    return JSONResponse(status_code=status, content=ApiResponse.fail(exc.message).model_dump())


@app.exception_handler(Exception)
async def unhandled_error_handler(_: Request, exc: Exception):
    message = str(exc) if str(exc) else exc.__class__.__name__
    return JSONResponse(status_code=200, content=ApiResponse.fail(f"系统异常：{message}").model_dump())


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.app_name}


@app.get("/")
def root():
    return ApiResponse.ok({
        "name": settings.app_name,
        "docs": "/docs",
        "health": "/health",
        "version": "1.2.0-ai",
    })

@app.on_event("startup")
def _startup_force_submit_scheduler():
    settings.validate_runtime_security()
    start_exam_task_scheduler(60)
