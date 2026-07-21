from __future__ import annotations
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pymysql
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
os.environ['SMOKE_TEST'] = '1'

from app.core.config import get_settings
from app.main import app


def check(name, cond, detail=''):
    ok = bool(cond)
    print(('PASS' if ok else 'FAIL'), name, str(detail)[:200])
    if not ok:
        raise SystemExit(1)


def main():
    settings = get_settings()
    conn = pymysql.connect(host=settings.mysql_host, port=settings.mysql_port, user=settings.mysql_user, password=settings.mysql_password, database=settings.mysql_database, charset='utf8mb4')
    with conn.cursor() as cur:
        cur.execute('SELECT COUNT(1) FROM user')
        user_cnt = cur.fetchone()[0]
    conn.close()
    check('mysql seed users', user_cnt >= 3, user_cnt)

    client = TestClient(app)
    r = client.get('/health')
    check('health', r.status_code == 200 and r.json().get('status') == 'ok', r.text)

    r = client.post('/api/auth/login', json={'username': 'admin', 'password': '123456'})
    body = r.json()
    check('admin login', r.status_code == 200 and body.get('success') and body.get('data', {}).get('token'), body)
    headers = {'Authorization': 'Bearer ' + body['data']['token']}

    r = client.post('/api/auth/login', json={'username': 'student', 'password': '123456'})
    body = r.json()
    check('student login', r.status_code == 200 and body.get('success') and body.get('data', {}).get('token'), body)
    student_headers = {'Authorization': 'Bearer ' + body['data']['token']}

    r = client.get('/api/question-banks', headers=headers)
    check('question banks', r.status_code == 200 and r.json().get('success'), r.text)

    fake_mp4 = bytes([0, 0, 0, 0x18]) + b'ftypmp42' + bytes([0]) * 64
    r = client.post('/api/questions/analysis-video', headers=headers, files={'file': ('demo.mp4', fake_mp4, 'video/mp4')}, data={'durationSeconds': 3, 'width': 640, 'height': 360})
    body = r.json()
    check('analysis video upload', r.status_code == 200 and body.get('success') and str((body.get('data') or {}).get('url', '')).startswith('/api/public/media/question-analysis/'), body)
    media_url = body['data']['url']
    r = client.get(media_url)
    check('analysis video static', r.status_code == 200 and len(r.content) > 0, {'status': r.status_code, 'bytes': len(r.content)})

    r = client.post('/api/admin/exam-tasks', headers=headers, json={'name': 'mysql-force-task', 'paperId': 1, 'userIds': [3], 'scheduleType': 'PERMANENT', 'maxAttempts': 2, 'resultPublishType': 'IMMEDIATE'})
    body = r.json()
    check('exam task create', r.status_code == 200 and body.get('success') and body.get('data', {}).get('id'), body)
    task_id = body['data']['id']
    r = client.post('/api/admin/exam-tasks/' + str(task_id) + '/publish', headers=headers)
    check('exam task publish', r.status_code == 200 and r.json().get('success'), r.text)
    r = client.post('/api/exam-tasks/' + str(task_id) + '/start', headers=student_headers)
    body = r.json()
    check('exam task start', r.status_code == 200 and body.get('success') and body.get('data', {}).get('examRecordId'), body)
    record_id = body['data']['examRecordId']
    r = client.put('/api/exam-tasks/records/' + str(record_id) + '/draft', headers=student_headers, json={'answers': [{'questionId': 1, 'userAnswer': 'B'}]})
    check('exam task draft', r.status_code == 200 and r.json().get('success'), r.text)

    from app.db.session import SessionLocal
    from app.models import ExamRecord, Paper
    from app.services.exam_task_service import ExamTaskScheduler
    db = SessionLocal()
    try:
        rec = db.get(ExamRecord, record_id)
        paper = db.get(Paper, rec.paper_id)
        rec.start_time = datetime.now() - timedelta(minutes=int(paper.duration_minutes or 30) + 1)
        db.commit()
        count = ExamTaskScheduler(db).scan_and_force_submit_timeouts()
        rec2 = db.get(ExamRecord, record_id)
        check('force submit scan', count >= 1 and rec2 is not None and rec2.submit_time is not None and int(rec2.forced_submit or 0) == 1, {'count': count, 'forced': getattr(rec2, 'forced_submit', None), 'score': float(getattr(rec2, 'score', 0) or 0)})
    finally:
        db.close()

    print('==== MYSQL E2E SUMMARY: PASS ====')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
