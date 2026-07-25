from __future__ import annotations
import json
from datetime import datetime, timedelta
from decimal import Decimal
from typing import List, Optional
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session
from app.core.deps import AppError, CurrentUser
from app.models import AnswerRecord, ExamRecord, ExamTask, ExamTaskAiReport, ExamTaskQuestionSnapshot, ExamTaskUser, Paper, PaperQuestion, Question, QuestionOption, User, UserQuestionBank
from app.services.ai_service import AiService
from app.services.bank_access_service import QuestionBankAccessService
from app.services.business_services import ExamService, QuestionService
from app.utils import answer_evaluator
from app.utils.paging import page_params, page_result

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

class ExamTaskService:
    def __init__(self, db: Session, user: CurrentUser):
        self.db = db; self.user = user; self.access = QuestionBankAccessService(db, user)
        self.exam_service = ExamService(db, user)

    def admin_list(self, name=None, status=None, current=None, size=None):
        query = select(ExamTask); count_q = select(func.count()).select_from(ExamTask)
        if self.user.role_code != "ADMIN":
            query = query.where(ExamTask.tenant_id == self.user.tenant_id); count_q = count_q.where(ExamTask.tenant_id == self.user.tenant_id)
        if name:
            query = query.where(ExamTask.name.like(f"%{name}%")); count_q = count_q.where(ExamTask.name.like(f"%{name}%"))
        if status is not None:
            query = query.where(ExamTask.status == status); count_q = count_q.where(ExamTask.status == status)
        query = query.order_by(ExamTask.id.desc())
        if current is not None or size is not None:
            page, page_size, offset = page_params(current, size)
            rows = self.db.scalars(query.offset(offset).limit(page_size)).all()
            total = self.db.scalar(count_q) or 0
            return page_result([self._admin_ser(r) for r in rows], total, page, page_size)
        return [self._admin_ser(r) for r in self.db.scalars(query).all()]

    def admin_detail(self, task_id: int):
        task = self._get_task(task_id, admin=True)
        data = self._admin_ser(task)
        data["userIds"] = list(self.db.scalars(select(ExamTaskUser.user_id).where(ExamTaskUser.task_id == task_id)).all())
        return data

    def candidates(self, paper_id: int):
        paper = self.db.get(Paper, paper_id)
        if paper is None: raise AppError("试卷不存在")
        self.access.require_bank(paper.bank_id)
        rows = self.db.scalars(select(User).join(UserQuestionBank, UserQuestionBank.user_id == User.id).where(UserQuestionBank.bank_id == paper.bank_id, User.status == 1, User.role_code == "STUDENT")).all()
        seen=set(); result=[]
        for u in rows:
            if u.id in seen: continue
            seen.add(u.id); result.append({"id": u.id, "username": u.username, "realName": u.real_name, "roleCode": u.role_code})
        if not result:
            users = self.db.scalars(select(User).where(User.role_code == "STUDENT", User.status == 1, User.tenant_id == self.user.tenant_id)).all()
            result = [{"id": u.id, "username": u.username, "realName": u.real_name, "roleCode": u.role_code} for u in users]
        return result

    def save(self, payload: dict, task_id: Optional[int] = None):
        paper_id = int(payload.get("paperId") or payload.get("paper_id") or 0)
        paper = self.db.get(Paper, paper_id)
        if paper is None: raise AppError("试卷不存在")
        self.access.require_bank(paper.bank_id, manage=True)
        name = (payload.get("name") or "").strip()
        if not name: raise AppError("任务名称不能为空")
        user_ids = payload.get("userIds") or payload.get("user_ids") or []
        if len(set(int(uid) for uid in user_ids)) != len(user_ids): raise AppError("参考用户不能重复")
        if user_ids:
            valid_users = self.db.scalars(select(User).where(User.id.in_([int(uid) for uid in user_ids]), User.role_code == "STUDENT", User.status == 1, User.tenant_id == self.user.tenant_id)).all()
            if len(valid_users) != len(set(int(uid) for uid in user_ids)): raise AppError("参考用户不存在或不属于当前租户")
        schedule_type = payload.get("scheduleType") or payload.get("schedule_type") or "PERMANENT"
        if schedule_type not in {"FIXED", "WINDOW", "DEADLINE", "PERMANENT"}: raise AppError("排期类型不正确")
        start_time = _parse_dt(payload.get("startTime") or payload.get("start_time"))
        end_time = _parse_dt(payload.get("endTime") or payload.get("end_time"))
        result_publish_type = payload.get("resultPublishType") or payload.get("result_publish_type") or "IMMEDIATE"
        if result_publish_type not in {"IMMEDIATE", "AFTER_END"}: raise AppError("成绩发布方式不正确")
        if schedule_type in {"FIXED", "WINDOW"} and start_time is None: raise AppError("请设置考试开始时间")
        if schedule_type in {"WINDOW", "DEADLINE"} and end_time is None: raise AppError("请设置考试截止时间")
        if start_time and end_time and end_time <= start_time: raise AppError("截止时间必须晚于开始时间")
        if task_id is None:
            task = ExamTask(tenant_id=self.user.tenant_id, bank_id=paper.bank_id, paper_id=paper_id, name=name, description=payload.get("description"), schedule_type=schedule_type, start_time=start_time, end_time=end_time, max_attempts=max(1, int(payload.get("maxAttempts") or payload.get("max_attempts") or 1)), pass_score=_decimal(payload.get("passScore") or payload.get("pass_score")) if (payload.get("passScore") is not None or payload.get("pass_score") is not None) else None, stop_after_pass=int(payload.get("stopAfterPass") if payload.get("stopAfterPass") is not None else payload.get("stop_after_pass") if payload.get("stop_after_pass") is not None else 1), result_publish_type=result_publish_type, notify_enabled=int(payload.get("notifyEnabled") if payload.get("notifyEnabled") is not None else payload.get("notify_enabled") if payload.get("notify_enabled") is not None else 1), status=0, created_by=self.user.id)
            self.db.add(task); self.db.flush()
        else:
            task = self._get_task(task_id, admin=True)
            if task.status == 1: raise AppError("已发布任务请先关闭再修改")
            task.paper_id = paper_id; task.bank_id = paper.bank_id; task.name = name; task.description = payload.get("description")
            task.schedule_type = schedule_type
            task.start_time = start_time; task.end_time = end_time
            if payload.get("maxAttempts") is not None or payload.get("max_attempts") is not None: task.max_attempts = int(payload.get("maxAttempts") or payload.get("max_attempts"))
            if payload.get("passScore") is not None or payload.get("pass_score") is not None: task.pass_score = _decimal(payload.get("passScore") if payload.get("passScore") is not None else payload.get("pass_score"))
            if "passScore" in payload and payload.get("passScore") is None: task.pass_score = None
            if payload.get("stopAfterPass") is not None or payload.get("stop_after_pass") is not None: task.stop_after_pass = int(payload.get("stopAfterPass") if payload.get("stopAfterPass") is not None else payload.get("stop_after_pass"))
            if payload.get("notifyEnabled") is not None or payload.get("notify_enabled") is not None: task.notify_enabled = int(payload.get("notifyEnabled") if payload.get("notifyEnabled") is not None else payload.get("notify_enabled"))
            task.result_publish_type = result_publish_type
        self.db.flush(); self.db.execute(delete(ExamTaskUser).where(ExamTaskUser.task_id == task.id))
        for uid in user_ids: self.db.add(ExamTaskUser(task_id=task.id, user_id=int(uid), status="ASSIGNED"))
        self.db.commit(); return self.admin_detail(task.id)

    def publish(self, task_id: int):
        task = self._get_task(task_id, admin=True)
        users = self.db.scalars(select(ExamTaskUser).where(ExamTaskUser.task_id == task_id)).all()
        if not users: raise AppError("请先选择参考用户")
        self.db.execute(delete(ExamTaskQuestionSnapshot).where(ExamTaskQuestionSnapshot.task_id == task_id))
        pqs = self.db.scalars(select(PaperQuestion).where(PaperQuestion.paper_id == task.paper_id).order_by(PaperQuestion.sort_order.asc())).all()
        if not pqs: raise AppError("试卷中没有题目")
        for idx, pq in enumerate(pqs):
            q = self.db.get(Question, pq.question_id)
            if q is None: continue
            options = self.db.scalars(select(QuestionOption).where(QuestionOption.question_id == q.id).order_by(QuestionOption.sort_order.asc())).all()
            self.db.add(ExamTaskQuestionSnapshot(task_id=task_id, original_question_id=q.id, knowledge_point_id=q.knowledge_point_id, type=q.type, title=q.title, options_json=json.dumps([{"optionKey": o.option_key, "optionText": o.option_text} for o in options], ensure_ascii=False), correct_answer=q.correct_answer, analysis=q.analysis, score=_decimal(pq.score), sort_order=idx + 1))
        task.status = 1; task.published_at = datetime.now(); self.db.commit(); return self.admin_detail(task_id)

    def close(self, task_id: int):
        task = self._get_task(task_id, admin=True)
        now = datetime.now()
        open_records = self.db.scalars(select(ExamRecord).where(ExamRecord.task_id == task_id, ExamRecord.submit_time.is_(None))).all()
        scheduler = ExamTaskScheduler(self.db)
        for record in open_records: scheduler.force_submit_record(record.id, now=now)
        scheduler.finalize_assignments(task)
        task.status = 2; task.updated_at = now; self.db.commit(); return self.admin_detail(task_id)

    def delete(self, task_id: int):
        task = self._get_task(task_id, admin=True)
        if task.status == 1: raise AppError("请先关闭任务再删除")
        self.db.execute(delete(ExamTaskUser).where(ExamTaskUser.task_id == task_id))
        self.db.execute(delete(ExamTaskQuestionSnapshot).where(ExamTaskQuestionSnapshot.task_id == task_id))
        self.db.execute(delete(ExamTaskAiReport).where(ExamTaskAiReport.task_id == task_id))
        self.db.delete(task); self.db.commit()

    def report(self, task_id: int):
        task = self._get_task(task_id, admin=True)
        records = self.db.scalars(select(ExamRecord).where(ExamRecord.task_id == task_id, ExamRecord.submit_time.is_not(None))).all()
        assignments = self.db.scalars(select(ExamTaskUser).where(ExamTaskUser.task_id == task_id)).all()
        scores = [float(r.score or 0) for r in records]
        durations = [int(r.duration_seconds or 0) for r in records]
        sorted_scores = sorted(scores)
        median = 0
        if sorted_scores:
            middle = len(sorted_scores) // 2
            median = sorted_scores[middle] if len(sorted_scores) % 2 else (sorted_scores[middle - 1] + sorted_scores[middle]) / 2
        started_users = {r.user_id for r in self.db.scalars(select(ExamRecord).where(ExamRecord.task_id == task_id)).all()}
        passed = sum(1 for link in assignments if link.status == "PASSED")
        distribution_ranges = [("0-59", 0, 60), ("60-69", 60, 70), ("70-79", 70, 80), ("80-89", 80, 90), ("90-100", 90, 101)]
        score_distribution = [{"label": label, "value": sum(1 for score in scores if low <= score < high)} for label, low, high in distribution_ranges]
        trend_map = {}
        for record in records:
            key = record.submit_time.date().isoformat() if record.submit_time else ""
            if key: trend_map[key] = trend_map.get(key, 0) + 1
        user_ids = [link.user_id for link in assignments]
        users = {u.id: u for u in self.db.scalars(select(User).where(User.id.in_(user_ids))).all()} if user_ids else {}
        user_rows = []
        for link in assignments:
            account = users.get(link.user_id)
            user_rows.append({"userId": link.user_id, "username": account.username if account else "", "realName": account.real_name if account else "", "status": link.status, "attemptsUsed": link.attempts_used, "bestScore": float(link.best_score or 0), "completedAt": link.completed_at.isoformat(sep=" ") if link.completed_at else None})
        kp_stats = {}
        answers = self.db.scalars(select(AnswerRecord).where(AnswerRecord.exam_record_id.in_([r.id for r in records]))).all() if records else []
        q_ids = [a.question_id for a in answers]
        questions = {q.id: q for q in self.db.scalars(select(Question).where(Question.id.in_(q_ids))).all()} if q_ids else {}
        for answer in answers:
            question = questions.get(answer.question_id)
            if question is None: continue
            stat = kp_stats.setdefault(question.knowledge_point_id, {"total": 0, "correct": 0})
            stat["total"] += 1; stat["correct"] += 1 if answer.correct else 0
        knowledge_stats = []
        for kp_id, stat in kp_stats.items():
            from app.models import KnowledgePoint
            kp = self.db.get(KnowledgePoint, kp_id) if kp_id else None
            knowledge_stats.append({"knowledgePointId": kp_id, "name": kp.name if kp else "未分类", "total": stat["total"], "correct": stat["correct"], "accuracy": round(stat["correct"] * 100 / stat["total"], 2) if stat["total"] else 0})
        ai_report = self.db.scalar(select(ExamTaskAiReport).where(ExamTaskAiReport.task_id == task_id))
        assigned = len(assignments); started = len(started_users)
        return {
            "task": self._admin_ser(task),
            "summary": {"assigned": assigned, "started": started, "participationRate": round(started * 100 / assigned, 2) if assigned else 0, "passed": passed, "passRate": round(passed * 100 / assigned, 2) if assigned else 0, "averageScore": round(sum(scores) / len(scores), 2) if scores else 0, "medianScore": round(median, 2), "highestScore": max(scores) if scores else 0, "lowestScore": min(scores) if scores else 0, "averageDuration": round(sum(durations) / len(durations), 2) if durations else 0},
            "scoreDistribution": score_distribution,
            "trend": [{"date": key, "count": trend_map[key]} for key in sorted(trend_map)],
            "knowledgeStats": knowledge_stats,
            "users": user_rows,
            "aiReport": {"content": ai_report.content, "generatedAt": ai_report.generated_at.isoformat(sep=" ") if ai_report.generated_at else None} if ai_report else None,
            "records": [self._record_ser(r) for r in records],
        }

    def generate_ai_report(self, task_id: int):
        report = self.report(task_id)
        content = AiService(self.db, self.user).chat("请基于以下考试任务统计写一份简要分析报告（中文）：\n" + json.dumps(report, ensure_ascii=False), system="你是考试数据分析助手")
        row = self.db.scalar(select(ExamTaskAiReport).where(ExamTaskAiReport.task_id == task_id))
        if row is None: self.db.add(ExamTaskAiReport(task_id=task_id, content=content, generated_by=self.user.id))
        else: row.content = content; row.generated_by = self.user.id; row.generated_at = datetime.now()
        self.db.commit(); return {"taskId": task_id, "content": content}

    def my_tasks(self, mark_read: bool = False):
        links = self.db.scalars(select(ExamTaskUser).where(ExamTaskUser.user_id == self.user.id)).all(); result=[]
        now = datetime.now()
        for link in links:
            task = self.db.get(ExamTask, link.task_id)
            if task is None or task.status == 0: continue
            paper = self.db.get(Paper, task.paper_id)
            records = self.db.scalars(select(ExamRecord).where(ExamRecord.task_id == task.id, ExamRecord.user_id == self.user.id).order_by(ExamRecord.id.desc())).all()
            open_record = next((record for record in records if record.submit_time is None), None)
            remaining = max(0, int(task.max_attempts or 1) - int(link.attempts_used or 0))
            within_time = (not task.start_time or now >= task.start_time) and (not task.end_time or now <= task.end_time)
            available = task.status == 1 and within_time and (open_record is not None or remaining > 0) and not (task.stop_after_pass and link.status == "PASSED")
            pending = task.result_publish_type == "AFTER_END" and task.end_time is not None and now < task.end_time
            display_status = "SUBMITTED" if link.status == "COMPLETED" else link.status
            result.append({"id": task.id, "name": task.name, "description": task.description, "status": task.status, "paperId": task.paper_id, "paperName": paper.name if paper else "", "scheduleType": task.schedule_type, "startTime": task.start_time.isoformat(sep=" ") if task.start_time else None, "endTime": task.end_time.isoformat(sep=" ") if task.end_time else None, "maxAttempts": task.max_attempts, "attemptsUsed": link.attempts_used, "remainingAttempts": remaining, "bestScore": float(link.best_score or 0), "passScore": float(task.pass_score) if task.pass_score is not None else None, "userStatus": link.status, "assignmentStatus": display_status, "resultPublishType": task.result_publish_type, "resultPending": pending, "available": available, "unread": link.read_at is None, "activeRecordId": open_record.id if open_record else None, "records": [self._record_ser(record) for record in records if record.submit_time is not None]})
            if mark_read and link.read_at is None: link.read_at = now
        if mark_read: self.db.commit()
        return result

    def start(self, task_id: int):
        task = self.db.get(ExamTask, task_id)
        if task is None or task.status != 1: raise AppError("考试任务不存在或未发布")
        link = self.db.scalar(select(ExamTaskUser).where(ExamTaskUser.task_id == task_id, ExamTaskUser.user_id == self.user.id))
        if link is None: raise AppError("你不在该考试任务名单中")
        now = datetime.now()
        if task.start_time and now < task.start_time: raise AppError("考试尚未开始")
        if task.end_time and now > task.end_time: raise AppError("考试已截止")
        if task.stop_after_pass and link.status == "PASSED": raise AppError("已通过考试，不能重复作答")
        existing = self.db.scalar(select(ExamRecord).where(ExamRecord.task_id == task_id, ExamRecord.user_id == self.user.id, ExamRecord.submit_time.is_(None)).order_by(ExamRecord.id.desc()))
        if existing is not None:
            return self._start_payload(task, existing)
        if link.attempts_used >= (task.max_attempts or 1): raise AppError("已达到最大作答次数")
        record = ExamRecord(user_id=self.user.id, paper_id=task.paper_id, bank_id=task.bank_id, task_id=task.id, attempt_no=(link.attempts_used or 0)+1, score=Decimal("0"), total_score=Decimal("0"), start_time=now)
        self.db.add(record); self.db.flush(); link.attempts_used = (link.attempts_used or 0)+1; link.status = "IN_PROGRESS"
        self.db.commit()
        return self._start_payload(task, record)

    def save_draft(self, exam_record_id: int, answers: List[dict]):
        record = self.db.get(ExamRecord, exam_record_id)
        if record is None or record.user_id != self.user.id or not record.task_id: raise AppError("考试记录不存在")
        if record.submit_time is not None: raise AppError("已交卷，不能再保存草稿")
        task = self.db.get(ExamTask, record.task_id)
        if task is None or datetime.now() >= ExamTaskScheduler(self.db).record_deadline(task, record): raise AppError("考试已截止")
        valid_ids = set(self.db.scalars(select(ExamTaskQuestionSnapshot.original_question_id).where(ExamTaskQuestionSnapshot.task_id == record.task_id)).all())
        self.db.execute(delete(AnswerRecord).where(AnswerRecord.exam_record_id == exam_record_id))
        for item in answers:
            qid = item.get("questionId") or item.get("question_id")
            if qid is None or int(qid) not in valid_ids: raise AppError("草稿包含不属于当前考试的题目")
            self.db.add(AnswerRecord(user_id=self.user.id, question_id=int(qid), bank_id=record.bank_id, exam_record_id=exam_record_id, user_answer=item.get("userAnswer") if item.get("userAnswer") is not None else item.get("user_answer"), correct=0, duration_seconds=int(item.get("durationSeconds") or item.get("duration_seconds") or 0), answered_at=datetime.now()))
        self.db.commit(); return {"examRecordId": exam_record_id, "saved": len(answers)}

    def submit(self, exam_record_id: int, answers: List[dict], duration_seconds: int = 0, forced: bool = False):
        record = self.db.get(ExamRecord, exam_record_id)
        if record is None or record.user_id != self.user.id or not record.task_id: raise AppError("考试记录不存在")
        if record.submit_time is not None: raise AppError("该考试已提交")
        task = self.db.get(ExamTask, record.task_id)
        if task is None: raise AppError("考试任务不存在")
        now = datetime.now()
        deadline = ExamTaskScheduler(self.db).record_deadline(task, record)
        server_forced = forced or now >= deadline
        snaps = self.db.scalars(select(ExamTaskQuestionSnapshot).where(ExamTaskQuestionSnapshot.task_id == record.task_id)).all()
        snap_map = {s.original_question_id: s for s in snaps}; answer_map = {}
        for item in answers:
            qid = int(item.get("questionId") or item.get("question_id"))
            if qid not in snap_map: raise AppError("提交了不属于当前考试的题目")
            answer_map[qid] = item.get("userAnswer") if item.get("userAnswer") is not None else item.get("user_answer")
        if not answer_map:
            for d in self.db.scalars(select(AnswerRecord).where(AnswerRecord.exam_record_id == exam_record_id)).all(): answer_map[d.question_id] = d.user_answer
        self.db.execute(delete(AnswerRecord).where(AnswerRecord.exam_record_id == exam_record_id))
        total = Decimal("0"); got = Decimal("0"); wrongs = []; details = []
        for qid, snap in snap_map.items():
            user_answer = answer_map.get(qid); correct = answer_evaluator.matches(snap.type, snap.correct_answer, user_answer); score = _decimal(snap.score); total += score
            if correct: got += score
            else: wrongs.append({"questionId": qid, "title": snap.title, "userAnswer": user_answer, "correctAnswer": snap.correct_answer, "analysis": snap.analysis, "type": snap.type})
            self.db.add(AnswerRecord(user_id=self.user.id, question_id=qid, bank_id=record.bank_id, exam_record_id=exam_record_id, user_answer=user_answer, correct=1 if correct else 0, duration_seconds=0, answered_at=datetime.now()))
            try: options = json.loads(snap.options_json or "[]")
            except Exception: options = []
            details.append({"id": qid, "questionId": qid, "type": snap.type, "title": snap.title, "options": options, "score": float(score), "correctAnswer": snap.correct_answer, "analysis": snap.analysis, "userAnswer": user_answer, "correct": correct, "manualReview": answer_evaluator.requires_manual_review(snap.type)})
        record.score = got; record.total_score = total; record.duration_seconds = duration_seconds or max(0, int((now - record.start_time).total_seconds())) if record.start_time else 0; record.forced_submit = 1 if server_forced else 0; record.submit_time = now
        link = self.db.scalar(select(ExamTaskUser).where(ExamTaskUser.task_id == record.task_id, ExamTaskUser.user_id == self.user.id))
        if link:
            passed = task.pass_score is not None and got >= task.pass_score
            attempts_exhausted = int(link.attempts_used or 0) >= int(task.max_attempts or 1)
            link.status = "PASSED" if passed else "FAILED" if attempts_exhausted or now >= deadline else "COMPLETED"
            if float(got) >= float(link.best_score or 0): link.best_score = got; link.best_record_id = record.id
            link.completed_at = now
        self.db.commit()
        if task.result_publish_type == "AFTER_END" and task.end_time and now < task.end_time:
            return {"examRecordId": record.id, "taskId": record.task_id, "hidden": True, "resultPending": True, "message": "成绩将在任务截止后公布"}
        rate = float(got / total * 100) if total > 0 else 0
        return {"examRecordId": record.id, "taskId": record.task_id, "paperName": task.name, "record": self._record_ser(record), "score": float(got), "totalScore": float(total), "scoreRate": round(rate, 2), "wrongQuestions": wrongs, "details": details, "ranking": None, "durationSeconds": record.duration_seconds, "resultPending": False}

    def review(self, exam_record_id: int):
        record = self.db.get(ExamRecord, exam_record_id)
        if record is None or record.user_id != self.user.id or not record.task_id: raise AppError("考试记录不存在")
        task = self.db.get(ExamTask, record.task_id)
        if task and task.result_publish_type == "AFTER_END" and task.end_time and datetime.now() < task.end_time:
            return {"examRecordId": record.id, "hidden": True, "message": "成绩将在任务截止后公布"}
        result = self.exam_service.review(exam_record_id)
        result["taskId"] = record.task_id
        result["paperName"] = task.name if task else result.get("paperName")
        return result

    def _get_task(self, task_id: int, admin: bool = False) -> ExamTask:
        task = self.db.get(ExamTask, task_id)
        if task is None: raise AppError("考试任务不存在")
        if admin and self.user.role_code != "ADMIN" and task.tenant_id != self.user.tenant_id: raise AppError("无权操作该任务", 403)
        return task

    def _admin_ser(self, task: ExamTask):
        paper = self.db.get(Paper, task.paper_id)
        assigned_count = self.db.scalar(select(func.count()).select_from(ExamTaskUser).where(ExamTaskUser.task_id == task.id)) or 0
        completed_count = self.db.scalar(
            select(func.count()).select_from(ExamTaskUser).where(
                ExamTaskUser.task_id == task.id,
                ExamTaskUser.completed_at.is_not(None),
            )
        ) or 0
        if completed_count == 0:
            completed_count = self.db.scalar(
                select(func.count(func.distinct(ExamRecord.user_id))).where(
                    ExamRecord.task_id == task.id,
                    ExamRecord.submit_time.is_not(None),
                )
            ) or 0
        return {
            "id": task.id,
            "tenantId": task.tenant_id,
            "bankId": task.bank_id,
            "paperId": task.paper_id,
            "paperName": paper.name if paper else "",
            "name": task.name,
            "description": task.description,
            "scheduleType": task.schedule_type,
            "startTime": task.start_time.isoformat(sep=" ") if task.start_time else None,
            "endTime": task.end_time.isoformat(sep=" ") if task.end_time else None,
            "maxAttempts": task.max_attempts,
            "passScore": float(task.pass_score) if task.pass_score is not None else None,
            "stopAfterPass": task.stop_after_pass,
            "resultPublishType": task.result_publish_type,
            "notifyEnabled": task.notify_enabled,
            "status": task.status,
            "createdBy": task.created_by,
            "userCount": assigned_count,
            "assignedCount": assigned_count,
            "completedCount": completed_count,
            "publishedAt": task.published_at.isoformat(sep=" ") if task.published_at else None,
            "createdAt": task.created_at.isoformat(sep=" ") if task.created_at else None,
        }

    def _record_ser(self, record: ExamRecord):
        return {"id": record.id, "examRecordId": record.id, "attemptNo": record.attempt_no, "score": float(record.score or 0), "totalScore": float(record.total_score or 0), "durationSeconds": record.duration_seconds or 0, "submitTime": record.submit_time.isoformat(sep=" ") if record.submit_time else None, "forcedSubmit": bool(record.forced_submit)}

    def _start_payload(self, task: ExamTask, record: ExamRecord):
        snaps = self.db.scalars(select(ExamTaskQuestionSnapshot).where(ExamTaskQuestionSnapshot.task_id == task.id).order_by(ExamTaskQuestionSnapshot.sort_order.asc())).all()
        draft_rows = self.db.scalars(select(AnswerRecord).where(AnswerRecord.exam_record_id == record.id)).all()
        draft_answers = {row.question_id: row.user_answer for row in draft_rows}
        questions = []
        for snap in snaps:
            try: options = json.loads(snap.options_json or "[]")
            except Exception: options = []
            questions.append({"id": snap.original_question_id, "snapshotId": snap.id, "bankId": task.bank_id, "knowledgePointId": snap.knowledge_point_id, "type": snap.type, "title": snap.title, "difficulty": "", "score": float(snap.score or 0), "options": [{"optionKey": option.get("optionKey"), "optionText": option.get("optionText")} for option in options]})
        paper = self.db.get(Paper, task.paper_id)
        deadline = ExamTaskScheduler(self.db).record_deadline(task, record)
        remaining = max(0, int((deadline - datetime.now()).total_seconds()))
        return {"examRecordId": record.id, "taskId": task.id, "taskName": task.name, "paperId": task.paper_id, "paperName": paper.name if paper else task.name, "durationMinutes": paper.duration_minutes if paper else 45, "remainingSeconds": remaining, "draftAnswers": draft_answers, "questions": questions}

class ExamTaskScheduler:
    def __init__(self, db: Session):
        self.db = db

    def record_deadline(self, task: ExamTask, record: ExamRecord):
        paper = self.db.get(Paper, task.paper_id) if task is not None else None
        minutes = 45
        if paper is not None and paper.duration_minutes is not None:
            minutes = max(1, int(paper.duration_minutes))
        deadline = record.start_time or datetime.now()
        deadline = deadline + timedelta(minutes=minutes)
        if task is not None and task.end_time is not None and task.end_time < deadline:
            deadline = task.end_time
        return deadline

    def force_submit_record(self, record_id: int, now: Optional[datetime] = None) -> bool:
        now = now or datetime.now()
        record = self.db.get(ExamRecord, record_id)
        if record is None or not record.task_id or record.submit_time is not None:
            return False
        task = self.db.get(ExamTask, record.task_id)
        if task is None:
            return False
        snaps = self.db.scalars(
            select(ExamTaskQuestionSnapshot).where(ExamTaskQuestionSnapshot.task_id == record.task_id)
        ).all()
        answer_map = {}
        for d in self.db.scalars(select(AnswerRecord).where(AnswerRecord.exam_record_id == record.id)).all():
            answer_map[d.question_id] = d.user_answer
        self.db.execute(delete(AnswerRecord).where(AnswerRecord.exam_record_id == record.id))
        total = Decimal('0')
        got = Decimal('0')
        for snap in snaps:
            qid = snap.original_question_id
            user_answer = answer_map.get(qid)
            correct = answer_evaluator.matches(snap.type, snap.correct_answer, user_answer)
            score = _decimal(snap.score)
            total += score
            if correct:
                got += score
            self.db.add(
                AnswerRecord(
                    user_id=record.user_id,
                    question_id=qid,
                    bank_id=record.bank_id,
                    exam_record_id=record.id,
                    user_answer=user_answer,
                    correct=1 if correct else 0,
                    duration_seconds=0,
                    answered_at=now,
                )
            )
        duration = 0
        if record.start_time is not None:
            duration = max(0, int((now - record.start_time).total_seconds()))
        record.score = got
        record.total_score = total
        record.duration_seconds = duration
        record.forced_submit = 1
        record.submit_time = now
        link = self.db.scalar(
            select(ExamTaskUser).where(
                ExamTaskUser.task_id == record.task_id,
                ExamTaskUser.user_id == record.user_id,
            )
        )
        if link is not None:
            passed = task.pass_score is not None and got >= task.pass_score
            attempts_exhausted = int(link.attempts_used or 0) >= int(task.max_attempts or 1)
            link.status = 'PASSED' if passed else 'FAILED' if attempts_exhausted or now >= self.record_deadline(task, record) else 'COMPLETED'
            if float(got) >= float(link.best_score or 0):
                link.best_score = got
                link.best_record_id = record.id
            link.completed_at = now
        self.db.commit()
        return True

    def finalize_assignments(self, task: ExamTask) -> None:
        rows = self.db.scalars(select(ExamTaskUser).where(ExamTaskUser.task_id == task.id)).all()
        for link in rows:
            if link.status == 'PASSED':
                continue
            if int(link.attempts_used or 0) == 0:
                link.status = 'EXPIRED'
            else:
                link.status = 'FAILED'

    def scan_and_force_submit_timeouts(self) -> int:
        now = datetime.now()
        count = 0
        overdue_tasks = self.db.scalars(
            select(ExamTask).where(
                ExamTask.status == 1,
                ExamTask.end_time.is_not(None),
                ExamTask.end_time <= now,
            )
        ).all()
        for task in overdue_tasks:
            open_records = self.db.scalars(
                select(ExamRecord).where(
                    ExamRecord.task_id == task.id,
                    ExamRecord.submit_time.is_(None),
                )
            ).all()
            for record in open_records:
                if self.force_submit_record(record.id, now=now):
                    count += 1
            self.finalize_assignments(task)
            task.status = 2
            task.updated_at = now
            self.db.commit()
        active_records = self.db.scalars(
            select(ExamRecord).where(
                ExamRecord.task_id.is_not(None),
                ExamRecord.submit_time.is_(None),
            )
        ).all()
        for record in active_records:
            task = self.db.get(ExamTask, record.task_id)
            if task is None or task.status != 1:
                continue
            deadline = self.record_deadline(task, record)
            if now >= deadline:
                if self.force_submit_record(record.id, now=now):
                    count += 1
        return count
