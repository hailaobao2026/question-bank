from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import BigInteger, DateTime, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.mysql import MEDIUMTEXT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base

# SQLite needs Integer autoincrement; MySQL keeps BIGINT
PK_TYPE = BigInteger().with_variant(Integer, "sqlite")


class Tenant(Base):
    __tablename__ = "tenant"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[int] = mapped_column(TINYINT, default=1)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now())


class Role(Base):
    __tablename__ = "role"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(255))
    status: Mapped[int] = mapped_column(TINYINT, default=1)


class FunctionPermission(Base):
    __tablename__ = "function_permission"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    module: Mapped[str] = mapped_column(String(64), nullable=False)
    path: Mapped[Optional[str]] = mapped_column(String(255))
    description: Mapped[Optional[str]] = mapped_column(String(255))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[int] = mapped_column(TINYINT, default=1)


class MenuItem(Base):
    __tablename__ = "menu_item"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    parent_id: Mapped[int] = mapped_column(BigInteger, default=0)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    path: Mapped[str] = mapped_column(String(255), nullable=False)
    component: Mapped[Optional[str]] = mapped_column(String(255))
    icon: Mapped[Optional[str]] = mapped_column(String(64))
    permission_code: Mapped[Optional[str]] = mapped_column(String(64))
    menu_kind: Mapped[str] = mapped_column(String(16), default="MENU")
    menu_type: Mapped[str] = mapped_column(String(32), default="ADMIN")
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[int] = mapped_column(TINYINT, default=1)


class RoleMenu(Base):
    __tablename__ = "role_menu"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    role_code: Mapped[str] = mapped_column(String(32), nullable=False)
    menu_id: Mapped[int] = mapped_column(BigInteger, nullable=False)


class RolePermission(Base):
    __tablename__ = "role_permission"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    role_code: Mapped[str] = mapped_column(String(32), nullable=False)
    function_code: Mapped[str] = mapped_column(String(64), nullable=False)


class User(Base):
    __tablename__ = "user"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    real_name: Mapped[Optional[str]] = mapped_column(String(64))
    avatar_url: Mapped[Optional[str]] = mapped_column(MEDIUMTEXT)
    role_code: Mapped[str] = mapped_column(String(32), nullable=False)
    tenant_id: Mapped[int] = mapped_column(BigInteger, default=1)
    status: Mapped[int] = mapped_column(TINYINT, default=1)
    ai_enabled: Mapped[int] = mapped_column(TINYINT, default=0)
    ai_use_personal_token: Mapped[int] = mapped_column(TINYINT, default=0)
    deepseek_token_encrypted: Mapped[Optional[str]] = mapped_column(String(1024))
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now())


class KnowledgePoint(Base):
    __tablename__ = "knowledge_point"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    bank_id: Mapped[int] = mapped_column(BigInteger, default=1)
    parent_id: Mapped[int] = mapped_column(BigInteger, default=0)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(255))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class QuestionBank(Base):
    __tablename__ = "question_bank"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    tenant_id: Mapped[int] = mapped_column(BigInteger, default=1)
    owner_user_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(255))
    status: Mapped[int] = mapped_column(TINYINT, default=1)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now())


class UserQuestionBank(Base):
    __tablename__ = "user_question_bank"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    bank_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    access_type: Mapped[str] = mapped_column(String(16), default="VIEW")
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now())


class Question(Base):
    __tablename__ = "question"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    bank_id: Mapped[int] = mapped_column(BigInteger, default=1)
    knowledge_point_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    type: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(MEDIUMTEXT, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(32), nullable=False)
    score: Mapped[Decimal] = mapped_column(Numeric(8, 2), default=Decimal("1.00"))
    correct_answer: Mapped[str] = mapped_column(MEDIUMTEXT, nullable=False)
    analysis: Mapped[Optional[str]] = mapped_column(MEDIUMTEXT)
    status: Mapped[int] = mapped_column(TINYINT, default=1)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now())


class QuestionOption(Base):
    __tablename__ = "question_option"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    question_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    option_key: Mapped[str] = mapped_column(String(8), nullable=False)
    option_text: Mapped[str] = mapped_column(String(500), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class Paper(Base):
    __tablename__ = "paper"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    bank_id: Mapped[int] = mapped_column(BigInteger, default=1)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=45)
    total_score: Mapped[Decimal] = mapped_column(Numeric(8, 2), default=Decimal("0.00"))
    status: Mapped[int] = mapped_column(TINYINT, default=1)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now())


class PaperQuestion(Base):
    __tablename__ = "paper_question"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    paper_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    question_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    score: Mapped[Decimal] = mapped_column(Numeric(8, 2), default=Decimal("1.00"))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class AnswerRecord(Base):
    __tablename__ = "answer_record"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    question_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    bank_id: Mapped[int] = mapped_column(BigInteger, default=1)
    exam_record_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    user_answer: Mapped[Optional[str]] = mapped_column(MEDIUMTEXT)
    correct: Mapped[int] = mapped_column(TINYINT, default=0)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    answered_at: Mapped[Optional[datetime]] = mapped_column(DateTime)


class WrongQuestion(Base):
    __tablename__ = "wrong_question"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    question_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    bank_id: Mapped[int] = mapped_column(BigInteger, default=1)
    mastered: Mapped[int] = mapped_column(TINYINT, default=0)
    wrong_count: Mapped[int] = mapped_column(Integer, default=1)
    last_wrong_at: Mapped[Optional[datetime]] = mapped_column(DateTime)


class ExamRecord(Base):
    __tablename__ = "exam_record"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    paper_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    bank_id: Mapped[int] = mapped_column(BigInteger, default=1)
    task_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    attempt_no: Mapped[Optional[int]] = mapped_column(Integer)
    forced_submit: Mapped[int] = mapped_column(TINYINT, default=0)
    score: Mapped[Decimal] = mapped_column(Numeric(8, 2), default=Decimal("0.00"))
    total_score: Mapped[Decimal] = mapped_column(Numeric(8, 2), default=Decimal("0.00"))
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    start_time: Mapped[Optional[datetime]] = mapped_column(DateTime)
    submit_time: Mapped[Optional[datetime]] = mapped_column(DateTime)


class RecommendationRecord(Base):
    __tablename__ = "recommendation_record"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    knowledge_point_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    reason: Mapped[Optional[str]] = mapped_column(String(255))
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now())


class Notice(Base):
    __tablename__ = "notice"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(128), nullable=False)
    content: Mapped[str] = mapped_column(MEDIUMTEXT, nullable=False)
    recommended: Mapped[int] = mapped_column(TINYINT, default=0)
    status: Mapped[int] = mapped_column(TINYINT, default=1)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class UserOperationLog(Base):
    __tablename__ = "user_operation_log"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    username: Mapped[Optional[str]] = mapped_column(String(64))
    role_code: Mapped[Optional[str]] = mapped_column(String(32))
    module: Mapped[Optional[str]] = mapped_column(String(64))
    action: Mapped[Optional[str]] = mapped_column(String(64))
    method: Mapped[Optional[str]] = mapped_column(String(16))
    uri: Mapped[Optional[str]] = mapped_column(String(255))
    query_string: Mapped[Optional[str]] = mapped_column(String(500))
    ip: Mapped[Optional[str]] = mapped_column(String(64))
    success: Mapped[int] = mapped_column(TINYINT, default=1)
    status_code: Mapped[Optional[int]] = mapped_column(Integer)
    duration_ms: Mapped[int] = mapped_column(BigInteger, default=0)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now())


class QuestionComment(Base):
    __tablename__ = "question_comment"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    question_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    tenant_id: Mapped[int] = mapped_column(BigInteger, default=1)
    content: Mapped[str] = mapped_column(String(500), nullable=False)
    visibility: Mapped[str] = mapped_column(String(16), default="PUBLIC")
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class ExamTask(Base):
    __tablename__ = "exam_task"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    tenant_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    bank_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    paper_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(500))
    schedule_type: Mapped[str] = mapped_column(String(20), default="PERMANENT")
    start_time: Mapped[Optional[datetime]] = mapped_column(DateTime)
    end_time: Mapped[Optional[datetime]] = mapped_column(DateTime)
    max_attempts: Mapped[int] = mapped_column(Integer, default=1)
    pass_score: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 2))
    stop_after_pass: Mapped[int] = mapped_column(TINYINT, default=1)
    result_publish_type: Mapped[str] = mapped_column(String(20), default="IMMEDIATE")
    notify_enabled: Mapped[int] = mapped_column(TINYINT, default=1)
    status: Mapped[int] = mapped_column(TINYINT, default=0)
    created_by: Mapped[int] = mapped_column(BigInteger, nullable=False)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime)


class ExamTaskUser(Base):
    __tablename__ = "exam_task_user"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    task_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="ASSIGNED")
    attempts_used: Mapped[int] = mapped_column(Integer, default=0)
    best_score: Mapped[Decimal] = mapped_column(Numeric(8, 2), default=Decimal("0"))
    best_record_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    assigned_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now())
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime)


class ExamTaskQuestionSnapshot(Base):
    __tablename__ = "exam_task_question_snapshot"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    task_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    original_question_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    knowledge_point_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    type: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(MEDIUMTEXT, nullable=False)
    options_json: Mapped[Optional[str]] = mapped_column(MEDIUMTEXT)
    correct_answer: Mapped[str] = mapped_column(MEDIUMTEXT, nullable=False)
    analysis: Mapped[Optional[str]] = mapped_column(MEDIUMTEXT)
    score: Mapped[Decimal] = mapped_column(Numeric(8, 2), default=Decimal("1"))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class ExamTaskAiReport(Base):
    __tablename__ = "exam_task_ai_report"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    task_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    content: Mapped[str] = mapped_column(MEDIUMTEXT, nullable=False)
    generated_by: Mapped[Optional[int]] = mapped_column(BigInteger)
    generated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now())


class AiChatSession(Base):
    __tablename__ = "ai_chat_session"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    title: Mapped[str] = mapped_column(String(128), nullable=False)
    source_type: Mapped[str] = mapped_column(String(16), default="MIXED")
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class AiChatMessage(Base):
    __tablename__ = "ai_chat_message"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    content: Mapped[str] = mapped_column(MEDIUMTEXT, nullable=False)
    reasoning_content: Mapped[Optional[str]] = mapped_column(MEDIUMTEXT)
    thinking_duration_ms: Mapped[int] = mapped_column(BigInteger, default=0)
    source_type: Mapped[str] = mapped_column(String(16), default="MIXED")
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime, server_default=func.now())
