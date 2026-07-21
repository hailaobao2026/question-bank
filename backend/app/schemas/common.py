from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class CamelModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True, from_attributes=True)


class LoginRequest(CamelModel):
    username: str
    password: str


class ChangePasswordRequest(CamelModel):
    old_password: str = Field(alias="oldPassword")
    new_password: str = Field(alias="newPassword")


class UpdateProfileRequest(CamelModel):
    real_name: Optional[str] = Field(default=None, alias="realName")
    avatar_url: Optional[str] = Field(default=None, alias="avatarUrl")


class SubmitAnswerRequest(CamelModel):
    question_id: int = Field(alias="questionId")
    user_answer: Optional[str] = Field(default=None, alias="userAnswer")
    duration_seconds: Optional[int] = Field(default=0, alias="durationSeconds")


class ExamSubmitAnswerItem(CamelModel):
    question_id: int = Field(alias="questionId")
    user_answer: Optional[str] = Field(default=None, alias="userAnswer")
    duration_seconds: Optional[int] = Field(default=0, alias="durationSeconds")


class ExamSubmitRequest(CamelModel):
    answers: List[ExamSubmitAnswerItem] = Field(default_factory=list)
    duration_seconds: Optional[int] = Field(default=0, alias="durationSeconds")


class KnowledgePointPayload(CamelModel):
    bank_id: Optional[int] = Field(default=1, alias="bankId")
    parent_id: Optional[int] = Field(default=0, alias="parentId")
    name: str
    description: Optional[str] = None
    sort_order: Optional[int] = Field(default=0, alias="sortOrder")


class QuestionOptionPayload(CamelModel):
    option_key: str = Field(alias="optionKey")
    option_text: str = Field(alias="optionText")
    sort_order: Optional[int] = Field(default=0, alias="sortOrder")


class QuestionPayload(CamelModel):
    bank_id: Optional[int] = Field(default=1, alias="bankId")
    knowledge_point_id: int = Field(alias="knowledgePointId")
    type: str
    title: str
    difficulty: str = "EASY"
    score: Optional[float] = 1.0
    correct_answer: str = Field(alias="correctAnswer")
    analysis: Optional[str] = None
    status: Optional[int] = 1
    options: Optional[List[QuestionOptionPayload]] = None


class PaperPayload(CamelModel):
    bank_id: Optional[int] = Field(default=1, alias="bankId")
    name: str
    duration_minutes: Optional[int] = Field(default=45, alias="durationMinutes")
    total_score: Optional[float] = Field(default=0, alias="totalScore")
    status: Optional[int] = 1
    question_ids: Optional[List[int]] = Field(default=None, alias="questionIds")


class UserCreatePayload(CamelModel):
    username: str
    password: str
    real_name: Optional[str] = Field(default=None, alias="realName")
    role_code: str = Field(alias="roleCode")
    tenant_id: Optional[int] = Field(default=1, alias="tenantId")
    status: Optional[int] = 1
    ai_enabled: Optional[int] = Field(default=0, alias="aiEnabled")


class UserUpdatePayload(CamelModel):
    real_name: Optional[str] = Field(default=None, alias="realName")
    role_code: Optional[str] = Field(default=None, alias="roleCode")
    tenant_id: Optional[int] = Field(default=None, alias="tenantId")
    status: Optional[int] = None
    ai_enabled: Optional[int] = Field(default=None, alias="aiEnabled")


class QuestionBankPayload(CamelModel):
    name: str
    description: Optional[str] = None
    status: Optional[int] = 1
    sort_order: Optional[int] = Field(default=0, alias="sortOrder")
    tenant_id: Optional[int] = Field(default=1, alias="tenantId")


class BankAuthorizePayload(CamelModel):
    bank_ids: List[int] = Field(default_factory=list, alias="bankIds")
    access_type: str = Field(default="VIEW", alias="accessType")
