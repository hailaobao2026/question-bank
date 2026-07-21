from __future__ import annotations

import json
import queue
import threading
from typing import Optional

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.deps import CurrentUser, get_current_user, require_permission
from app.core.response import ApiResponse
from app.db.session import get_db
from app.services.ai_chat_service import AiChatService
from app.services.ai_generate_service import AiGenerateService

router = APIRouter(tags=["ai-chat"])


@router.get("/api/ai-chat/sessions")
def list_sessions(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(AiChatService(db, user).sessions())


@router.post("/api/ai-chat/sessions")
def create_session(payload: Optional[dict] = None, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(AiChatService(db, user).create_session(payload or {}))


@router.delete("/api/ai-chat/sessions/{session_id}")
def delete_session(session_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    AiChatService(db, user).delete_session(session_id)
    return ApiResponse.ok(None)


@router.get("/api/ai-chat/sessions/{session_id}/messages")
def list_messages(session_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(AiChatService(db, user).messages(session_id))


@router.post("/api/ai-chat/messages")
def send_message(payload: dict, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return ApiResponse.ok(AiChatService(db, user).send(payload or {}))


@router.post("/api/ai-chat/messages/stream")
def send_message_stream(payload: dict, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    service = AiChatService(db, user)
    events = queue.Queue()
    completed = object()

    def emit(event: dict):
        events.put(event)

    def produce():
        try:
            service.send_stream(payload or {}, emit)
        except Exception as exc:  # noqa: BLE001
            events.put({"type": "error", "data": str(exc) or "AI 流式输出失败"})
        finally:
            events.put(completed)

    def event_generator():
        worker = threading.Thread(target=produce, name="ai-chat-stream", daemon=True)
        worker.start()
        while True:
            item = events.get()
            if item is completed:
                break
            yield f"data: {json.dumps(item, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.post("/api/questions/generate-ai")
def generate_ai_questions(payload: dict, user: CurrentUser = Depends(require_permission("QUESTION")), db: Session = Depends(get_db)):
    data = AiGenerateService(db, user).generate_and_save(payload or {})
    return ApiResponse.ok(data)
