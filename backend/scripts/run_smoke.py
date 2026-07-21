from pathlib import Path
import runpy, traceback
print('running smoke...')
try:
    ns = runpy.run_path(r'D:\tmp\question-bank-py\backend\scripts\smoke_test.py')
except SystemExit as e:
    print('systemexit', e.code)
except Exception:
    traceback.print_exc()
