from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.deps import CurrentUser, get_current_user
from app.core.response import ApiResponse
from app.db.session import get_db
from app.schemas.common import ExamSubmitRequest, SubmitAnswerRequest
from app.services.business_services import ExamService, PracticeService, RecommendationService, StatisticsService, WrongQuestionService
from app.services.permission_service import PermissionService

router = APIRouter(tags=["student"])

@router.get("/api/practice/questions")
def practice_questions(knowledgePointId: Optional[int] = None, bankId: Optional[int] = None, limit: int = 20, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(PracticeService(db, user).list_practice_questions(knowledgePointId, bankId, limit))

@router.post("/api/practice/submit")
def practice_submit(payload: SubmitAnswerRequest, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(PracticeService(db, user).submit(payload.question_id, payload.user_answer, payload.duration_seconds or 0))

@router.post("/api/exams/start")
def exam_start(paperId: int = Query(...), user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(ExamService(db, user).start(paperId))

@router.get("/api/exams/records")
def exam_records(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(ExamService(db, user).records())

@router.delete("/api/exams/records/{exam_id}")
def delete_exam_record(exam_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    ExamService(db, user).delete_record(exam_id); return ApiResponse.ok(None)

@router.delete("/api/exams/records")
def clear_exam_records(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    ExamService(db, user).clear_records(); return ApiResponse.ok(None)

@router.post("/api/exams/{exam_id}/submit")
def exam_submit(exam_id: int, payload: ExamSubmitRequest, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    answers = [{"question_id": a.question_id, "user_answer": a.user_answer, "duration_seconds": a.duration_seconds or 0} for a in payload.answers]
    return ApiResponse.ok(ExamService(db, user).submit(exam_id, answers, payload.duration_seconds or 0))

@router.get("/api/exams/{exam_id}/review")
def exam_review(exam_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(ExamService(db, user).review(exam_id))

@router.get("/api/wrong-questions")
def wrong_list(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(WrongQuestionService(db, user).list_items())

@router.get("/api/wrong-questions/{wrong_id}")
def wrong_detail(wrong_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(WrongQuestionService(db, user).detail(wrong_id))

@router.post("/api/wrong-questions/questions/{question_id}")
def wrong_add(question_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    WrongQuestionService(db, user).add_question(question_id); return ApiResponse.ok(None)

@router.post("/api/wrong-questions/{wrong_id}/mastered")
def wrong_mastered(wrong_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    WrongQuestionService(db, user).mark_mastered(wrong_id); return ApiResponse.ok(None)

@router.delete("/api/wrong-questions/{wrong_id}")
def wrong_delete(wrong_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    WrongQuestionService(db, user).delete_one(wrong_id); return ApiResponse.ok(None)

@router.delete("/api/wrong-questions")
def wrong_clear(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    WrongQuestionService(db, user).clear(); return ApiResponse.ok(None)

@router.get("/api/recommendations/next-practice")
def recommendations(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(RecommendationService(db, user).next_practice())

@router.get("/api/statistics/student-overview")
def student_overview(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(StatisticsService(db, user).student_overview())

@router.get("/api/permissions/my")
def my_permissions(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    service = PermissionService(db)
    return ApiResponse.ok({
        "permissionCodes": service.function_codes(user.role_code),
        "codes": service.function_codes(user.role_code),
        "adminWorkspace": service.has_workspace(user.role_code, "ADMIN"),
        "studentWorkspace": service.has_workspace(user.role_code, "STUDENT"),
    })

@router.get("/api/menus/my")
def my_menus(type: str | None = None, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(PermissionService(db).menus_for_role(user.role_code, type))
