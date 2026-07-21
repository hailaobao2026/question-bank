from __future__ import annotations
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.deps import AppError, CurrentUser
from app.models import Question, QuestionComment, User
from app.services.bank_access_service import QuestionBankAccessService

class CommentService:
    def __init__(self, db: Session, user: CurrentUser):
        self.db = db; self.user = user
    def list_by_question(self, question_id: int):
        question = self.db.get(Question, question_id)
        if question is None: raise AppError("题目不存在")
        QuestionBankAccessService(self.db, self.user).require_bank(question.bank_id)
        rows = self.db.scalars(select(QuestionComment).where(QuestionComment.question_id == question_id).order_by(QuestionComment.id.desc()).limit(200)).all()
        result = []
        for r in rows:
            if r.visibility != "PUBLIC" and r.user_id != self.user.id and self.user.role_code not in {"ADMIN", "MANAGER"}:
                continue
            result.append(self._ser(r))
        return result
    def create(self, question_id: int, content: str, visibility: str = "PUBLIC"):
        content = (content or "").strip()
        if not content: raise AppError("评论不能为空")
        if len(content) > 500: raise AppError("评论不能超过500字")
        question = self.db.get(Question, question_id)
        if question is None: raise AppError("题目不存在")
        QuestionBankAccessService(self.db, self.user).require_bank(question.bank_id)
        value = (visibility or "PUBLIC").upper()
        if value not in {"PUBLIC", "PRIVATE"}: raise AppError("评论可见范围不正确")
        row = QuestionComment(question_id=question_id, user_id=self.user.id, content=content, visibility=value)
        self.db.add(row); self.db.commit(); self.db.refresh(row); return self._ser(row)
    def update_visibility(self, comment_id: int, visibility: str):
        row = self.db.get(QuestionComment, comment_id)
        if row is None or row.user_id != self.user.id: raise AppError("评论不存在或无权操作")
        value = (visibility or "PUBLIC").upper()
        if value not in {"PUBLIC", "PRIVATE"}: raise AppError("评论可见范围不正确")
        row.visibility = value; self.db.commit(); self.db.refresh(row); return self._ser(row)
    def delete(self, comment_id: int):
        row = self.db.get(QuestionComment, comment_id)
        if row is None: return
        if row.user_id != self.user.id and self.user.role_code != "ADMIN": raise AppError("无权删除该评论")
        self.db.delete(row); self.db.commit()

    def _ser(self, row: QuestionComment):
        account = self.db.get(User, row.user_id)
        return {"id": row.id, "questionId": row.question_id, "userId": row.user_id, "username": account.username if account else "", "realName": account.real_name if account else "", "content": row.content, "visibility": row.visibility, "createdAt": row.created_at.isoformat(sep=" ") if row.created_at else None, "mine": row.user_id == self.user.id}
