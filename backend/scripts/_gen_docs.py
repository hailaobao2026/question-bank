from pathlib import Path
from datetime import datetime
import re
ROOT = Path(r'D:/tmp/question-bank-py')
DOC = ROOT / 'doc'
DOC.mkdir(parents=True, exist_ok=True)
now = datetime.now().strftime('%Y-%m-%d')
schema_text = (ROOT / 'database' / 'schema.sql').read_text(encoding='utf-8')
pat = 'CREATE TABLE' + r'\'s+(\w+)\s*\((.*?)\)\s*;'
table_blocks = re.findall(pat, schema_text, flags=re.S|re.I)
tables = []
for name, body in table_blocks:
    cols, indexes = [], []
    for raw in body.splitlines():
        line = raw.strip().rstrip(',')
        if not line:
            continue
        upper = line.upper()
        if upper.startswith(('PRIMARY KEY','UNIQUE KEY','UNIQUE INDEX','KEY ','INDEX ','CONSTRAINT ')):
            indexes.append(line)
            continue
        m = re.match(r'([A-Za-z_][A-Za-z0-9_]*)\s+([A-Za-z0-9()]+(?:\s+UNSIGNED)?)(.*)$', line)
        if not m:
            continue
        col, typ, rest = m.group(1), m.group(2), m.group(3)
        nullable = 'NO' if 'NOT NULL' in rest.upper() else 'YES'
        default = ''
        dm = re.search(r'DEFAULT\s+((?:CURRENT_TIMESTAMP)|(?:NULL)|(?:\'[^\']*\')|(?:-?\d+(?:\.\d+)?))', rest, flags=re.I)
        if dm:
            default = dm.group(1)
        pk = 'Y' if 'PRIMARY KEY' in rest.upper() else ''
        cols.append({'name': col, 'type': typ, 'nullable': nullable, 'default': default, 'pk': pk, 'extra': rest.strip()})
    tables.append({'name': name, 'cols': cols, 'indexes': indexes})
print('tables', len(tables))
routes=[]
for rp in (ROOT/'backend'/'app'/'api'/'routes').glob('*.py'):
    text=rp.read_text(encoding='utf-8', errors='ignore')
    for m in re.finditer(r'@router\.(get|post|put|delete)\((\s*([\'"])(.*?)\2', text):
        routes.append((m.group(1).upper(), m.group(3), rp.name))
print('routes', len(routes))
