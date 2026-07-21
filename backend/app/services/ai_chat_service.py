from __future__ import annotations

import json
import re
import time
from datetime import datetime
from typing import Callable, Dict, List, Optional

import httpx
from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import AppError, CurrentUser
from app.models import (
    AiChatMessage,
    AiChatSession,
    KnowledgePoint,
    Notice,
    Question,
    QuestionBank,
    QuestionOption,
    User,
)
from app.services.ai_service import AiService
from app.services.bank_access_service import QuestionBankAccessService
from app.services.bank_access_service import QuestionBankAccessService
from app.utils.token_crypto import decrypt_token


SOURCE_LOCAL = "LOCAL"
SOURCE_AI = "AI"
SOURCE_MIXED = "MIXED"


class AiChatService:
    def __init__(self, db: Session, user: CurrentUser):
        self.db = db
        self.user = user
        self.settings = get_settings()
        self.ai = AiService(db, user)

    def sessions(self) -> List[dict]:
        rows = self.db.scalars(
            select(AiChatSession)
            .where(AiChatSession.user_id == self.user.id)
            .order_by(AiChatSession.updated_at.desc(), AiChatSession.id.desc())
            .limit(100)
        ).all()
        return [self._session_ser(r) for r in rows]

    def create_session(self, payload: Optional[dict] = None) -> dict:
        payload = payload or {}
        title = (payload.get("title") or "新对话").strip()[:128] or "新对话"
        source_type = self._normalize_source(payload.get("sourceType") or payload.get("source_type"))
        row = AiChatSession(user_id=self.user.id, title=title, source_type=source_type)
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return self._session_ser(row)

    def delete_session(self, session_id: int) -> None:
        row = self._require_session(session_id)
        self.db.execute(delete(AiChatMessage).where(AiChatMessage.session_id == row.id))
        self.db.delete(row)
        self.db.commit()

    def messages(self, session_id: int) -> List[dict]:
        self._require_session(session_id)
        rows = self.db.scalars(
            select(AiChatMessage)
            .where(AiChatMessage.session_id == session_id)
            .order_by(AiChatMessage.id.asc())
            .limit(500)
        ).all()
        return [self._message_ser(r) for r in rows]

    def send(self, payload: dict) -> dict:
        events: List[dict] = []
        self.send_stream(payload, events.append)
        # reconstruct ChatResponse-like object from events
        session = next((e["data"] for e in events if e.get("type") == "session"), None)
        user_msg = next((e["data"] for e in events if e.get("type") == "user"), None)
        assistant = next((e["data"] for e in events if e.get("type") == "done"), None)
        return {
            "session": session,
            "userMessage": user_msg,
            "assistantMessage": assistant,
            "localContext": next((e.get("data") for e in events if e.get("type") == "localContext"), ""),
        }

    def send_stream(self, payload: dict, emit: Callable[[dict], None]) -> None:
        content = (payload.get("content") or "").strip()
        if not content:
            raise AppError("消息内容不能为空")
        source_type = self._normalize_source(payload.get("sourceType") or payload.get("source_type"))
        session_id = payload.get("sessionId") or payload.get("session_id")
        if session_id:
            session = self._require_session(int(session_id))
            session.source_type = source_type
        else:
            title = content[:20] + ("..." if len(content) > 20 else "")
            session_obj = AiChatSession(user_id=self.user.id, title=title or "新对话", source_type=source_type)
            self.db.add(session_obj)
            self.db.flush()
            session = session_obj
        session.updated_at = datetime.now()
        self.db.flush()
        emit({"type": "session", "data": self._session_ser(session)})

        user_message = AiChatMessage(
            session_id=session.id,
            user_id=self.user.id,
            role="USER",
            content=content,
            reasoning_content="",
            thinking_duration_ms=0,
            source_type=source_type,
        )
        self.db.add(user_message)
        self.db.flush()
        emit({"type": "user", "data": self._message_ser(user_message)})

        local_context = ""
        if source_type in {SOURCE_LOCAL, SOURCE_MIXED}:
            local_context = self._local_context(content)
            emit({"type": "localContext", "data": local_context})

        reasoning = ""
        answer = ""
        thinking_ms = 0
        started = time.time()
        if source_type == SOURCE_LOCAL:
            answer = self._local_answer(local_context)
            for chunk in self._chunk_text(answer, 24):
                emit({"type": "content", "data": chunk})
            thinking_ms = int((time.time() - started) * 1000)
        else:
            # AI / MIXED
            try:
                messages = self._build_ai_messages(session.id, local_context, source_type)
                stream_result = self._chat_stream(messages, emit)
                answer = stream_result["content"]
                reasoning = stream_result.get("reasoningContent") or ""
                thinking_ms = int(stream_result.get("thinkingDurationMs") or ((time.time() - started) * 1000))
            except Exception as exc:  # noqa: BLE001
                # fallback to local when AI fails in MIXED mode
                if source_type == SOURCE_MIXED and local_context:
                    answer = self._local_answer(local_context)
                    for chunk in self._chunk_text(answer, 24):
                        emit({"type": "content", "data": chunk})
                    thinking_ms = int((time.time() - started) * 1000)
                else:
                    raise AppError(str(exc) or "AI 流式输出失败") from exc

        if not answer:
            answer = "暂时没有生成有效回答，请换个问题再试。"
        assistant = AiChatMessage(
            session_id=session.id,
            user_id=self.user.id,
            role="ASSISTANT",
            content=answer,
            reasoning_content=reasoning,
            thinking_duration_ms=thinking_ms,
            source_type=source_type,
        )
        self.db.add(assistant)
        session.updated_at = datetime.now()
        # auto title on first exchange
        if session.title in {"新对话", "新会话"} or not session.title:
            session.title = (content[:20] + ("..." if len(content) > 20 else "")) or "新对话"
        self.db.commit()
        self.db.refresh(assistant)
        emit({"type": "done", "data": self._message_ser(assistant)})

    def _chat_stream(self, messages: List[Dict[str, str]], emit: Callable[[dict], None]) -> dict:
        api_key = self.ai._resolve_api_key()
        base = (self.settings.deepseek_base_url or "https://api.deepseek.com").rstrip("/")
        model = self.settings.deepseek_model or "deepseek-chat"
        payload = {
            "model": model,
            "messages": messages,
            "temperature": 0.3,
            "stream": True,
        }
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        content_parts: List[str] = []
        reasoning_parts: List[str] = []
        started = time.time()
        reasoning_started = False
        with httpx.Client(timeout=None) as client:
            with client.stream("POST", f"{base}/v1/chat/completions", json=payload, headers=headers) as resp:
                if resp.status_code >= 400:
                    body = resp.read().decode("utf-8", errors="ignore")
                    raise AppError(f"AI 调用失败：{resp.status_code} {body[:200]}")
                for line in resp.iter_lines():
                    if not line:
                        continue
                    if isinstance(line, bytes):
                        line = line.decode("utf-8", errors="ignore")
                    line = line.strip()
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break
                    try:
                        obj = json.loads(data)
                    except Exception:
                        continue
                    choices = obj.get("choices") or []
                    if not choices:
                        continue
                    delta = choices[0].get("delta") or {}
                    # reasoning_content for some models
                    rc = delta.get("reasoning_content") or delta.get("reasoning") or ""
                    if rc:
                        if not reasoning_started:
                            reasoning_started = True
                        reasoning_parts.append(rc)
                        emit({"type": "reasoning", "data": rc})
                    token = delta.get("content") or ""
                    if token:
                        content_parts.append(token)
                        emit({"type": "content", "data": token})
        return {
            "content": "".join(content_parts),
            "reasoningContent": "".join(reasoning_parts),
            "thinkingDurationMs": int((time.time() - started) * 1000),
        }

    def _build_ai_messages(self, session_id: int, local_context: str, source_type: str) -> List[Dict[str, str]]:
        messages: List[Dict[str, str]] = [
            {
                "role": "system",
                "content": "你是智能题库系统的 AI 助手。请用中文回答，优先基于本地题库、知识点、公告等资料；资料不足时再补充通用解释。回答要清楚、简洁、可执行。",
            }
        ]
        if source_type == SOURCE_MIXED:
            messages.append(
                {
                    "role": "system",
                    "content": "本地检索资料如下：\n" + (local_context or "未检索到相关资料。"),
                }
            )
        history = self.db.scalars(
            select(AiChatMessage)
            .where(AiChatMessage.session_id == session_id)
            .order_by(AiChatMessage.id.desc())
            .limit(8)
        ).all()
        for item in reversed(history):
            role = "user" if item.role == "USER" else "assistant"
            messages.append({"role": role, "content": item.content or ""})
        return messages

    def _local_context(self, keyword: str) -> str:
        key = (keyword or "").strip()
        if not key:
            return ""
        like = f"%{key}%"
        parts: List[str] = []
        bank_ids = QuestionBankAccessService(self.db, self.user).current_authorized_bank_ids()
        question_query = select(Question).where(Question.status == 1, Question.title.like(like))
        kp_query = select(KnowledgePoint).where(or_(KnowledgePoint.name.like(like), KnowledgePoint.description.like(like)))
        bank_query = select(QuestionBank).where(QuestionBank.status == 1, or_(QuestionBank.name.like(like), QuestionBank.description.like(like)))
        if self.user.role_code != "ADMIN":
            if bank_ids:
                question_query = question_query.where(Question.bank_id.in_(bank_ids))
                kp_query = kp_query.where(KnowledgePoint.bank_id.in_(bank_ids))
                bank_query = bank_query.where(QuestionBank.id.in_(bank_ids))
            else:
                question_query = question_query.where(Question.id == -1)
                kp_query = kp_query.where(KnowledgePoint.id == -1)
                bank_query = bank_query.where(QuestionBank.id == -1)
        questions = self.db.scalars(question_query.order_by(Question.id.desc()).limit(5)).all()
        for q in questions:
            parts.append(f"[题目#{q.id}] {self._plain(q.title)}\n答案：{q.correct_answer}\n解析：{self._plain(q.analysis or '')}")
        kps = self.db.scalars(kp_query.limit(5)).all()
        for kp in kps:
            parts.append(f"[知识点#{kp.id}] {kp.name}：{kp.description or ''}")
        notices = self.db.scalars(
            select(Notice).where(Notice.status == 1, or_(Notice.title.like(like), Notice.content.like(like))).limit(3)
        ).all()
        for n in notices:
            parts.append(f"[公告#{n.id}] {n.title}：{self._plain(n.content)[:200]}")
        banks = self.db.scalars(bank_query.limit(3)).all()
        for b in banks:
            parts.append(f"[题库#{b.id}] {b.name}：{b.description or ''}")
        return "\n\n".join(parts)

    def _local_answer(self, local_context: str) -> str:
        if not local_context:
            return "本地题库暂时没有检索到相关内容。你可以换一个关键词，或切换为“本地+AI”让大模型结合通用知识继续分析。"
        return "我在本地题库中检索到这些相关资料：\n\n" + local_context + "\n\n如果需要更完整的解释，可以切换为“本地+AI”。"

    def _chunk_text(self, text: str, size: int = 24):
        text = text or ""
        for i in range(0, len(text), size):
            yield text[i : i + size]

    def _normalize_source(self, source_type: Optional[str]) -> str:
        value = (source_type or SOURCE_MIXED).upper()
        if value in {SOURCE_LOCAL, SOURCE_AI, SOURCE_MIXED}:
            return value
        return SOURCE_MIXED

    def _require_session(self, session_id: int) -> AiChatSession:
        row = self.db.get(AiChatSession, session_id)
        if row is None or row.user_id != self.user.id:
            raise AppError("会话不存在")
        return row

    def _session_ser(self, row: AiChatSession) -> dict:
        return {
            "id": row.id,
            "userId": row.user_id,
            "title": row.title,
            "sourceType": row.source_type,
            "createdAt": row.created_at.isoformat(sep=" ") if row.created_at else None,
            "updatedAt": row.updated_at.isoformat(sep=" ") if row.updated_at else None,
        }

    def _message_ser(self, row: AiChatMessage) -> dict:
        return {
            "id": row.id,
            "sessionId": row.session_id,
            "userId": row.user_id,
            "role": row.role,
            "content": row.content,
            "reasoningContent": row.reasoning_content or "",
            "thinkingDurationMs": row.thinking_duration_ms or 0,
            "sourceType": row.source_type,
            "createdAt": row.created_at.isoformat(sep=" ") if row.created_at else None,
        }

    def _plain(self, html: str) -> str:
        text = re.sub(r"<[^>]+>", " ", html or "")
        text = re.sub(r"\s+", " ", text).strip()
        return text
