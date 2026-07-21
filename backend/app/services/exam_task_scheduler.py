from __future__ import annotations

import logging
import threading
from typing import Optional

from sqlalchemy import text

logger = logging.getLogger(__name__)

_scheduler_thread: Optional[threading.Thread] = None
_stop_event = threading.Event()


def _scan_once() -> int:
    from app.db.session import SessionLocal
    from app.services.exam_task_service import ExamTaskScheduler

    db = SessionLocal()
    lock_acquired = False
    try:
        if db.bind is not None and db.bind.dialect.name == "mysql":
            lock_acquired = bool(db.scalar(text("SELECT GET_LOCK('question_bank_exam_scheduler', 0)")))
            if not lock_acquired:
                return 0
        return ExamTaskScheduler(db).scan_and_force_submit_timeouts()
    except Exception:
        db.rollback()
        raise
    finally:
        if lock_acquired:
            try:
                db.execute(text("SELECT RELEASE_LOCK('question_bank_exam_scheduler')"))
            except Exception:
                logger.exception('failed to release exam task scheduler lock')
        db.close()


def _loop(interval_seconds: int) -> None:
    logger.info('exam task force-submit scheduler started, interval=%ss', interval_seconds)
    while not _stop_event.is_set():
        try:
            count = _scan_once()
            if count:
                logger.info('force submitted %s overdue exam records', count)
        except Exception:
            logger.exception('exam task force-submit scan failed')
        _stop_event.wait(interval_seconds)
    logger.info('exam task force-submit scheduler stopped')


def start_exam_task_scheduler(interval_seconds: int = 60) -> None:
    global _scheduler_thread
    import os

    if os.getenv('SMOKE_TEST') == '1':
        return
    if _scheduler_thread and _scheduler_thread.is_alive():
        return
    _stop_event.clear()
    _scheduler_thread = threading.Thread(target=_loop, args=(max(5, int(interval_seconds)),), name='exam-task-force-submit', daemon=True)
    _scheduler_thread.start()


def stop_exam_task_scheduler() -> None:
    _stop_event.set()


