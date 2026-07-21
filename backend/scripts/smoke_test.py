from __future__ import annotations

import os
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
os.environ.setdefault("JWT_SECRET", "question-bank-demo-secret-change-me-question-bank-demo-secret")
os.environ["SMOKE_TEST"] = "1"

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from app.core.security import hash_password
from app.db.session import get_db, Base
import app.models  # noqa: F401
from app.models import (
    FunctionPermission,
    KnowledgePoint,
    MenuItem,
    Notice,
    Paper,
    PaperQuestion,
    Question,
    QuestionBank,
    QuestionOption,
    Role,
    Tenant,
    User,
    UserQuestionBank,
)
from app.main import app


def build_sqlite():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )

    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=OFF")
        cursor.close()

    for table in Base.metadata.tables.values():
        for col in table.columns:
            tname = type(col.type).__name__
            if tname in {"MEDIUMTEXT", "TINYTEXT", "LONGTEXT"}:
                from sqlalchemy import Text

                col.type = Text()
            elif tname == "TINYINT":
                from sqlalchemy import Integer

                col.type = Integer()
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    return engine, SessionLocal


def seed(db):
    db.add(Tenant(id=1, code="DEFAULT", name="默认租户", status=1))
    for code, name in [("ADMIN", "超级管理员"), ("MANAGER", "授权管理员"), ("STUDENT", "考生")]:
        db.add(Role(id={'ADMIN':1,'MANAGER':2,'STUDENT':3}[code], code=code, name=name, status=1))
    for item in [
        ("QUESTION", "题目管理", "题库业务", "/admin/questions", 1),
        ("PAPER", "试卷管理", "题库业务", "/admin/papers", 2),
        ("NOTICE", "公告管理", "题库业务", "/admin/notices", 3),
        ("EXAM_TASK", "考试任务", "题库业务", "/admin/exam-tasks", 4),
        ("AI_CHAT", "AI对话", "AI能力", "/admin/ai-chat", 5),
        ("DASHBOARD", "数据看板", "题库业务", "/admin", 6),
        ("OPERATION_LOG", "操作日志", "系统管理", "/admin/operation-logs", 7),
        ("ROLE_MANAGE", "角色管理", "系统管理", "/admin/roles", 8),
        ("FUNCTION_MANAGE", "权限标识管理", "系统管理", "/admin/permission-codes", 9),
        ("MENU_MANAGE", "菜单管理", "系统管理", "/admin/menus", 10),
        ("TENANT_MANAGE", "租户管理", "系统管理", "/admin/tenants", 11),
    ]:
        db.add(
            FunctionPermission(
                id=item[4], code=item[0], name=item[1], module=item[2], path=item[3], sort_order=item[4], status=1
            )
        )
    db.add(
        MenuItem(
            id=1,
            parent_id=0,
            name="数据看板",
            path="/admin",
            component="admin/Dashboard",
            icon="el-icon-s-home",
            permission_code="DASHBOARD",
            menu_kind="MENU",
            menu_type="ADMIN",
            sort_order=1,
            status=1,
        )
    )
    db.add(
        MenuItem(
            id=101,
            parent_id=0,
            name="首页",
            path="/student",
            component="student/Home",
            icon="el-icon-house",
            permission_code="STUDENT_HOME",
            menu_kind="MENU",
            menu_type="STUDENT",
            sort_order=10,
            status=1,
        )
    )
    db.add(
        User(
            id=1,
            username="admin",
            password_hash=hash_password("123456"),
            real_name="管理员",
            role_code="ADMIN",
            tenant_id=1,
            status=1,
            ai_enabled=1,
            ai_use_personal_token=0,
        )
    )
    db.add(
        User(
            id=3,
            username="student",
            password_hash=hash_password("123456"),
            real_name="演示考生",
            role_code="STUDENT",
            tenant_id=1,
            status=1,
            ai_enabled=1,
            ai_use_personal_token=0,
        )
    )
    db.add(
        QuestionBank(
            id=1,
            tenant_id=1,
            owner_user_id=1,
            name="综合模拟题库",
            description="demo",
            status=1,
            sort_order=1,
        )
    )
    db.add(UserQuestionBank(id=1, user_id=1, bank_id=1, access_type="MANAGE"))
    db.add(UserQuestionBank(id=2, user_id=3, bank_id=1, access_type="VIEW"))
    db.add(KnowledgePoint(id=1, bank_id=1, parent_id=0, name="Java 基础", description="demo", sort_order=1))
    db.add(
        Question(
            id=1,
            bank_id=1,
            knowledge_point_id=1,
            type="SINGLE",
            title="Java 中用于表示键值对集合的接口是？",
            difficulty="EASY",
            score=Decimal("1"),
            correct_answer="B",
            analysis="Map",
            status=1,
        )
    )
    for i, (k, t) in enumerate([("A", "List"), ("B", "Map"), ("C", "Set"), ("D", "Queue")], start=1):
        db.add(QuestionOption(id=i, question_id=1, option_key=k, option_text=t, sort_order=i))
    db.add(
        Question(
            id=2,
            bank_id=1,
            knowledge_point_id=1,
            type="JUDGE",
            title="事务的 ACID 中 I 表示隔离性。",
            difficulty="EASY",
            score=Decimal("0.5"),
            correct_answer="正确",
            analysis="Isolation",
            status=1,
        )
    )
    db.add(Paper(id=1, bank_id=1, name="智能题库演示卷", duration_minutes=30, total_score=Decimal("1.5"), status=1))
    db.add(PaperQuestion(id=1, paper_id=1, question_id=1, score=Decimal("1"), sort_order=1))
    db.add(PaperQuestion(id=2, paper_id=1, question_id=2, score=Decimal("0.5"), sort_order=2))
    db.add(Notice(id=1, title="使用指南", content="<p>欢迎使用智能题库</p>", recommended=1, status=1, sort_order=1))
    db.commit()


def main():
    engine, SessionLocal = build_sqlite()
    db = SessionLocal()
    seed(db)

    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    import app.db.session as session_mod

    session_mod.SessionLocal = SessionLocal
    session_mod.engine = engine

    client = TestClient(app)
    results = []

    def check(name, cond, detail=""):
        ok = bool(cond)
        results.append((name, ok, detail))
        text = detail if isinstance(detail, str) else str(detail)
        print(("PASS" if ok else "FAIL"), name, text[:180])

    r = client.get("/health")
    check("health", r.status_code == 200 and r.json().get("status") == "ok", r.text)

    r = client.post("/api/auth/login", json={"username": "admin", "password": "123456"})
    body = r.json()
    check("login", r.status_code == 200 and body.get("success") and body.get("data", {}).get("token"), body)
    token = body["data"]["token"]
    headers = {"Authorization": "Bearer " + token}

    r = client.post("/api/auth/login", json={"username": "student", "password": "123456"})
    student_headers = {"Authorization": "Bearer " + r.json()["data"]["token"]}

    for path in [
        "/api/question-banks",
        "/api/knowledge-points",
        "/api/questions?current=1&size=10",
        "/api/papers",
        "/api/notices",
        "/api/admin/notices",
        "/api/options/roles",
        "/api/admin/roles",
        "/api/admin/functions",
        "/api/admin/menus",
        "/api/admin/tenants",
        "/api/admin/dashboard/summary",
        "/api/permissions/my",
        "/api/menus/my",
        "/api/admin/operation-logs?current=1&size=10",
        "/api/ai-chat/sessions",
    ]:
        rr = client.get(path, headers=headers)
        check("GET " + path, rr.status_code == 200 and rr.json().get("success") is True, rr.text)

    rr = client.get("/api/menus/my?type=STUDENT", headers=headers)
    filtered_menus = rr.json().get("data") or []
    check(
        "student menu type filter",
        rr.status_code == 200 and filtered_menus and all(item.get("menuType") == "STUDENT" for item in filtered_menus),
        rr.text,
    )

    rr = client.get("/api/practice/questions?knowledgePointId=1", headers=student_headers)
    check("practice questions", rr.status_code == 200 and rr.json().get("success"), rr.text)
    rr = client.get("/api/question-banks", headers=student_headers)
    student_banks = rr.json().get("data") or []
    check("tenant bank isolation", rr.status_code == 200 and [item.get("id") for item in student_banks] == [1], rr.text)
    rr = client.post(
        "/api/practice/submit",
        headers=student_headers,
        json={"questionId": 1, "userAnswer": "B", "durationSeconds": 3},
    )
    check("practice submit correct", rr.status_code == 200 and rr.json().get("data", {}).get("correct") is True, rr.text)

    rr = client.post("/api/exams/start?paperId=1", headers=student_headers)
    check("exam start", rr.status_code == 200 and rr.json().get("data", {}).get("examRecordId"), rr.text)
    exam_id = rr.json()["data"]["examRecordId"]
    rr = client.post(
        "/api/exams/" + str(exam_id) + "/submit",
        headers=student_headers,
        json={
            "answers": [
                {"questionId": 1, "userAnswer": "B"},
                {"questionId": 2, "userAnswer": "正确"},
            ],
            "durationSeconds": 10,
        },
    )
    check("exam submit", rr.status_code == 200 and rr.json().get("success"), rr.text)

    rr = client.post("/api/exams/start?paperId=1", headers=student_headers)
    partial_exam_id = rr.json()["data"]["examRecordId"]
    rr = client.post(
        "/api/exams/" + str(partial_exam_id) + "/submit",
        headers=student_headers,
        json={"answers": [{"questionId": 1, "userAnswer": "B"}, {"questionId": 1, "userAnswer": "B"}]},
    )
    partial_body = rr.json()
    partial_record = partial_body.get("data", {}).get("record") or {}
    check(
        "exam full-paper scoring",
        rr.status_code == 200
        and partial_body.get("success")
        and partial_record.get("totalScore") == 1.5
        and partial_record.get("score") == 1.0,
        rr.text,
    )

    rr = client.post("/api/exams/start?paperId=1", headers=student_headers)
    invalid_exam_id = rr.json()["data"]["examRecordId"]
    rr = client.post(
        "/api/exams/" + str(invalid_exam_id) + "/submit",
        headers=student_headers,
        json={"answers": [{"questionId": 999999, "userAnswer": "B"}]},
    )
    check("exam rejects foreign question", rr.status_code == 200 and rr.json().get("success") is False, rr.text)

    rr = client.post(
        "/api/papers/generate",
        headers=headers,
        json={"bankId": 1, "name": "冒烟组卷", "rules": {"SINGLE": 1, "JUDGE": 1}},
    )
    check("paper generate", rr.status_code == 200 and rr.json().get("success"), rr.text)

    rr = client.get("/api/questions/import-template", headers=headers)
    check("import template", rr.status_code == 200 and (rr.headers.get("content-type","").find("sheet")>=0 or len(rr.content) > 500), "bytes=" + str(len(rr.content)) + " ct=" + str(rr.headers.get("content-type")))

    rr = client.post(
        "/api/question-comments",
        headers=student_headers,
        json={"questionId": 1, "content": "这题不错", "visibility": "PUBLIC"},
    )
    comment_data = rr.json().get("data") or {}
    check(
        "comment create",
        rr.status_code == 200
        and rr.json().get("success")
        and comment_data.get("visibility") == "PUBLIC"
        and comment_data.get("username") == "student",
        rr.text,
    )
    rr = client.get("/api/question-comments?questionId=1", headers=student_headers)
    check("comment list", rr.status_code == 200 and isinstance(rr.json().get("data"), list), rr.text)

    rr = client.get("/api/admin/exam-tasks/candidates?paperId=1", headers=headers)
    check("exam task candidates", rr.status_code == 200 and rr.json().get("success"), rr.text)
    candidates = rr.json().get("data") or []
    user_ids = [c["id"] for c in candidates] or [3]
    rr = client.post(
        "/api/admin/exam-tasks",
        headers=headers,
        json={
            "paperId": 1,
            "name": "冒烟考试任务",
            "scheduleType": "PERMANENT",
            "maxAttempts": 2,
            "passScore": 1.0,
            "stopAfterPass": True,
            "userIds": user_ids,
        },
    )
    task_data = rr.json().get("data") or {}
    check(
        "exam task create",
        rr.status_code == 200
        and task_data.get("id")
        and task_data.get("passScore") == 1.0
        and bool(task_data.get("stopAfterPass")) is True,
        rr.text,
    )
    task_id = rr.json()["data"]["id"]
    rr = client.post("/api/admin/exam-tasks/" + str(task_id) + "/publish", headers=headers)
    check("exam task publish", rr.status_code == 200 and rr.json().get("success"), rr.text)
    rr = client.get("/api/exam-tasks/my", headers=student_headers)
    check(
        "my exam tasks",
        rr.status_code == 200 and any(x.get("id") == task_id for x in (rr.json().get("data") or [])),
        rr.text,
    )
    rr = client.post("/api/exam-tasks/" + str(task_id) + "/start", headers=student_headers)
    check("exam task start", rr.status_code == 200 and rr.json().get("data", {}).get("examRecordId"), rr.text)
    task_record_id = rr.json()["data"]["examRecordId"]
    rr = client.put(
        "/api/exam-tasks/records/" + str(task_record_id) + "/draft",
        headers=student_headers,
        json={"answers": [{"questionId": 1, "userAnswer": "B"}]},
    )
    check("exam task draft", rr.status_code == 200 and rr.json().get("success"), rr.text)
    rr = client.post("/api/exam-tasks/" + str(task_id) + "/start", headers=student_headers)
    resumed = rr.json().get("data") or {}
    check(
        "exam task draft recovery",
        rr.status_code == 200
        and resumed.get("examRecordId") == task_record_id
        and len(resumed.get("draftAnswers") or []) == 1,
        rr.text,
    )
    rr = client.post(
        "/api/exam-tasks/records/" + str(task_record_id) + "/submit",
        headers=student_headers,
        json={
            "answers": [
                {"questionId": 1, "userAnswer": "B"},
                {"questionId": 2, "userAnswer": "正确"},
            ],
            "durationSeconds": 12,
        },
    )
    check(
        "exam task submit",
        rr.status_code == 200 and rr.json().get("success"),
        rr.text,
    )
    rr = client.get("/api/exam-tasks/my", headers=student_headers)
    submitted_task = next((item for item in (rr.json().get("data") or []) if item.get("id") == task_id), {})
    check(
        "exam task pass and stop",
        submitted_task.get("assignmentStatus") == "PASSED" and submitted_task.get("available") is False,
        rr.text,
    )
    rr = client.get("/api/admin/exam-tasks/" + str(task_id) + "/report", headers=headers)
    report_data = rr.json().get("data") or {}
    check(
        "exam task report contract",
        rr.status_code == 200
        and all(
            key in report_data
            for key in ["task", "summary", "scoreDistribution", "trend", "knowledgeStats", "users", "records"]
        ),
        rr.text,
    )

    rr = client.post(
        "/api/ai-chat/sessions",
        headers=headers,
        json={"title": "冒烟对话", "sourceType": "LOCAL"},
    )
    check("ai chat create session", rr.status_code == 200 and rr.json().get("data", {}).get("id"), rr.text)
    session_id = rr.json()["data"]["id"]
    rr = client.post(
        "/api/ai-chat/messages",
        headers=headers,
        json={"sessionId": session_id, "content": "Java 集合", "sourceType": "LOCAL"},
    )
    check("ai chat send local", rr.status_code == 200 and rr.json().get("data", {}).get("assistantMessage"), rr.text)

    rr = client.post(
        "/api/ai-chat/messages/stream",
        headers=headers,
        json={"sessionId": session_id, "content": "Map", "sourceType": "LOCAL"},
    )
    text = rr.text
    check("ai chat sse local", rr.status_code == 200 and "data:" in text and "done" in text, text[:300])

    rr = client.post(
        "/api/questions/generate-ai",
        headers=headers,
        json={
            "requirement": "生成Java集合单选题",
            "count": 1,
            "bankId": 1,
            "knowledgePointId": 1,
            "type": "SINGLE",
        },
    )
    check("ai generate without key fails cleanly", rr.status_code == 200 and rr.json().get("success") is False, rr.text)

    # analysis video upload
    fake_mp4 = bytes([0, 0, 0, 0x18]) + b"ftypmp42" + bytes([0]) * 64
    rr = client.post(
        "/api/questions/analysis-video",
        headers=headers,
        files={"file": ("demo.mp4", fake_mp4, "video/mp4")},
        data={"durationSeconds": 3, "width": 640, "height": 360},
    )
    body = rr.json()
    check(
        "analysis video upload",
        rr.status_code == 200 and body.get("success") and (body.get("data") or {}).get("url", "").startswith("/api/public/media/question-analysis/"),
        body,
    )

    # force submit overdue exam task record
    rr = client.post(
        "/api/admin/exam-tasks",
        headers=headers,
        json={
            "name": "force-submit-task",
            "paperId": 1,
            "userIds": [3],
            "scheduleType": "PERMANENT",
            "maxAttempts": 2,
            "resultPublishType": "IMMEDIATE",
        },
    )
    check("force task create", rr.status_code == 200 and rr.json().get("data", {}).get("id"), rr.text)
    force_task_id = rr.json()["data"]["id"]
    rr = client.post("/api/admin/exam-tasks/" + str(force_task_id) + "/publish", headers=headers)
    check("force task publish", rr.status_code == 200 and rr.json().get("success"), rr.text)
    rr = client.post("/api/exam-tasks/" + str(force_task_id) + "/start", headers=student_headers)
    check("force task start", rr.status_code == 200 and rr.json().get("data", {}).get("examRecordId"), rr.text)
    force_record_id = rr.json()["data"]["examRecordId"]
    rr = client.put(
        "/api/exam-tasks/records/" + str(force_record_id) + "/draft",
        headers=student_headers,
        json={"answers": [{"questionId": 1, "userAnswer": "B"}]},
    )
    check("force task draft", rr.status_code == 200 and rr.json().get("success"), rr.text)
    from datetime import datetime, timedelta
    from app.models import ExamRecord, Paper
    rec = db.get(ExamRecord, force_record_id)
    paper = db.get(Paper, rec.paper_id)
    rec.start_time = datetime.now() - timedelta(minutes=int(paper.duration_minutes or 30) + 1)
    db.commit()
    from app.services.exam_task_service import ExamTaskScheduler
    count = ExamTaskScheduler(db).scan_and_force_submit_timeouts()
    rec2 = db.get(ExamRecord, force_record_id)
    check(
        "force submit scan",
        count >= 1 and rec2 is not None and rec2.submit_time is not None and int(rec2.forced_submit or 0) == 1,
        {"count": count, "submit_time": str(getattr(rec2, "submit_time", None)), "forced": getattr(rec2, "forced_submit", None)},
    )


    for path in [
        "/api/wrong-questions",
        "/api/recommendations/next-practice",
        "/api/statistics/student-overview",
    ]:
        rr = client.get(path, headers=student_headers)
        check("GET " + path, rr.status_code == 200 and rr.json().get("success") is True, rr.text)

    failed = [x for x in results if not x[1]]
    print("")
    print("==== SUMMARY ====")
    print("total=%s pass=%s fail=%s" % (len(results), len(results) - len(failed), len(failed)))
    for name, ok, detail in failed:
        print("FAILED:", name, detail)
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
