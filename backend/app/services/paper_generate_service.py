from __future__ import annotations
import json, random
from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.deps import AppError, CurrentUser
from app.models import Paper, PaperQuestion, Question
from app.services.ai_service import AiService
from app.services.bank_access_service import QuestionBankAccessService

def _decimal(v):
    return Decimal("0") if v is None else Decimal(str(v))

class PaperGenerateService:
    def __init__(self, db: Session, user: CurrentUser):
        self.db = db; self.user = user; self.access = QuestionBankAccessService(db, user)
    def generate(self, payload: dict) -> dict:
        bank_id = int(payload.get("bankId") or payload.get("bank_id") or 1)
        self.access.require_bank(bank_id, manage=True)
        name = (payload.get("name") or f"自动组卷-{datetime.now().strftime('%Y%m%d%H%M%S')}").strip()
        duration = int(payload.get("durationMinutes") or payload.get("duration_minutes") or 45)
        rules = payload.get("rules") or payload.get("typeCounts") or {}
        selected = []
        if isinstance(rules, dict) and rules:
            for qtype, count in rules.items():
                count = int(count or 0)
                if count <= 0: continue
                query = select(Question).where(Question.status == 1, Question.bank_id == bank_id, Question.type == str(qtype).upper())
                kps = payload.get("knowledgePointIds") or payload.get("knowledge_point_ids")
                if kps: query = query.where(Question.knowledge_point_id.in_(kps))
                if payload.get("difficulty"): query = query.where(Question.difficulty == str(payload.get("difficulty")).upper())
                pool = list(self.db.scalars(query.limit(count * 3)).all()); random.shuffle(pool); selected.extend(pool[:count])
        else:
            total = int(payload.get("questionCount") or payload.get("count") or 10)
            query = select(Question).where(Question.status == 1, Question.bank_id == bank_id)
            kps = payload.get("knowledgePointIds") or payload.get("knowledge_point_ids")
            if kps: query = query.where(Question.knowledge_point_id.in_(kps))
            pool = list(self.db.scalars(query.limit(max(total * 3, total))).all()); random.shuffle(pool); selected = pool[:total]
        if not selected: raise AppError("题库中没有满足条件的题目")
        paper = Paper(bank_id=bank_id, name=name, duration_minutes=duration, total_score=Decimal("0"), status=1)
        self.db.add(paper); self.db.flush(); total_score = Decimal("0")
        for idx, q in enumerate(selected):
            score = _decimal(q.score); total_score += score
            self.db.add(PaperQuestion(paper_id=paper.id, question_id=q.id, score=score, sort_order=idx + 1))
        paper.total_score = total_score; self.db.commit(); self.db.refresh(paper)
        return {"id": paper.id, "bankId": paper.bank_id, "name": paper.name, "durationMinutes": paper.duration_minutes, "totalScore": float(paper.total_score or 0), "questionCount": len(selected), "status": paper.status}
    def generate_ai(self, payload: dict) -> dict:
        prompt = (payload.get("requirement") or payload.get("prompt") or "").strip()
        if prompt:
            try:
                text = AiService(self.db, self.user).chat("根据组卷需求输出 JSON：{\"SINGLE\":n,\"MULTIPLE\":n,\"JUDGE\":n,\"FILL\":n}，只输出 JSON。\n需求：" + prompt, system="你是组卷助手")
                start = text.find("{"); end = text.rfind("}")
                if start >= 0 and end > start:
                    rules = json.loads(text[start:end+1]); payload = dict(payload); payload["rules"] = rules
            except Exception:
                pass
        if "rules" not in payload and "typeCounts" not in payload:
            payload = dict(payload); payload["rules"] = {"SINGLE": 5, "MULTIPLE": 2, "JUDGE": 2}
        return self.generate(payload)
