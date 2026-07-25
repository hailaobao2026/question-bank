from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session
from app.core.deps import AppError, CurrentUser
from app.core.security import create_access_token, hash_password, needs_password_upgrade, validate_password_strength, verify_password
from app.models import AnswerRecord, ExamRecord, KnowledgePoint, Notice, Paper, PaperQuestion, Question, QuestionBank, QuestionOption, RecommendationRecord, Tenant, User, WrongQuestion
from app.services.bank_access_service import QuestionBankAccessService
from app.services.permission_service import PermissionService
from app.utils import answer_evaluator
from app.utils.paging import page_params, page_result

def _decimal(value):
    if value is None:
        return Decimal("0")
    return Decimal(str(value))

def serialize_option(opt):
    return {"id": opt.id, "questionId": opt.question_id, "optionKey": opt.option_key, "optionText": opt.option_text, "sortOrder": opt.sort_order}

def serialize_question(q, options=None, hide_answer=False):
    data = {
        "id": q.id, "bankId": q.bank_id, "knowledgePointId": q.knowledge_point_id, "type": q.type,
        "title": q.title, "difficulty": q.difficulty, "score": float(q.score or 0), "analysis": q.analysis,
        "status": q.status, "createdAt": q.created_at.isoformat(sep=" ") if q.created_at else None,
        "options": [serialize_option(o) for o in (options or [])],
    }
    if not hide_answer:
        data["correctAnswer"] = q.correct_answer
    return data

class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.permission_service = PermissionService(db)
    def login(self, username: str, password: str):
        user = self.db.scalar(select(User).where(User.username == username))
        if user is None or not verify_password(password, user.password_hash):
            raise AppError("用户名或密码错误")
        if user.status != 1:
            raise AppError("账号已停用，请联系管理员")
        tenant = self.db.get(Tenant, user.tenant_id) if user.tenant_id else None
        if tenant is None or tenant.status != 1:
            raise AppError("所属租户已停用，请联系超级管理员")
        if needs_password_upgrade(user.password_hash):
            user.password_hash = hash_password(password)
            self.db.commit()
        return self._build_result(user)
    def change_password(self, user_id: int, old_password: str, new_password: str):
        user = self.db.get(User, user_id)
        if user is None or not verify_password(old_password, user.password_hash):
            raise AppError("原密码不正确")
        try:
            validate_password_strength(new_password, user.username)
        except ValueError as exc:
            raise AppError(str(exc)) from exc
        if verify_password(new_password, user.password_hash):
            raise AppError("新密码不能与原密码相同")
        user.password_hash = hash_password(new_password)
        self.db.commit()
    def update_profile(self, user_id: int, real_name=None, avatar_url=None):
        user = self.db.get(User, user_id)
        if user is None:
            raise AppError("用户不存在")
        if real_name is not None:
            user.real_name = real_name.strip()[:64]
        if avatar_url is not None:
            value = avatar_url.strip()
            if value and not value.startswith("data:image/"):
                raise AppError("头像格式不正确")
            if len(value) > 2 * 1024 * 1024:
                raise AppError("头像图片不能超过 2MB")
            user.avatar_url = value
        self.db.commit(); self.db.refresh(user)
        return self._build_result(user)
    def _build_result(self, user: User):
        token = create_access_token({"sub": str(user.id), "username": user.username, "roleCode": user.role_code, "tenantId": user.tenant_id})
        tenant = self.db.get(Tenant, user.tenant_id) if user.tenant_id else None
        return {
            "token": token, "userId": user.id, "username": user.username, "realName": user.real_name,
            "avatarUrl": user.avatar_url, "roleCode": user.role_code, "tenantId": user.tenant_id,
            "tenantName": tenant.name if tenant else "", "aiEnabled": user.ai_enabled or 0,
            "aiUsePersonalToken": 1 if user.ai_use_personal_token else 0,
            "aiTokenConfigured": bool(user.deepseek_token_encrypted),
            "permissionCodes": self.permission_service.function_codes(user.role_code),
            "adminWorkspace": self.permission_service.has_workspace(user.role_code, "ADMIN"),
            "studentWorkspace": self.permission_service.has_workspace(user.role_code, "STUDENT"),
        }

class QuestionService:
    def __init__(self, db: Session, user: CurrentUser):
        self.db = db; self.user = user; self.access = QuestionBankAccessService(db, user)
    def attach_options(self, questions):
        if not questions: return {}
        ids = [q.id for q in questions]
        options = self.db.scalars(select(QuestionOption).where(QuestionOption.question_id.in_(ids)).order_by(QuestionOption.sort_order.asc(), QuestionOption.id.asc())).all()
        grouped = {}
        for opt in options:
            grouped.setdefault(opt.question_id, []).append(opt)
        return grouped
    def list_questions(self, bank_id, knowledge_point_id, qtype, difficulty, keyword, current, size):
        from app.utils.paging import has_pagination
        query = select(Question).where(Question.status == 1)
        count_query = select(func.count()).select_from(Question).where(Question.status == 1)
        authorized = self.access.current_authorized_bank_ids()
        if not authorized and self.user.role_code != "ADMIN":
            if has_pagination(current, size):
                page, page_size, _ = page_params(current, size)
                return page_result([], 0, page, page_size)
            return []
        if self.user.role_code != "ADMIN":
            query = query.where(Question.bank_id.in_(authorized)); count_query = count_query.where(Question.bank_id.in_(authorized))
        if bank_id:
            self.access.require_bank(bank_id); query = query.where(Question.bank_id == bank_id); count_query = count_query.where(Question.bank_id == bank_id)
        if knowledge_point_id:
            query = query.where(Question.knowledge_point_id == knowledge_point_id); count_query = count_query.where(Question.knowledge_point_id == knowledge_point_id)
        if qtype:
            query = query.where(Question.type == qtype); count_query = count_query.where(Question.type == qtype)
        if difficulty:
            query = query.where(Question.difficulty == difficulty); count_query = count_query.where(Question.difficulty == difficulty)
        if keyword:
            like = f"%{keyword}%"; query = query.where(Question.title.like(like)); count_query = count_query.where(Question.title.like(like))
        if has_pagination(current, size):
            page, page_size, offset = page_params(current, size)
            total = self.db.scalar(count_query) or 0
            rows = self.db.scalars(query.order_by(Question.id.desc()).offset(offset).limit(page_size)).all()
            options_map = self.attach_options(rows)
            return page_result([serialize_question(q, options_map.get(q.id, [])) for q in rows], total, page, page_size)
        rows = self.db.scalars(query.order_by(Question.id.desc())).all()
        options_map = self.attach_options(rows)
        return [serialize_question(q, options_map.get(q.id, [])) for q in rows]
    def get_question(self, question_id: int, hide_answer: bool = False):
        q = self.db.get(Question, question_id)
        if q is None: raise AppError("题目不存在")
        self.access.require_bank(q.bank_id)
        options_map = self.attach_options([q])
        return serialize_question(q, options_map.get(q.id, []), hide_answer=hide_answer)
    def create_question(self, payload: dict):
        bank_id = payload.get("bank_id") or 1; self.access.require_bank(bank_id, manage=True)
        kp = self.db.get(KnowledgePoint, payload["knowledge_point_id"])
        if kp is None or kp.bank_id != bank_id: raise AppError("知识点不属于当前题库")
        q = Question(bank_id=bank_id, knowledge_point_id=payload["knowledge_point_id"], type=payload["type"].upper(), title=payload["title"], difficulty=(payload.get("difficulty") or "EASY").upper(), score=_decimal(payload.get("score") or 1), correct_answer=payload["correct_answer"], analysis=payload.get("analysis"), status=payload.get("status") if payload.get("status") is not None else 1)
        self.db.add(q); self.db.flush()
        for idx, opt in enumerate(payload.get("options") or []):
            self.db.add(QuestionOption(question_id=q.id, option_key=opt["option_key"], option_text=opt["option_text"], sort_order=opt.get("sort_order") if opt.get("sort_order") is not None else idx + 1))
        self.db.commit(); return self.get_question(q.id)
    def update_question(self, question_id: int, payload: dict):
        q = self.db.get(Question, question_id)
        if q is None: raise AppError("题目不存在")
        self.access.require_bank(q.bank_id, manage=True)
        if payload.get("bank_id"): self.access.require_bank(payload["bank_id"], manage=True); q.bank_id = payload["bank_id"]
        target_bank_id = payload.get("bank_id") or q.bank_id
        if payload.get("knowledge_point_id") is not None:
            kp = self.db.get(KnowledgePoint, payload["knowledge_point_id"])
            if kp is None or kp.bank_id != target_bank_id: raise AppError("知识点不属于当前题库")
        if payload.get("knowledge_point_id") is not None: q.knowledge_point_id = payload["knowledge_point_id"]
        if payload.get("type"): q.type = payload["type"].upper()
        if payload.get("title") is not None: q.title = payload["title"]
        if payload.get("difficulty"): q.difficulty = payload["difficulty"].upper()
        if payload.get("score") is not None: q.score = _decimal(payload["score"])
        if payload.get("correct_answer") is not None: q.correct_answer = payload["correct_answer"]
        if "analysis" in payload: q.analysis = payload["analysis"]
        if payload.get("status") is not None: q.status = payload["status"]
        if payload.get("options") is not None:
            self.db.execute(delete(QuestionOption).where(QuestionOption.question_id == q.id))
            for idx, opt in enumerate(payload["options"]):
                self.db.add(QuestionOption(question_id=q.id, option_key=opt["option_key"], option_text=opt["option_text"], sort_order=opt.get("sort_order") if opt.get("sort_order") is not None else idx + 1))
        self.db.commit(); return self.get_question(q.id)
    def delete_question(self, question_id: int):
        q = self.db.get(Question, question_id)
        if q is None: raise AppError("题目不存在")
        self.access.require_bank(q.bank_id, manage=True); q.status = 0; self.db.commit()

class PracticeService:
    def __init__(self, db: Session, user: CurrentUser):
        self.db = db; self.user = user; self.access = QuestionBankAccessService(db, user); self.question_service = QuestionService(db, user)
    def list_practice_questions(self, knowledge_point_id=None, bank_id=None, limit=20):
        query = select(Question).where(Question.status == 1)
        authorized = self.access.current_authorized_bank_ids()
        if self.user.role_code != "ADMIN":
            if not authorized: return []
            query = query.where(Question.bank_id.in_(authorized))
        if bank_id: self.access.require_bank(bank_id); query = query.where(Question.bank_id == bank_id)
        if knowledge_point_id: query = query.where(Question.knowledge_point_id == knowledge_point_id)
        rows = self.db.scalars(query.order_by(Question.id.asc()).limit(min(limit, 100))).all()
        options_map = self.question_service.attach_options(rows)
        return [serialize_question(q, options_map.get(q.id, [])) for q in rows]
    def submit(self, question_id, user_answer, duration_seconds=0, exam_record_id=None, record_wrong=True):
        question = self.db.get(Question, question_id)
        if question is None: raise AppError("题目不存在")
        self.access.require_bank(question.bank_id)
        manual = answer_evaluator.requires_manual_review(question.type)
        correct = answer_evaluator.matches(question.type, question.correct_answer, user_answer)
        self.db.add(AnswerRecord(user_id=self.user.id, question_id=question_id, bank_id=question.bank_id, exam_record_id=exam_record_id, user_answer=user_answer, correct=1 if correct else 0, duration_seconds=duration_seconds or 0, answered_at=datetime.now()))
        if record_wrong and not correct and not manual: self._upsert_wrong(question)
        self.db.commit()
        return {"correct": correct, "manualReview": manual, "correctAnswer": question.correct_answer, "analysis": question.analysis, "userAnswer": user_answer, "questionId": question_id}
    def _upsert_wrong(self, question: Question):
        wrong = self.db.scalar(select(WrongQuestion).where(WrongQuestion.user_id == self.user.id, WrongQuestion.question_id == question.id))
        now = datetime.now()
        if wrong is None:
            self.db.add(WrongQuestion(user_id=self.user.id, question_id=question.id, bank_id=question.bank_id, mastered=0, wrong_count=1, last_wrong_at=now))
        else:
            wrong.bank_id = question.bank_id; wrong.wrong_count = (wrong.wrong_count or 0) + 1; wrong.mastered = 0; wrong.last_wrong_at = now

class ExamService:
    def __init__(self, db: Session, user: CurrentUser):
        self.db = db; self.user = user; self.access = QuestionBankAccessService(db, user)
        self.question_service = QuestionService(db, user); self.practice_service = PracticeService(db, user)
    def start(self, paper_id: int):
        paper = self.db.get(Paper, paper_id)
        if paper is None or paper.status != 1: raise AppError("试卷不存在或已停用")
        self.access.require_bank(paper.bank_id)
        record = ExamRecord(user_id=self.user.id, paper_id=paper_id, bank_id=paper.bank_id, score=Decimal("0"), total_score=Decimal("0"), start_time=datetime.now())
        self.db.add(record); self.db.flush()
        paper_questions = self.db.scalars(select(PaperQuestion).where(PaperQuestion.paper_id == paper_id).order_by(PaperQuestion.sort_order.asc())).all()
        if paper_questions:
            q_ids = [pq.question_id for pq in paper_questions]
            questions = self.db.scalars(select(Question).where(Question.id.in_(q_ids))).all(); qmap = {q.id: q for q in questions}
            ordered = [qmap[i] for i in q_ids if i in qmap]
        else:
            ordered = self.db.scalars(select(Question).where(Question.status == 1, Question.bank_id == paper.bank_id).limit(20)).all()
        options_map = self.question_service.attach_options(ordered); self.db.commit()
        return {"examRecordId": record.id, "paperId": paper.id, "paperName": paper.name, "durationMinutes": paper.duration_minutes, "questions": [serialize_question(q, options_map.get(q.id, []), hide_answer=True) for q in ordered]}
    def submit(self, exam_id: int, answers, duration_seconds: int = 0):
        record = self.db.get(ExamRecord, exam_id)
        if record is None or record.user_id != self.user.id: raise AppError("考试记录不存在")
        if record.submit_time is not None: raise AppError("该考试已提交")
        paper_questions = self.db.scalars(select(PaperQuestion).where(PaperQuestion.paper_id == record.paper_id).order_by(PaperQuestion.sort_order.asc())).all()
        score_map = {pq.question_id: _decimal(pq.score) for pq in paper_questions}
        answer_map = {}
        for item in answers:
            qid = int(item.get("question_id") or item.get("questionId"))
            if qid not in score_map: raise AppError("提交了不属于当前试卷的题目")
            answer_map[qid] = item.get("user_answer") if item.get("user_answer") is not None else item.get("userAnswer")
        total = sum(score_map.values(), Decimal("0")); got = Decimal("0"); wrongs = []; details = []
        questions = self.db.scalars(select(Question).where(Question.id.in_(list(score_map)))).all() if score_map else []
        question_map = {q.id: q for q in questions}
        options_map = self.question_service.attach_options(questions)
        for qid, q_score in score_map.items():
            question = question_map.get(qid)
            if question is None: raise AppError("试卷包含不存在的题目")
            user_answer = answer_map.get(qid)
            result = self.practice_service.submit(question_id=qid, user_answer=user_answer, duration_seconds=0, exam_record_id=exam_id, record_wrong=True)
            if result["correct"]: got += q_score
            else: wrongs.append({"questionId": qid, "title": question.title, "userAnswer": user_answer, "correctAnswer": question.correct_answer, "analysis": question.analysis, "type": question.type})
            detail = serialize_question(question, options_map.get(qid, []))
            detail.update({"userAnswer": user_answer, "correct": result["correct"], "manualReview": result["manualReview"]})
            details.append(detail)
        record.score = got; record.total_score = total; record.duration_seconds = duration_seconds or 0; record.submit_time = datetime.now(); self.db.commit()
        rate = float(got / total * 100) if total > 0 else 0.0
        paper = self.db.get(Paper, record.paper_id)
        return {"examRecordId": record.id, "paperName": paper.name if paper else "", "record": {"id": record.id, "score": float(got), "totalScore": float(total), "scoreRate": round(rate, 2), "durationSeconds": record.duration_seconds}, "score": float(got), "totalScore": float(total), "scoreRate": round(rate, 2), "wrongQuestions": wrongs, "details": details, "ranking": None, "durationSeconds": record.duration_seconds}
    def records(self):
        authorized = self.access.current_authorized_bank_ids()
        query = select(ExamRecord).where(ExamRecord.user_id == self.user.id)
        if self.user.role_code != "ADMIN" and authorized: query = query.where(ExamRecord.bank_id.in_(authorized))
        rows = self.db.scalars(query.order_by(ExamRecord.id.desc()).limit(100)).all()
        paper_ids = [r.paper_id for r in rows]
        papers = {p.id: p for p in self.db.scalars(select(Paper).where(Paper.id.in_(paper_ids))).all()} if paper_ids else {}
        return [{"id": r.id, "paperId": r.paper_id, "paperName": papers[r.paper_id].name if r.paper_id in papers else "", "bankId": r.bank_id, "score": float(r.score or 0), "totalScore": float(r.total_score or 0), "durationSeconds": r.duration_seconds or 0, "startTime": r.start_time.isoformat(sep=" ") if r.start_time else None, "submitTime": r.submit_time.isoformat(sep=" ") if r.submit_time else None} for r in rows]
    def review(self, exam_id: int):
        record = self.db.get(ExamRecord, exam_id)
        if record is None or record.user_id != self.user.id: raise AppError("考试记录不存在")
        answers = self.db.scalars(select(AnswerRecord).where(AnswerRecord.exam_record_id == exam_id)).all()
        q_ids = [a.question_id for a in answers]
        questions = {q.id: q for q in self.db.scalars(select(Question).where(Question.id.in_(q_ids))).all()} if q_ids else {}
        options_map = self.question_service.attach_options(list(questions.values())); items = []
        for a in answers:
            q = questions.get(a.question_id)
            if not q: continue
            item = serialize_question(q, options_map.get(q.id, [])); item["userAnswer"] = a.user_answer; item["correct"] = bool(a.correct); items.append(item)
        paper = self.db.get(Paper, record.paper_id)
        return {"examRecordId": record.id, "paperName": paper.name if paper else "", "score": float(record.score or 0), "totalScore": float(record.total_score or 0), "answers": items, "details": items, "ranking": None, "record": {"id": record.id, "score": float(record.score or 0), "totalScore": float(record.total_score or 0), "durationSeconds": record.duration_seconds or 0}}
    def delete_record(self, exam_id: int):
        record = self.db.get(ExamRecord, exam_id)
        if record is None or record.user_id != self.user.id: raise AppError("考试记录不存在")
        self.db.execute(delete(AnswerRecord).where(AnswerRecord.exam_record_id == exam_id)); self.db.delete(record); self.db.commit()
    def clear_records(self):
        rows = self.db.scalars(select(ExamRecord).where(ExamRecord.user_id == self.user.id)).all(); ids = [r.id for r in rows]
        if ids:
            self.db.execute(delete(AnswerRecord).where(AnswerRecord.exam_record_id.in_(ids)))
            self.db.execute(delete(ExamRecord).where(ExamRecord.id.in_(ids))); self.db.commit()

class WrongQuestionService:
    def __init__(self, db: Session, user: CurrentUser):
        self.db = db; self.user = user; self.question_service = QuestionService(db, user)
    def list_items(self):
        rows = self.db.scalars(select(WrongQuestion).where(WrongQuestion.user_id == self.user.id).order_by(WrongQuestion.last_wrong_at.desc())).all(); result = []
        for row in rows:
            q = self.db.get(Question, row.question_id)
            result.append({"id": row.id, "questionId": row.question_id, "bankId": row.bank_id, "mastered": row.mastered, "wrongCount": row.wrong_count, "lastWrongAt": row.last_wrong_at.isoformat(sep=" ") if row.last_wrong_at else None, "title": q.title if q else "", "type": q.type if q else "", "difficulty": q.difficulty if q else ""})
        return result
    def detail(self, wrong_id: int):
        row = self.db.get(WrongQuestion, wrong_id)
        if row is None or row.user_id != self.user.id: raise AppError("错题不存在")
        qdata = self.question_service.get_question(row.question_id)
        answers = self.db.scalars(select(AnswerRecord).where(AnswerRecord.user_id == self.user.id, AnswerRecord.question_id == row.question_id, AnswerRecord.correct == 0).order_by(AnswerRecord.id.desc()).limit(20)).all()
        qdata["wrongId"] = row.id; qdata["wrongCount"] = row.wrong_count; qdata["mastered"] = row.mastered
        qdata["history"] = [{"userAnswer": a.user_answer, "answeredAt": a.answered_at.isoformat(sep=" ") if a.answered_at else None, "source": "模拟考试" if a.exam_record_id else "章节练习"} for a in answers]
        return qdata
    def add_question(self, question_id: int):
        q = self.db.get(Question, question_id)
        if q is None: raise AppError("题目不存在")
        exists = self.db.scalar(select(WrongQuestion).where(WrongQuestion.user_id == self.user.id, WrongQuestion.question_id == question_id))
        if exists:
            exists.wrong_count = (exists.wrong_count or 0) + 1; exists.mastered = 0; exists.last_wrong_at = datetime.now()
        else:
            self.db.add(WrongQuestion(user_id=self.user.id, question_id=question_id, bank_id=q.bank_id, mastered=0, wrong_count=1, last_wrong_at=datetime.now()))
        self.db.commit()
    def mark_mastered(self, wrong_id: int):
        row = self.db.get(WrongQuestion, wrong_id)
        if row is None or row.user_id != self.user.id: raise AppError("错题不存在")
        row.mastered = 1; self.db.commit()
    def delete_one(self, wrong_id: int):
        row = self.db.get(WrongQuestion, wrong_id)
        if row is None or row.user_id != self.user.id: raise AppError("错题不存在")
        self.db.delete(row); self.db.commit()
    def clear(self):
        self.db.execute(delete(WrongQuestion).where(WrongQuestion.user_id == self.user.id)); self.db.commit()

class RecommendationService:
    def __init__(self, db: Session, user: CurrentUser):
        self.db = db; self.user = user; self.question_service = QuestionService(db, user)
    def next_practice(self):
        wrongs = self.db.scalars(select(WrongQuestion).where(WrongQuestion.user_id == self.user.id, WrongQuestion.mastered == 0)).all()
        if not wrongs:
            authorized = QuestionBankAccessService(self.db, self.user).current_authorized_bank_ids()
            query = select(Question).where(Question.status == 1)
            if self.user.role_code != "ADMIN": query = query.where(Question.bank_id.in_(authorized)) if authorized else query.where(Question.id == -1)
            questions = self.db.scalars(query.limit(5)).all()
            options_map = self.question_service.attach_options(questions)
            return {"reason": "暂无错题，随机推荐练习", "knowledgePointId": None, "questions": [serialize_question(q, options_map.get(q.id, [])) for q in questions]}
        q_ids = [w.question_id for w in wrongs]
        wrong_questions = self.db.scalars(select(Question).where(Question.id.in_(q_ids))).all(); kp_count = {}
        for q in wrong_questions: kp_count[q.knowledge_point_id] = kp_count.get(q.knowledge_point_id, 0) + 1
        target_kp = max(kp_count.items(), key=lambda x: x[1])[0]
        authorized = QuestionBankAccessService(self.db, self.user).current_authorized_bank_ids()
        query = select(Question).where(Question.status == 1, Question.knowledge_point_id == target_kp)
        if self.user.role_code != "ADMIN": query = query.where(Question.bank_id.in_(authorized)) if authorized else query.where(Question.id == -1)
        questions = self.db.scalars(query.limit(10)).all()
        options_map = self.question_service.attach_options(questions)
        kp = self.db.get(KnowledgePoint, target_kp)
        reason = f"根据错题推荐薄弱知识点：{kp.name if kp else target_kp}"
        self.db.add(RecommendationRecord(user_id=self.user.id, knowledge_point_id=target_kp, reason=reason)); self.db.commit()
        return {"reason": reason, "knowledgePointId": target_kp, "questions": [serialize_question(q, options_map.get(q.id, [])) for q in questions]}

class DashboardService:
    def __init__(self, db: Session, user: Optional[CurrentUser] = None): self.db = db; self.user = user
    def summary(self):
        bank_ids = None
        if self.user and self.user.role_code != "ADMIN":
            bank_ids = QuestionBankAccessService(self.db, self.user).current_authorized_bank_ids()
        user_query = select(func.count()).select_from(User)
        question_query = select(func.count()).select_from(Question).where(Question.status == 1)
        kp_query = select(func.count()).select_from(KnowledgePoint)
        paper_query = select(func.count()).select_from(Paper).where(Paper.status == 1)
        bank_query = select(func.count()).select_from(QuestionBank).where(QuestionBank.status == 1)
        exam_query = select(func.count()).select_from(ExamRecord)
        wrong_query = select(func.count()).select_from(WrongQuestion)
        if self.user and self.user.role_code != "ADMIN":
            user_query = user_query.where(User.tenant_id == self.user.tenant_id)
            if bank_ids:
                question_query = question_query.where(Question.bank_id.in_(bank_ids))
                kp_query = kp_query.where(KnowledgePoint.bank_id.in_(bank_ids))
                paper_query = paper_query.where(Paper.bank_id.in_(bank_ids))
                bank_query = bank_query.where(QuestionBank.id.in_(bank_ids))
                exam_query = exam_query.where(ExamRecord.bank_id.in_(bank_ids))
                wrong_query = wrong_query.where(WrongQuestion.bank_id.in_(bank_ids))
            else:
                question_query = question_query.where(Question.id == -1)
                kp_query = kp_query.where(KnowledgePoint.id == -1)
                paper_query = paper_query.where(Paper.id == -1)
                bank_query = bank_query.where(QuestionBank.id == -1)
                exam_query = exam_query.where(ExamRecord.id == -1)
                wrong_query = wrong_query.where(WrongQuestion.id == -1)
        return {
            "userCount": self.db.scalar(user_query) or 0,
            "questionCount": self.db.scalar(question_query) or 0,
            "knowledgePointCount": self.db.scalar(kp_query) or 0,
            "paperCount": self.db.scalar(paper_query) or 0,
            "bankCount": self.db.scalar(bank_query) or 0,
            "examCount": self.db.scalar(exam_query) or 0,
            "wrongCount": self.db.scalar(wrong_query) or 0,
            "noticeCount": self.db.scalar(select(func.count()).select_from(Notice).where(Notice.status == 1)) or 0,
        }

class StatisticsService:
    def __init__(self, db: Session, user: CurrentUser): self.db = db; self.user = user
    def student_overview(self):
        total = self.db.scalar(select(func.count()).select_from(AnswerRecord).where(AnswerRecord.user_id == self.user.id)) or 0
        correct = self.db.scalar(select(func.count()).select_from(AnswerRecord).where(AnswerRecord.user_id == self.user.id, AnswerRecord.correct == 1)) or 0
        wrong = self.db.scalar(select(func.count()).select_from(WrongQuestion).where(WrongQuestion.user_id == self.user.id, WrongQuestion.mastered == 0)) or 0
        recent = self.db.scalars(select(ExamRecord).where(ExamRecord.user_id == self.user.id).order_by(ExamRecord.id.desc()).limit(10)).all()
        rate = round((correct / total) * 100, 2) if total else 0
        return {"totalAnswerCount": total, "correctCount": correct, "correctRate": rate, "wrongCount": wrong, "suggestion": "优先复习错题本中的薄弱知识点" if wrong else "继续保持，可尝试模拟考试巩固", "recentExams": [{"id": r.id, "paperId": r.paper_id, "score": float(r.score or 0), "totalScore": float(r.total_score or 0), "submitTime": r.submit_time.isoformat(sep=" ") if r.submit_time else None} for r in recent]}
