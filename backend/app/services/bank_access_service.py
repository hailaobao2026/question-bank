from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import AppError, CurrentUser
from app.models import QuestionBank, UserQuestionBank


class QuestionBankAccessService:
    def __init__(self, db: Session, user: CurrentUser):
        self.db = db
        self.user = user

    def current_authorized_bank_ids(self, manage: bool = False) -> List[int]:
        if self.user.role_code == "ADMIN":
            rows = self.db.scalars(select(QuestionBank.id).where(QuestionBank.status == 1)).all()
            return list(rows)
        access_type = "MANAGE" if manage else "VIEW"
        rows = self.db.scalars(
            select(UserQuestionBank.bank_id).where(
                UserQuestionBank.user_id == self.user.id,
                UserQuestionBank.access_type.in_([access_type, "MANAGE"] if not manage else ["MANAGE"]),
            )
        ).all()
        return sorted(set(rows))

    def require_bank(self, bank_id: int, manage: bool = False) -> None:
        if bank_id is None:
            raise AppError("题库不存在")
        bank = self.db.get(QuestionBank, bank_id)
        if bank is None or bank.status != 1:
            raise AppError("题库不存在")
        if self.user.role_code != "ADMIN" and bank.tenant_id != self.user.tenant_id:
            raise AppError("无权访问该题库", 403)
        authorized = set(self.current_authorized_bank_ids(manage=manage))
        if bank_id not in authorized and self.user.role_code != "ADMIN":
            raise AppError("无权访问该题库", 403)
