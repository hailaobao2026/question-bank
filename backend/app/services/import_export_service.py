from __future__ import annotations
import csv, io, json, random
from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from openpyxl import Workbook, load_workbook
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session
from app.core.deps import AppError, CurrentUser
from app.models import ExamRecord, ExamTask, ExamTaskAiReport, ExamTaskQuestionSnapshot, ExamTaskUser, KnowledgePoint, Paper, PaperQuestion, Question, QuestionBank, QuestionComment, QuestionOption, User, UserQuestionBank
from app.services.ai_service import AiService
from app.services.bank_access_service import QuestionBankAccessService
from app.services.business_services import DashboardService, ExamService, QuestionService
from app.services.permission_service import PermissionService
from app.utils import answer_evaluator

def _decimal(v):
    return Decimal("0") if v is None else Decimal(str(v))

def _parse_dt(value):
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value
    text = str(value).replace("T", " ").strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(text[:19], fmt)
        except ValueError:
            continue
    raise AppError(f"时间格式不正确: {value}")

class ImportExportService:
    HEADERS = ["题库", "知识点", "试卷", "题型", "难度", "分值", "题干", "A", "B", "C", "D", "E", "正确答案", "解析"]
    TYPE_MAP = {"单选": "SINGLE", "多选": "MULTIPLE", "判断": "JUDGE", "填空": "FILL", "计算": "CALCULATION", "作图": "DRAWING", "SINGLE": "SINGLE", "MULTIPLE": "MULTIPLE", "JUDGE": "JUDGE", "FILL": "FILL", "CALCULATION": "CALCULATION", "DRAWING": "DRAWING"}
    DIFF_MAP = {"简单": "EASY", "中等": "MEDIUM", "困难": "HARD", "EASY": "EASY", "MEDIUM": "MEDIUM", "HARD": "HARD"}
    def __init__(self, db: Session, user: CurrentUser):
        self.db = db; self.user = user; self.access = QuestionBankAccessService(db, user); self.question_service = QuestionService(db, user)
    def write_template_bytes(self) -> bytes:
        wb = Workbook(); ws = wb.active; ws.title = "题目导入模板"; ws.append(self.HEADERS)
        ws.append(["综合模拟题库", "Java 基础", "", "单选", "简单", "1", "示例题干", "A选项", "B选项", "C选项", "D选项", "", "B", "示例解析"])
        bio = io.BytesIO(); wb.save(bio); return bio.getvalue()
    def import_file(self, filename: str, content: bytes, bank_id: Optional[int] = None) -> dict:
        if len(content) > 10 * 1024 * 1024: raise AppError("导入文件不能超过10MB")
        rows = self._read_rows(filename, content)
        if len(rows) > 5000: raise AppError("单次最多导入5000道题")
        payloads = []; failed = []; seen = set()
        try:
            for idx, row in enumerate(rows, start=2):
                try:
                    payload = self._row_to_payload(row, bank_id)
                    key = (payload["bank_id"], payload["title"].strip())
                    if key in seen: raise AppError("文件内题目重复")
                    seen.add(key); payloads.append(payload)
                except Exception as exc:
                    failed.append({"row": idx, "message": str(exc)})
            if failed:
                self.db.rollback()
                return {"created": 0, "failed": failed, "total": len(rows)}
            for payload in payloads:
                question = Question(bank_id=payload["bank_id"], knowledge_point_id=payload["knowledge_point_id"], type=payload["type"], title=payload["title"], difficulty=payload["difficulty"], score=_decimal(payload["score"]), correct_answer=payload["correct_answer"], analysis=payload.get("analysis"), status=1)
                self.db.add(question); self.db.flush()
                for option in payload.get("options") or []:
                    self.db.add(QuestionOption(question_id=question.id, option_key=option["option_key"], option_text=option["option_text"], sort_order=option["sort_order"]))
            self.db.commit()
            return {"created": len(payloads), "failed": [], "total": len(rows)}
        except Exception:
            self.db.rollback()
            raise
    def export_module(self, module: str) -> bytes:
        wb = Workbook(); ws = wb.active; module = (module or "").lower()
        permissions = PermissionService(self.db)
        required = {"users": "USER_READ", "knowledge-points": "KNOWLEDGE_POINT", "questions": "QUESTION", "papers": "PAPER"}.get(module, "DASHBOARD")
        if not permissions.has_permission(self.user.role_code, required): raise AppError("没有导出权限", 403)
        bank_ids = self.access.current_authorized_bank_ids()
        if module == "users":
            ws.title = "用户"; ws.append(["ID", "用户名", "姓名", "角色", "租户", "状态", "AI"])
            query = select(User)
            if self.user.role_code != "ADMIN": query = query.where(User.tenant_id == self.user.tenant_id)
            for u in self.db.scalars(query.order_by(User.id.asc())).all():
                ws.append([u.id, u.username, u.real_name, u.role_code, u.tenant_id, u.status, u.ai_enabled])
        elif module == "knowledge-points":
            ws.title = "知识点"; ws.append(["ID", "题库ID", "名称", "说明", "排序"])
            query = select(KnowledgePoint)
            if self.user.role_code != "ADMIN": query = query.where(KnowledgePoint.bank_id.in_(bank_ids)) if bank_ids else query.where(KnowledgePoint.id == -1)
            for r in self.db.scalars(query.order_by(KnowledgePoint.id.asc())).all():
                ws.append([r.id, r.bank_id, r.name, r.description, r.sort_order])
        elif module == "questions":
            ws.title = "题目"; ws.append(self.HEADERS)
            query = select(Question).where(Question.status == 1)
            if self.user.role_code != "ADMIN": query = query.where(Question.bank_id.in_(bank_ids)) if bank_ids else query.where(Question.id == -1)
            for q in self.db.scalars(query.order_by(Question.id.asc()).limit(5000)).all():
                opts = {o.option_key: o.option_text for o in self.db.scalars(select(QuestionOption).where(QuestionOption.question_id == q.id)).all()}
                kp = self.db.get(KnowledgePoint, q.knowledge_point_id); bank = self.db.get(QuestionBank, q.bank_id)
                ws.append([bank.name if bank else q.bank_id, kp.name if kp else q.knowledge_point_id, "", q.type, q.difficulty, float(q.score or 0), q.title, opts.get("A", ""), opts.get("B", ""), opts.get("C", ""), opts.get("D", ""), opts.get("E", ""), q.correct_answer, q.analysis or ""])
        elif module == "papers":
            ws.title = "试卷"; ws.append(["ID", "题库ID", "名称", "时长", "总分", "状态"])
            query = select(Paper)
            if self.user.role_code != "ADMIN": query = query.where(Paper.bank_id.in_(bank_ids)) if bank_ids else query.where(Paper.id == -1)
            for p in self.db.scalars(query.order_by(Paper.id.asc())).all():
                ws.append([p.id, p.bank_id, p.name, p.duration_minutes, float(p.total_score or 0), p.status])
        else:
            ws.title = "看板"; summary = DashboardService(self.db, self.user).summary(); ws.append(["指标", "数值"])
            for k, v in summary.items(): ws.append([k, v])
        bio = io.BytesIO(); wb.save(bio); return bio.getvalue()
    def _read_rows(self, filename: str, content: bytes):
        name = (filename or "").lower()
        if name.endswith(".csv"):
            reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig", errors="ignore"))); return [dict(r) for r in reader]
        wb = load_workbook(io.BytesIO(content), data_only=True); ws = wb.active
        headers = [str(c.value).strip() if c.value is not None else "" for c in next(ws.iter_rows(min_row=1, max_row=1))]; rows = []
        for row in ws.iter_rows(min_row=2, values_only=True):
            if not any(row): continue
            item = {}; 
            for i, h in enumerate(headers):
                if h: item[h] = row[i] if i < len(row) else None
            rows.append(item)
        return rows
    def _row_to_payload(self, row: dict, default_bank_id):
        bank_name = str(row.get("题库") or "").strip(); bank_id = default_bank_id or 1
        if bank_name.isdigit(): bank_id = int(bank_name)
        elif bank_name:
            bank = self.db.scalar(select(QuestionBank).where(QuestionBank.name == bank_name, QuestionBank.tenant_id == self.user.tenant_id))
            if bank is None:
                bank = QuestionBank(tenant_id=self.user.tenant_id, owner_user_id=self.user.id, name=bank_name, status=1, sort_order=0); self.db.add(bank); self.db.flush()
            bank_id = bank.id
        self.access.require_bank(bank_id, manage=True)
        kp_name = str(row.get("知识点") or "").strip()
        if not kp_name: raise AppError("知识点不能为空")
        if kp_name.isdigit(): kp_id = int(kp_name)
        else:
            kp = self.db.scalar(select(KnowledgePoint).where(KnowledgePoint.bank_id == bank_id, KnowledgePoint.name == kp_name))
            if kp is None:
                kp = KnowledgePoint(bank_id=bank_id, parent_id=0, name=kp_name, sort_order=0); self.db.add(kp); self.db.flush()
            kp_id = kp.id
        qtype_raw = str(row.get("题型") or "").strip(); qtype = self.TYPE_MAP.get(qtype_raw.upper(), self.TYPE_MAP.get(qtype_raw))
        if not qtype: raise AppError("题型不正确")
        diff_raw = str(row.get("难度") or "简单").strip(); difficulty = self.DIFF_MAP.get(diff_raw.upper(), self.DIFF_MAP.get(diff_raw, "EASY"))
        title = str(row.get("题干") or "").strip(); answer = str(row.get("正确答案") or "").strip()
        if not title or not answer: raise AppError("题干和正确答案不能为空")
        options = []
        for key in ["A", "B", "C", "D", "E", "F", "G", "H"]:
            text = str(row.get(key) or "").strip()
            if text: options.append({"option_key": key, "option_text": text, "sort_order": ord(key) - 64})
        return {"bank_id": bank_id, "knowledge_point_id": kp_id, "type": qtype, "title": title, "difficulty": difficulty, "score": float(row.get("分值") or 1), "correct_answer": answer, "analysis": str(row.get("解析") or ""), "status": 1, "options": options}
