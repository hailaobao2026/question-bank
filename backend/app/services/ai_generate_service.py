from __future__ import annotations

import json
import re
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import AppError, CurrentUser
from app.models import KnowledgePoint, Question, User
from app.services.ai_service import AiService
from app.services.bank_access_service import QuestionBankAccessService
from app.services.business_services import QuestionService


class AiGenerateService:
    TYPE_MAP = {
        "单选": "SINGLE", "多选": "MULTIPLE", "判断": "JUDGE", "填空": "FILL", "计算": "CALCULATION", "作图": "DRAWING",
        "SINGLE": "SINGLE", "MULTIPLE": "MULTIPLE", "JUDGE": "JUDGE", "FILL": "FILL", "CALCULATION": "CALCULATION", "DRAWING": "DRAWING",
    }
    DIFF_MAP = {
        "简单": "EASY", "中等": "MEDIUM", "困难": "HARD", "EASY": "EASY", "MEDIUM": "MEDIUM", "HARD": "HARD",
    }

    def __init__(self, db: Session, user: CurrentUser):
        self.db = db
        self.user = user
        self.ai = AiService(db, user)
        self.access = QuestionBankAccessService(db, user)
        self.question_service = QuestionService(db, user)

    def generate_and_save(self, payload: dict) -> List[dict]:
        requirement = (payload.get("requirement") or "").strip()
        if not requirement:
            raise AppError("请输入要生成什么题目")
        knowledge_point_id = payload.get("knowledgePointId") or payload.get("knowledge_point_id")
        if not knowledge_point_id:
            raise AppError("AI 生成题目必须选择有效知识点")
        point = self.db.get(KnowledgePoint, int(knowledge_point_id))
        if point is None:
            raise AppError("AI 生成题目必须选择有效知识点")
        bank_id = payload.get("bankId") or payload.get("bank_id") or point.bank_id or 1
        bank_id = int(bank_id)
        self.access.require_bank(bank_id)
        if point.bank_id and int(point.bank_id) != bank_id:
            raise AppError("知识点必须属于当前题库")
        count = int(payload.get("count") or 5)
        if count <= 0 or count > 50:
            raise AppError("AI 生成题目数量必须在 1-50 之间")
        qtype = self._normalize_type(payload.get("type"))
        difficulty = self._normalize_diff(payload.get("difficulty"))

        prompt = self._build_prompt(requirement, count, qtype, difficulty, point.name)
        content = self.ai.chat(prompt, system="你是题库系统中的命题专家。请生成结构化题目数据，必须只返回 JSON，不要输出 Markdown。题目要准确，答案和解析必须自洽。")
        items = self._parse_questions(content)
        if not items:
            raise AppError("AI 未返回有效题目，请调整生成要求后重试")
        saved = []
        for item in items[:count]:
            data = self._normalize_item(item, bank_id, point.id, qtype, difficulty)
            saved.append(self.question_service.create_question(data))
        return saved

    def _build_prompt(self, requirement: str, count: int, qtype: str, difficulty: str, point_name: str) -> str:
        return (
            "请生成题库题目，并严格返回 JSON 数组。\n"
            f"生成要求：{requirement}\n"
            f"题目数量：{count}\n"
            f"指定题型：{qtype or '按用户描述判断，未指定则混合'}\n"
            f"指定难度：{difficulty or '按用户描述判断，未指定则中等为主'}\n"
            f"指定知识点：{point_name}\n\n"
            "JSON 数组中每个对象字段如下：\n"
            "{\n"
            '  "type": "SINGLE、MULTIPLE、JUDGE、FILL 或 CALCULATION",\n'
            '  "difficulty": "EASY 或 MEDIUM 或 HARD",\n'
            '  "title": "题干，只写题目本身，不要把 A/B/C/D 选项写进题干",\n'
            '  "options": [{"optionKey":"A","optionText":"选项内容"}],\n'
            '  "correctAnswer": "单选如 A，多选如 A,C，判断题为正确或错误，填空和计算题填写标准答案，多个等价答案使用||分隔",\n'
            '  "analysis": "解析，说明为什么选这个答案"\n'
            "}\n"
            "要求：选择题至少 4 个选项；多选题至少 2 个正确答案；判断、填空和计算题 options 返回空数组；不要生成作图题；不要出现重复题。"
        )

    def _parse_questions(self, content: str) -> List[dict]:
        text = (content or "").strip()
        # extract json array/object
        start_arr = text.find("[")
        end_arr = text.rfind("]")
        start_obj = text.find("{")
        end_obj = text.rfind("}")
        raw = None
        if start_arr >= 0 and end_arr > start_arr:
            raw = text[start_arr : end_arr + 1]
        elif start_obj >= 0 and end_obj > start_obj:
            raw = "[" + text[start_obj : end_obj + 1] + "]"
        if not raw:
            return []
        try:
            data = json.loads(raw)
        except Exception:
            # try minor fixes
            fixed = re.sub(r",\s*}", "}", raw)
            fixed = re.sub(r",\s*]", "]", fixed)
            data = json.loads(fixed)
        if isinstance(data, dict):
            if "questions" in data and isinstance(data["questions"], list):
                data = data["questions"]
            else:
                data = [data]
        if not isinstance(data, list):
            return []
        return [x for x in data if isinstance(x, dict)]

    def _normalize_item(self, item: dict, bank_id: int, knowledge_point_id: int, default_type: str, default_diff: str) -> dict:
        qtype = self._normalize_type(item.get("type") or default_type) or "SINGLE"
        if qtype == "DRAWING":
            qtype = "SINGLE"
        difficulty = self._normalize_diff(item.get("difficulty") or default_diff) or "MEDIUM"
        title = (item.get("title") or item.get("stem") or "").strip()
        correct = (item.get("correctAnswer") or item.get("correct_answer") or item.get("answer") or "").strip()
        analysis = (item.get("analysis") or item.get("explanation") or "").strip()
        if not title or not correct:
            raise AppError("AI 返回题目缺少题干或答案")
        options = []
        raw_options = item.get("options") or []
        if isinstance(raw_options, list):
            for idx, opt in enumerate(raw_options):
                if isinstance(opt, str):
                    options.append({"option_key": chr(65 + idx), "option_text": opt, "sort_order": idx + 1})
                elif isinstance(opt, dict):
                    key = (opt.get("optionKey") or opt.get("option_key") or opt.get("key") or chr(65 + idx)).strip().upper()
                    text = (opt.get("optionText") or opt.get("option_text") or opt.get("text") or "").strip()
                    if text:
                        options.append({"option_key": key[:8], "option_text": text, "sort_order": idx + 1})
        if qtype in {"SINGLE", "MULTIPLE"} and len(options) < 2:
            # synthesize dummy options if model failed structure; still reject hard
            raise AppError("AI 返回的选择题选项不足")
        if qtype not in {"SINGLE", "MULTIPLE"}:
            options = []
        if qtype == "JUDGE" and correct not in {"正确", "错误", "TRUE", "FALSE", "T", "F", "Y", "N"}:
            # normalize common variants
            if correct.upper() in {"TRUE", "T", "Y", "YES", "1"}:
                correct = "正确"
            elif correct.upper() in {"FALSE", "F", "N", "NO", "0"}:
                correct = "错误"
        return {
            "bank_id": bank_id,
            "knowledge_point_id": knowledge_point_id,
            "type": qtype,
            "title": title,
            "difficulty": difficulty,
            "score": float(item.get("score") or 1),
            "correct_answer": correct,
            "analysis": analysis,
            "status": 1,
            "options": options,
        }

    def _normalize_type(self, value: Optional[str]) -> str:
        if not value:
            return ""
        text = str(value).strip()
        return self.TYPE_MAP.get(text.upper(), self.TYPE_MAP.get(text, text.upper() if text.upper() in self.TYPE_MAP.values() else ""))

    def _normalize_diff(self, value: Optional[str]) -> str:
        if not value:
            return ""
        text = str(value).strip()
        return self.DIFF_MAP.get(text.upper(), self.DIFF_MAP.get(text, text.upper() if text.upper() in self.DIFF_MAP.values() else ""))
