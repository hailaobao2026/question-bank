from typing import Any, Optional
from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session
from app.core.deps import CurrentUser, get_current_user, require_permission
from app.core.response import ApiResponse
from app.db.session import get_db
from app.services.ai_service import AiService
from app.services.comment_service import CommentService
from app.services.exam_task_service import ExamTaskService
from app.services.import_export_service import ImportExportService
from app.services.paper_generate_service import PaperGenerateService
from app.services.media_storage_service import MediaStorageService
from app.services.p0_services import NoticeService, SystemManageService
from app.utils.paging import parse_optional_int, parse_optional_str

router = APIRouter(tags=["p0"])

# -------- auth ai token --------
@router.get("/api/auth/ai-token")
def ai_token_status(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(AiService(db, user).token_status())

@router.post("/api/auth/ai-token")
def save_ai_token(payload: dict, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(AiService(db, user).save_token(payload.get("apiKey") or payload.get("token") or "", bool(payload.get("agree") or payload.get("accepted"))))

@router.delete("/api/auth/ai-token")
def clear_ai_token(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(AiService(db, user).clear_token())

# -------- AI --------
@router.post("/api/ai/question-answer")
def ai_question_answer(payload: dict, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    qid = payload.get("questionId") or payload.get("question_id")
    return ApiResponse.ok(AiService(db, user).answer_question(int(qid)))

@router.post("/api/ai/score-analysis")
def ai_score_analysis(payload: dict, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    rid = payload.get("examRecordId") or payload.get("exam_record_id")
    return ApiResponse.ok(AiService(db, user).analyze_score(int(rid)))

# -------- notices --------
@router.get("/api/notices")
def notices(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(NoticeService(db).visible_list())

@router.get("/api/notices/{notice_id}")
def notice_detail(notice_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(NoticeService(db).visible_detail(notice_id))

@router.get("/api/admin/notices")
def admin_notices(title: Optional[str] = None, status: Optional[int] = None, recommended: Optional[int] = None, current: Optional[int] = None, size: Optional[int] = None, user: CurrentUser = Depends(require_permission("NOTICE")), db: Session = Depends(get_db)):
    return ApiResponse.ok(NoticeService(db).admin_list(title, status, recommended, current, size))

@router.post("/api/admin/notices")
def create_notice(payload: dict, user: CurrentUser = Depends(require_permission("NOTICE")), db: Session = Depends(get_db)):
    return ApiResponse.ok(NoticeService(db).create(payload))

@router.put("/api/admin/notices/{notice_id}")
def update_notice(notice_id: int, payload: dict, user: CurrentUser = Depends(require_permission("NOTICE")), db: Session = Depends(get_db)):
    return ApiResponse.ok(NoticeService(db).update(notice_id, payload))

@router.delete("/api/admin/notices/{notice_id}")
def delete_notice(notice_id: int, user: CurrentUser = Depends(require_permission("NOTICE")), db: Session = Depends(get_db)):
    NoticeService(db).delete(notice_id); return ApiResponse.ok(None)

# -------- options --------
@router.get("/api/options/roles")
def option_roles(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(SystemManageService(db).role_options())

@router.get("/api/options/functions")
def option_functions(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(SystemManageService(db).function_options())

@router.get("/api/options/tenants")
def option_tenants(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(SystemManageService(db).tenant_options())

# -------- roles/functions/menus/tenants/logs --------
@router.get("/api/admin/roles")
def list_roles(code: Optional[str] = None, name: Optional[str] = None, status: Optional[int] = None, current: Optional[int] = None, size: Optional[int] = None, user: CurrentUser = Depends(require_permission("ROLE_MANAGE")), db: Session = Depends(get_db)):
    return ApiResponse.ok(SystemManageService(db).list_roles(code, name, status, current, size))

@router.post("/api/admin/roles")
def create_role(payload: dict, user: CurrentUser = Depends(require_permission("ROLE_MANAGE")), db: Session = Depends(get_db)):
    return ApiResponse.ok(SystemManageService(db).save_role(payload))

@router.put("/api/admin/roles/{role_id}")
def update_role(role_id: int, payload: dict, user: CurrentUser = Depends(require_permission("ROLE_MANAGE")), db: Session = Depends(get_db)):
    return ApiResponse.ok(SystemManageService(db).save_role(payload, role_id))

@router.delete("/api/admin/roles/{role_id}")
def delete_role(role_id: int, user: CurrentUser = Depends(require_permission("ROLE_MANAGE")), db: Session = Depends(get_db)):
    SystemManageService(db).delete_role(role_id); return ApiResponse.ok(None)

@router.get("/api/admin/functions")
def list_functions(code: Optional[str] = None, name: Optional[str] = None, module: Optional[str] = None, current: Optional[int] = None, size: Optional[int] = None, user: CurrentUser = Depends(require_permission("FUNCTION_MANAGE")), db: Session = Depends(get_db)):
    return ApiResponse.ok(SystemManageService(db).list_functions(code, name, module, current, size))

@router.post("/api/admin/functions")
def create_function(payload: dict, user: CurrentUser = Depends(require_permission("FUNCTION_MANAGE")), db: Session = Depends(get_db)):
    return ApiResponse.ok(SystemManageService(db).save_function(payload))

@router.put("/api/admin/functions/{fn_id}")
def update_function(fn_id: int, payload: dict, user: CurrentUser = Depends(require_permission("FUNCTION_MANAGE")), db: Session = Depends(get_db)):
    return ApiResponse.ok(SystemManageService(db).save_function(payload, fn_id))

@router.delete("/api/admin/functions/{fn_id}")
def delete_function(fn_id: int, user: CurrentUser = Depends(require_permission("FUNCTION_MANAGE")), db: Session = Depends(get_db)):
    SystemManageService(db).delete_function(fn_id); return ApiResponse.ok(None)

@router.get("/api/admin/menus")
def list_menus(user: CurrentUser = Depends(require_permission("MENU_MANAGE")), db: Session = Depends(get_db)):
    return ApiResponse.ok(SystemManageService(db).list_menus())

@router.post("/api/admin/menus")
def create_menu(payload: dict, user: CurrentUser = Depends(require_permission("MENU_MANAGE")), db: Session = Depends(get_db)):
    return ApiResponse.ok(SystemManageService(db).save_menu(payload))

@router.put("/api/admin/menus/{menu_id}")
def update_menu(menu_id: int, payload: dict, user: CurrentUser = Depends(require_permission("MENU_MANAGE")), db: Session = Depends(get_db)):
    return ApiResponse.ok(SystemManageService(db).save_menu(payload, menu_id))

@router.delete("/api/admin/menus/{menu_id}")
def delete_menu(menu_id: int, user: CurrentUser = Depends(require_permission("MENU_MANAGE")), db: Session = Depends(get_db)):
    SystemManageService(db).delete_menu(menu_id); return ApiResponse.ok(None)

@router.get("/api/admin/tenants")
def list_tenants(keyword: Optional[str] = None, status: Optional[int] = None, current: Optional[int] = None, size: Optional[int] = None, user: CurrentUser = Depends(require_permission("TENANT_MANAGE")), db: Session = Depends(get_db)):
    return ApiResponse.ok(SystemManageService(db).list_tenants(keyword, status, current, size))

@router.post("/api/admin/tenants")
def create_tenant(payload: dict, user: CurrentUser = Depends(require_permission("TENANT_MANAGE")), db: Session = Depends(get_db)):
    return ApiResponse.ok(SystemManageService(db).save_tenant(payload))

@router.put("/api/admin/tenants/{tenant_id}")
def update_tenant(tenant_id: int, payload: dict, user: CurrentUser = Depends(require_permission("TENANT_MANAGE")), db: Session = Depends(get_db)):
    return ApiResponse.ok(SystemManageService(db).save_tenant(payload, tenant_id))

@router.delete("/api/admin/tenants/{tenant_id}")
def delete_tenant(tenant_id: int, user: CurrentUser = Depends(require_permission("TENANT_MANAGE")), db: Session = Depends(get_db)):
    SystemManageService(db).delete_tenant(tenant_id); return ApiResponse.ok(None)

@router.get("/api/admin/operation-logs")
def operation_logs(username: Optional[str] = None, module: Optional[str] = None, method: Optional[str] = None, success: Optional[int] = None, current: Optional[int] = 1, size: Optional[int] = 10, user: CurrentUser = Depends(require_permission("OPERATION_LOG")), db: Session = Depends(get_db)):
    return ApiResponse.ok(SystemManageService(db, user).list_logs(username, module, method, success, current, size))

# -------- import/export/paper generate --------
@router.post("/api/questions/analysis-video")
async def upload_analysis_video(
    file: UploadFile = File(...),
    durationSeconds: Optional[int] = Form(default=None),
    width: Optional[int] = Form(default=None),
    height: Optional[int] = Form(default=None),
    user: CurrentUser = Depends(require_permission("QUESTION")),
    db: Session = Depends(get_db),
):
    import io
    chunks = []; total = 0
    while True:
        chunk = await file.read(1024 * 1024)
        if not chunk: break
        total += len(chunk)
        if total > 20 * 1024 * 1024: raise AppError("解析视频不能超过20MB")
        chunks.append(chunk)
    data = b"".join(chunks)
    stored = MediaStorageService().store_question_analysis_video(
        filename=file.filename or "",
        content_type=file.content_type,
        size=len(data),
        stream=io.BytesIO(data),
        duration_seconds=durationSeconds,
        width=width,
        height=height,
    )
    return ApiResponse.ok(stored.to_dict())

@router.get("/api/questions/import-template")
def import_template(user: CurrentUser = Depends(require_permission("QUESTION")), db: Session = Depends(get_db)):
    data = ImportExportService(db, user).write_template_bytes()
    return Response(content=data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": "attachment; filename=question-import-template.xlsx"})

@router.post("/api/questions/import")
async def import_questions(file: UploadFile = File(...), bankId: Optional[int] = Form(default=None), user: CurrentUser = Depends(require_permission("QUESTION")), db: Session = Depends(get_db)):
    chunks = []; total = 0
    while True:
        chunk = await file.read(1024 * 1024)
        if not chunk: break
        total += len(chunk)
        if total > 10 * 1024 * 1024: raise AppError("导入文件不能超过10MB")
        chunks.append(chunk)
    content = b"".join(chunks)
    result = ImportExportService(db, user).import_file(file.filename or "import.xlsx", content, bankId)
    return ApiResponse.ok(result)

@router.get("/api/admin/export/{module}")
def export_module(module: str, user: CurrentUser = Depends(require_permission("DASHBOARD")), db: Session = Depends(get_db)):
    data = ImportExportService(db, user).export_module(module)
    return Response(content=data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": f"attachment; filename={module}.xlsx"})

@router.post("/api/papers/generate")
def generate_paper(payload: dict, user: CurrentUser = Depends(require_permission("PAPER")), db: Session = Depends(get_db)):
    return ApiResponse.ok(PaperGenerateService(db, user).generate(payload))

@router.post("/api/papers/generate-ai")
def generate_paper_ai(payload: dict, user: CurrentUser = Depends(require_permission("PAPER")), db: Session = Depends(get_db)):
    return ApiResponse.ok(PaperGenerateService(db, user).generate_ai(payload))

# -------- comments --------
@router.get("/api/question-comments")
def list_comments(questionId: int = Query(...), user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(CommentService(db, user).list_by_question(questionId))

@router.post("/api/question-comments")
def create_comment(payload: dict, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(CommentService(db, user).create(int(payload.get("questionId") or payload.get("question_id")), payload.get("content") or "", payload.get("visibility") or "PUBLIC"))

@router.put("/api/question-comments/{comment_id}/visibility")
def update_comment_visibility(comment_id: int, payload: dict, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(CommentService(db, user).update_visibility(comment_id, payload.get("visibility") or "PUBLIC"))

@router.delete("/api/question-comments/{comment_id}")
def delete_comment(comment_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    CommentService(db, user).delete(comment_id); return ApiResponse.ok(None)

# -------- exam tasks --------
@router.get("/api/admin/exam-tasks")
def admin_exam_tasks(name: Optional[str] = None, status: Optional[Any] = None, current: Optional[Any] = None, size: Optional[Any] = None, user: CurrentUser = Depends(require_permission("EXAM_TASK")), db: Session = Depends(get_db)):
    return ApiResponse.ok(ExamTaskService(db, user).admin_list(parse_optional_str(name), parse_optional_int(status), parse_optional_int(current), parse_optional_int(size)))

@router.get("/api/admin/exam-tasks/candidates")
def exam_task_candidates(paperId: Optional[Any] = None, user: CurrentUser = Depends(require_permission("EXAM_TASK")), db: Session = Depends(get_db)):
    paper_id = parse_optional_int(paperId)
    if paper_id is None:
        return ApiResponse.ok([])
    return ApiResponse.ok(ExamTaskService(db, user).candidates(paper_id))

@router.get("/api/admin/exam-tasks/{task_id}")
def admin_exam_task_detail(task_id: int, user: CurrentUser = Depends(require_permission("EXAM_TASK")), db: Session = Depends(get_db)):
    return ApiResponse.ok(ExamTaskService(db, user).admin_detail(task_id))

@router.post("/api/admin/exam-tasks")
def create_exam_task(payload: dict, user: CurrentUser = Depends(require_permission("EXAM_TASK")), db: Session = Depends(get_db)):
    return ApiResponse.ok(ExamTaskService(db, user).save(payload))

@router.put("/api/admin/exam-tasks/{task_id}")
def update_exam_task(task_id: int, payload: dict, user: CurrentUser = Depends(require_permission("EXAM_TASK")), db: Session = Depends(get_db)):
    return ApiResponse.ok(ExamTaskService(db, user).save(payload, task_id))

@router.post("/api/admin/exam-tasks/{task_id}/publish")
def publish_exam_task(task_id: int, user: CurrentUser = Depends(require_permission("EXAM_TASK")), db: Session = Depends(get_db)):
    return ApiResponse.ok(ExamTaskService(db, user).publish(task_id))

@router.post("/api/admin/exam-tasks/{task_id}/close")
def close_exam_task(task_id: int, user: CurrentUser = Depends(require_permission("EXAM_TASK")), db: Session = Depends(get_db)):
    return ApiResponse.ok(ExamTaskService(db, user).close(task_id))

@router.delete("/api/admin/exam-tasks/{task_id}")
def delete_exam_task(task_id: int, user: CurrentUser = Depends(require_permission("EXAM_TASK")), db: Session = Depends(get_db)):
    ExamTaskService(db, user).delete(task_id); return ApiResponse.ok(None)

@router.get("/api/admin/exam-tasks/{task_id}/report")
def exam_task_report(task_id: int, user: CurrentUser = Depends(require_permission("EXAM_TASK")), db: Session = Depends(get_db)):
    return ApiResponse.ok(ExamTaskService(db, user).report(task_id))

@router.post("/api/admin/exam-tasks/{task_id}/ai-report")
def exam_task_ai_report(task_id: int, user: CurrentUser = Depends(require_permission("EXAM_TASK")), db: Session = Depends(get_db)):
    return ApiResponse.ok(ExamTaskService(db, user).generate_ai_report(task_id))

@router.get("/api/exam-tasks/my")
def my_exam_tasks(markRead: bool = False, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(ExamTaskService(db, user).my_tasks(markRead))

@router.post("/api/exam-tasks/{task_id}/start")
def start_exam_task(task_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(ExamTaskService(db, user).start(task_id))

@router.post("/api/exam-tasks/records/{record_id}/submit")
def submit_exam_task(record_id: int, payload: dict, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    answers = payload.get("answers") or []
    return ApiResponse.ok(ExamTaskService(db, user).submit(record_id, answers, int(payload.get("durationSeconds") or payload.get("duration_seconds") or 0)))

@router.put("/api/exam-tasks/records/{record_id}/draft")
def draft_exam_task(record_id: int, payload: dict, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    answers = payload.get("answers") or []
    return ApiResponse.ok(ExamTaskService(db, user).save_draft(record_id, answers))

@router.get("/api/exam-tasks/records/{record_id}/review")
def review_exam_task(record_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(ExamTaskService(db, user).review(record_id))
