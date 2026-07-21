import os, sys
from decimal import Decimal
from pathlib import Path
ROOT = Path(r'D:\tmp\question-bank-py\backend')
sys.path.insert(0, str(ROOT)); os.chdir(ROOT)
os.environ.setdefault('JWT_SECRET', 'question-bank-demo-secret-change-me-question-bank-demo-secret')
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
from app.core.security import hash_password
from app.db.session import get_db, Base
import app.models
from app.models import FunctionPermission, KnowledgePoint, MenuItem, Notice, Paper, PaperQuestion, Question, QuestionBank, QuestionOption, Role, Tenant, User, UserQuestionBank
from app.main import app
print('1 import ok')
engine = create_engine('sqlite+pysqlite:///:memory:', connect_args={'check_same_thread': False}, poolclass=StaticPool, future=True)
@event.listens_for(engine, 'connect')
def _(dbapi_connection, connection_record):
    c=dbapi_connection.cursor(); c.execute('PRAGMA foreign_keys=OFF'); c.close()
for table in Base.metadata.tables.values():
    for col in table.columns:
        tname=type(col.type).__name__
        if tname in {'MEDIUMTEXT','TINYTEXT','LONGTEXT'}:
            from sqlalchemy import Text; col.type=Text()
        elif tname=='TINYINT':
            from sqlalchemy import Integer; col.type=Integer()
Base.metadata.create_all(bind=engine)
print('2 create_all ok')
SessionLocal=sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
db=SessionLocal()
db.add(Tenant(id=1, code='DEFAULT', name='默认租户', status=1))
db.add(Role(id=1, code='ADMIN', name='超级管理员', status=1))
db.add(Role(id=3, code='STUDENT', name='考生', status=1))
db.add(FunctionPermission(id=1, code='QUESTION', name='题目管理', module='题库业务', path='/admin/questions', sort_order=1, status=1))
db.add(User(id=1, username='admin', password_hash=hash_password('123456'), real_name='管理员', role_code='ADMIN', tenant_id=1, status=1, ai_enabled=1, ai_use_personal_token=0))
db.add(User(id=3, username='student', password_hash=hash_password('123456'), real_name='考生', role_code='STUDENT', tenant_id=1, status=1, ai_enabled=1, ai_use_personal_token=0))
db.add(QuestionBank(id=1, tenant_id=1, owner_user_id=1, name='综合模拟题库', description='d', status=1, sort_order=1))
db.add(UserQuestionBank(id=1, user_id=1, bank_id=1, access_type='MANAGE'))
db.add(UserQuestionBank(id=2, user_id=3, bank_id=1, access_type='VIEW'))
db.add(KnowledgePoint(id=1, bank_id=1, parent_id=0, name='Java 基础', description='d', sort_order=1))
db.add(Question(id=1, bank_id=1, knowledge_point_id=1, type='SINGLE', title='Map?', difficulty='EASY', score=Decimal('1'), correct_answer='B', analysis='Map', status=1))
db.add(QuestionOption(id=1, question_id=1, option_key='A', option_text='List', sort_order=1))
db.add(QuestionOption(id=2, question_id=1, option_key='B', option_text='Map', sort_order=2))
db.add(Question(id=2, bank_id=1, knowledge_point_id=1, type='JUDGE', title='Isolation?', difficulty='EASY', score=Decimal('0.5'), correct_answer='正确', analysis='I', status=1))
db.add(Paper(id=1, bank_id=1, name='演示卷', duration_minutes=30, total_score=Decimal('1.5'), status=1))
db.add(PaperQuestion(id=1, paper_id=1, question_id=1, score=Decimal('1'), sort_order=1))
db.add(PaperQuestion(id=2, paper_id=1, question_id=2, score=Decimal('0.5'), sort_order=2))
db.add(Notice(id=1, title='指南', content='hello', recommended=1, status=1, sort_order=1))
db.commit()
print('3 seed ok')
def override_get_db():
    try: yield db
    finally: pass
app.dependency_overrides[get_db]=override_get_db
import app.db.session as session_mod
session_mod.SessionLocal=SessionLocal; session_mod.engine=engine
client=TestClient(app)
print('4 client ok')
r=client.post('/api/auth/login', json={'username':'admin','password':'123456'})
print('login', r.status_code, r.json().get('success'), bool(r.json().get('data',{}).get('token')))
token=r.json()['data']['token']; h={'Authorization':'Bearer '+token}
for path in ['/api/question-banks','/api/notices','/api/ai-chat/sessions','/api/admin/dashboard/summary']:
    rr=client.get(path, headers=h); print(path, rr.status_code, rr.json().get('success'))
r=client.post('/api/ai-chat/sessions', headers=h, json={'title':'t','sourceType':'LOCAL'}); print('create session', r.status_code, r.json())
sid=r.json()['data']['id']
r=client.post('/api/ai-chat/messages', headers=h, json={'sessionId':sid,'content':'Map','sourceType':'LOCAL'}); print('chat local', r.status_code, r.json().get('success'), bool(r.json().get('data',{}).get('assistantMessage')))
r=client.post('/api/ai-chat/messages/stream', headers=h, json={'sessionId':sid,'content':'Java','sourceType':'LOCAL'}); print('sse', r.status_code, 'data:' in r.text, 'done' in r.text, r.text[:120])
r=client.post('/api/questions/generate-ai', headers=h, json={'requirement':'x','count':1,'bankId':1,'knowledgePointId':1}); print('generate', r.status_code, r.json().get('success'), r.json().get('message'))
print('DONE')
