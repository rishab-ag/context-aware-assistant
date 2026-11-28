"""Strictly validate assignment JSONL event streams."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path


class ScenarioError(ValueError):
    pass


def load_scenario(path):
    path = Path(path)
    raw = path.read_bytes()
    events = []
    sessions = set()
    for line_no, line in enumerate(raw.decode('utf-8').splitlines(), 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ScenarioError(f"{path.name}:{line_no}: invalid JSON") from exc
        if not isinstance(event, dict) or event.get('type') not in ('start', 'msg', 'probe', 'end', 'restart'):
            raise ScenarioError(f"{path.name}:{line_no}: invalid event type")
        kind = event['type']
        keys = {'type'} if kind == 'restart' else {'type', 'user', 'session', 'ts'}
        if kind in ('msg', 'probe'): keys.add('text')
        if kind == 'probe': keys.add('expect')
        if set(event) != keys:
            raise ScenarioError(f"{path.name}:{line_no}: unexpected or missing fields")
        if kind != 'restart':
            if any(not isinstance(event[k], str) or not event[k].strip() for k in ('user', 'session', 'ts')):
                raise ScenarioError(f"{path.name}:{line_no}: invalid identity or timestamp")
            try: datetime.fromisoformat(event['ts'].replace('Z', '+00:00'))
            except ValueError as exc: raise ScenarioError(f"{path.name}:{line_no}: invalid timestamp") from exc
            key = (event['user'], event['session'])
            if kind == 'start':
                if key in sessions: raise ScenarioError(f"{path.name}:{line_no}: duplicate start")
                sessions.add(key)
            elif key not in sessions:
                raise ScenarioError(f"{path.name}:{line_no}: session was not started")
            if kind == 'end': sessions.remove(key)
        if kind in ('msg', 'probe') and (not isinstance(event['text'], str) or not event['text'].strip()):
            raise ScenarioError(f"{path.name}:{line_no}: invalid text")
        if kind == 'probe':
            exp = event['expect']
            if not isinstance(exp, dict) or not {'should', 'should_not'}.issubset(exp) or not set(exp).issubset({'should', 'should_not', 'tags', 'contains', 'not_contains', 'evidence'}):
                raise ScenarioError(f"{path.name}:{line_no}: invalid expectation")
            if any(not isinstance(exp[k], str) or not exp[k].strip() for k in ('should', 'should_not')):
                raise ScenarioError(f"{path.name}:{line_no}: invalid criteria")
            for key in ('tags', 'contains', 'not_contains', 'evidence'):
                if key in exp and (not isinstance(exp[key], list) or any(not isinstance(v, str) or not v for v in exp[key])):
                    raise ScenarioError(f"{path.name}:{line_no}: invalid {key}")
        events.append(event)
    if not events or not any(e['type'] == 'probe' for e in events):
        raise ScenarioError(f"{path.name}: at least one probe is required")
    return {'name': path.name, 'sha256': sha256(raw).hexdigest(), 'events': events}
