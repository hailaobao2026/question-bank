from __future__ import annotations

from typing import Optional

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import AppError, CurrentUser
from app.models import ExamRecord, Question, User
from app.services.bank_access_service import QuestionBankAccessService
from app.utils.token_crypto import decrypt_token


AI_DISCLAIMER = (
    "AI 生成内容仅供学习参考，可能存在错误或遗漏，不构成考试结论或专业建议。"
    "使用个人 Token 产生的费用由 DeepSeek 账户持有人承担，请勿提交密码、身份证号等敏感信息。"
)


class AiService:
    def __init__(self, db: Session, user: CurrentUser):
        self.db = db
        self.user = user
        self.settings = get_settings()

    def token_status(self) -> dict:
        u = self.db.get(User, self.user.id)
        if u is None:
            raise AppError("用户不存在")
        return {
            "provider": "DeepSeek",
            "aiEnabled": bool(u.ai_enabled),
            "personalMode": bool(u.ai_use_personal_token),
            "configured": bool(u.deepseek_token_encrypted),
            "disclaimer": AI_DISCLAIMER,
        }

    def save_token(self, api_key: str, agree: bool = False) -> dict:
        u = self.db.get(User, self.user.id)
        if u is None:
            raise AppError("用户不存在")
        if not u.ai_enabled:
            raise AppError("当前账号未开通 AI 解答功能")
        if not u.ai_use_personal_token:
            raise AppError("当前账号由系统提供 DeepSeek Token，无需配置个人 Token")
        if not agree:
            raise AppError("请先同意 AI 使用免责声明")
        if not api_key or not api_key.strip():
            raise AppError("Token 不能为空")
        from app.utils.token_crypto import encrypt_token
        u.deepseek_token_encrypted = encrypt_token(api_key.strip())
        self.db.commit()
        return self.token_status()

    def clear_token(self) -> dict:
        u = self.db.get(User, self.user.id)
        if u is None:
            raise AppError("用户不存在")
        u.deepseek_token_encrypted = None
        self.db.commit()
        return self.token_status()

    def _resolve_api_key(self) -> str:
        u = self.db.get(User, self.user.id)
        if u is None or not u.ai_enabled:
            raise AppError("当前账号未开通 AI 解答功能")
        if u.ai_use_personal_token:
            if not u.deepseek_token_encrypted:
                raise AppError("请先配置个人 DeepSeek Token")
            return decrypt_token(u.deepseek_token_encrypted)
        key = (self.settings.deepseek_api_key or "").strip()
        if not key:
            raise AppError("系统未配置 DEEPSEEK_API_KEY")
        return key

    def chat(self, prompt: str, system: Optional[str] = None) -> str:
        api_key = self._resolve_api_key()
        base = (self.settings.deepseek_base_url or "https://api.deepseek.com").rstrip("/")
        model = self.settings.deepseek_model or "deepseek-chat"
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload = {"model": model, "messages": messages, "temperature": 0.3}
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        try:
            with httpx.Client(timeout=60.0) as client:
                resp = client.post(f"{base}/v1/chat/completions", json=payload, headers=headers)
                if resp.status_code >= 400:
                    raise AppError(f"AI 调用失败：{resp.status_code} {resp.text[:200]}")
                data = resp.json()
                return data["choices"][0]["message"]["content"]
        except AppError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise AppError(f"AI 调用异常：{exc}") from exc

    def answer_question(self, question_id: int) -> dict:
        q = self.db.get(Question, question_id)
        if q is None:
            raise AppError("题目不存在")
        QuestionBankAccessService(self.db, self.user).require_bank(q.bank_id)
        prompt = (
            f"请解答以下题目，给出思路、答案和解析。\n"
            f"题型：{q.type}\n题干：{q.title}\n标准答案：{q.correct_answer}\n原解析：{q.analysis or '无'}"
        )
        content = self.chat(prompt, system="你是严谨的考试辅导老师，回答使用中文。")
        return {"questionId": question_id, "answer": content, "content": content, "disclaimer": AI_DISCLAIMER}

    def analyze_score(self, exam_record_id: int) -> dict:
        record = self.db.get(ExamRecord, exam_record_id)
        if record is None or record.user_id != self.user.id:
            raise AppError("考试记录不存在")
        prompt = (
            f"请根据以下考试成绩给出学习和复盘建议：\n"
            f"得分：{record.score}/{record.total_score}\n"
            f"用时秒：{record.duration_seconds}\n"
            f"请指出薄弱点与下一步练习建议。"
        )
        content = self.chat(prompt, system="你是考试复盘教练，输出简洁可执行建议。")
        return {"examRecordId": exam_record_id, "analysis": content, "content": content, "disclaimer": AI_DISCLAIMER}
