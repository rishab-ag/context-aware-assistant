"""Fingerprint baseline-relevant code and its public Reply contract."""
import ast
from hashlib import sha256
from pathlib import Path

FILES = ('baseline/assistant.py','pilot/config.py','pilot/llm/client.py','pilot/telemetry.py',
         'pilot/memory/store.py','pilot/response_style.py','evaluation/judge.py',
         'evaluation/budget.py','evaluation/scenarios.py','requirements.txt','requirements-docker.txt','Dockerfile')


def baseline_fingerprint():
    root = Path(__file__).resolve().parent.parent
    result = {name: sha256((root / name).read_bytes()).hexdigest() for name in FILES}
    tree = ast.parse((root/'pilot/assistant.py').read_text())
    reply = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'Reply')
    result['pilot.assistant.Reply.ast'] = sha256(ast.dump(reply, include_attributes=False).encode()).hexdigest()
    return result
