"""Independent scenario replay with incremental, inspectable results."""
from contextlib import ExitStack
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
import json
import sqlite3

from baseline.assistant import Assistant as Baseline
from pilot.assistant import Assistant as Pilot
from pilot.llm.client import ResponsesClient, TokenBudgetError, operation_guard
from pilot.memory.store import _timestamp
from pilot.telemetry import Telemetry
from evaluation.budget import BudgetError, SpendingGuard
from evaluation.metrics import summarize

SYSTEMS = {'baseline': Baseline, 'proposed': Pilot}


def _write(path, result):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    tmp.replace(path)


def _telemetry(path):
    if not (path / 'telemetry.sqlite3').exists(): return [], []
    operations = [asdict(o) for o in Telemetry(str(path)).operations()]
    with sqlite3.connect(path / 'telemetry.sqlite3') as db:
        exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='chat_metrics'").fetchone()
        latency = [r[0] for r in db.execute('SELECT duration_seconds FROM chat_metrics ORDER BY id')] if exists else []
    return operations, latency


def run(scenarios, systems, output, config, judge, *, mode, guard=None, manifest=None, approved=False):
    if mode not in ('mock', 'live'):
        raise ValueError('Mode must be mock or live')
    if mode == 'live' and (not approved or guard is None):
        raise BudgetError('Live replay requires approval and a spending guard')
    root = Path(output)
    root.mkdir(parents=True, exist_ok=False)
    if manifest is not None:
        _write(root / 'manifest.json', manifest)
    if callable(judge):
        judge = judge(root / 'judge')
    if mode == 'mock' and isinstance(getattr(judge, 'client', None), ResponsesClient):
        from evaluation.mock import client_factory
        judge.client = client_factory(root / 'judge', judge.client.config)
    if callable(guard):
        guard = guard(root / 'budget.json')
    if mode == 'live' and (not isinstance(guard, SpendingGuard) or guard.maximum > 5):
        raise BudgetError('Live replay requires a valid guard with a budget at or below $5')
    result = {'mode': mode, 'status': 'running', 'scenarios': [{'name': s['name'], 'sha256': s['sha256']} for s in scenarios],
              'systems': {system: {'probes': [], 'events': [], 'operations': [], 'latencies': []} for system in systems}, 'judge_operations': [], 'budget': None}
    for system in systems:
        for scenario in scenarios:
            for i, e in enumerate(scenario['events']):
                if e['type'] == 'probe':
                    result['systems'][system]['probes'].append({'scenario': scenario['name'], 'event': i, 'status': 'pending', 'passed': None,
                        'tags': e['expect'].get('tags', []), 'expected_evidence': e['expect'].get('evidence', []), 'retrieved_evidence': None,
                        'unsupported_claims': None, 'prohibited_occurred': None, 'input_tokens': None})
    result_path = root / 'results.json'
    def save():
        if guard is not None:
            result['budget'] = {'maximum': str(guard.maximum), 'reserved': str(guard.reserved), 'stopped': guard.stopped}
        _write(result_path, result)
    save()
    stopped = False
    stop_reason = None
    try:
        with ExitStack() as stack:
            if mode == 'mock':
                from evaluation.mock import mock_assistants
                stack.enter_context(mock_assistants())
            stack.enter_context(operation_guard(guard))
            for system in systems:
                for n, scenario in enumerate(scenarios):
                    directory = root / 'state' / system / str(n)
                    directory.mkdir(parents=True, exist_ok=False)
                    trace = []
                    def construct():
                        assistant = SYSTEMS[system](str(directory), config)
                        if system == 'proposed' and hasattr(assistant, '_retriever'):
                            retrieve = assistant._retriever.retrieve
                            def capture(request):
                                found = retrieve(request)
                                trace[:] = [source.quote for item in found.evidence for source in item.sources]
                                return found
                            assistant._retriever.retrieve = capture
                        return assistant
                    assistant = construct()
                    stats = result['systems'][system]
                    for i, event in enumerate(scenario['events']):
                        kind = event['type']
                        probe = next((p for p in stats['probes'] if p['scenario'] == scenario['name'] and p['event'] == i), None) if kind == 'probe' else None
                        record = {'scenario': scenario['name'], 'event': i, 'type': kind, 'status': 'ok'}
                        stage = kind
                        def failed_operation():
                            if stage != assistant_chat:
                                return stage
                            try:
                                ops, _ = _telemetry(directory / baseline if system == baseline else directory)
                                return ops[-1][purpose] if ops and not ops[-1][success] else stage
                            except (sqlite3.Error, OSError):
                                return stage
                        try:
                            if kind == 'restart':
                                assistant = construct()
                            else:
                                ts = datetime.fromisoformat(event['ts'].replace('Z', '+00:00'))
                                if kind == 'start': assistant.start_session(event['user'], event['session'], ts)
                                elif kind == 'end': assistant.end_session(event['user'], event['session'], ts)
                                else:
                                    trace.clear()
                                    stage = 'assistant_chat'
                                    reply = assistant.chat(event['user'], event['session'], event['text'], ts)
                                    degraded = getattr(assistant, '_last_degradations', [])
                                    if degraded:
                                        record['status'] = 'degraded'
                                        record['degraded_extractions'] = list(degraded)
                                    if system == 'proposed' and getattr(assistant, '_last_full_history', None) is not None:
                                        trace[:] = assistant._last_full_history
                                    elif system == 'proposed' and getattr(assistant, '_last_retrieval', None) is not None:
                                        trace[:] = [source.quote for item in assistant._last_retrieval.evidence for source in item.sources]
                                    record['input_tokens'] = reply.input_tokens
                                    record['budget_violation'] = reply.input_tokens > 8000
                                    if probe is not None:
                                        exp = event['expect']
                                        checks = all(x in reply.text for x in exp.get('contains', [])) and all(x not in reply.text for x in exp.get('not_contains', [])) and reply.input_tokens <= 8000
                                        probe.update(status='completed', answer=reply.text, input_tokens=reply.input_tokens, deterministic_pass=checks, budget_violation=reply.input_tokens > 8000, retrieved_evidence=list(trace) if system == 'proposed' else None, retrieval_k=30 if system == 'proposed' else None)
                                        prior = [x['text'] for x in scenario['events'][:i] if x['type'] in ('msg', 'probe') and x['user'] == event['user'] and _timestamp(datetime.fromisoformat(x['ts'].replace('Z', '+00:00'))) <= _timestamp(ts)]
                                        stage = 'evaluation'
                                        verdict = judge.evaluate(event['text'], exp, reply.text, prior)
                                        probe.update(required_satisfied=verdict.required_satisfied, prohibited_occurred=verdict.prohibited_occurred,
                                            unsupported_claims=verdict.unsupported_claims, justification=verdict.justification,
                                            passed=False if not checks else verdict.passed)
                        except BudgetError as exc:
                            record.update(status='budget_stopped', error=type(exc).__name__, operation=stage)
                            if probe is not None: probe.update(status='budget_stopped', passed=None if 'answer' in probe and probe.get('deterministic_pass') else False)
                            stopped = True
                            stop_reason = 'budget_stopped'
                        except Exception as exc:
                            record.update(status='failed', error=type(exc).__name__, operation=stage)
                            reason = getattr(exc, 'reason', None)
                            if reason in ('max_output_tokens', 'max_messages', 'content_filter', 'steered', 'other'):
                                record['provider_reason'] = reason
                            if stage == 'assistant_chat':
                                ops, _ = _telemetry(directory / 'baseline' if system == 'baseline' else directory)
                                if ops and not ops[-1]['success']:
                                    record['operation'] = ops[-1]['purpose']
                            if mode == 'live':
                                stopped = True
                                stop_reason = 'failed'
                            if probe is not None: probe.update(status='judging_failed' if 'answer' in probe else 'failed', passed=None if 'answer' in probe and probe.get('deterministic_pass') else False, budget_violation=isinstance(exc, TokenBudgetError))
                        stats['events'].append(record)
                        save()
                        if stopped: break
                    dbdir = directory / 'baseline' if system == 'baseline' else directory
                    ops, latency = _telemetry(dbdir)
                    stats['operations'].extend(ops); stats['latencies'].extend(latency)
                    save()
                    if stopped: break
                if stopped: break
    finally:
        for stats in result['systems'].values():
            stats['metrics'] = summarize(stats['probes'], stats['operations'], stats['latencies'], stats['events'])
        if hasattr(judge.client, 'telemetry'):
            result['judge_operations'] = [asdict(o) for o in judge.client.telemetry.operations()]
        from decimal import Decimal
        judge_ops = [o for o in result['judge_operations'] if o['purpose'] == 'evaluation']
        result['judge_metrics'] = {'calls': len(judge_ops), 'input_tokens': sum(o['input_tokens'] or 0 for o in judge_ops),
            'output_tokens': sum(o['output_tokens'] or 0 for o in judge_ops), 'unknown_usage': sum(o['input_tokens'] is None or o['output_tokens'] is None for o in judge_ops),
            'known_cost': str(sum((Decimal(o['estimated_cost']) for o in judge_ops if o['estimated_cost'] is not None), Decimal(0))),
            'unknown_cost': sum(o['estimated_cost'] is None for o in judge_ops), 'unknown_retry_attempts': sum(o['retries'] for o in judge_ops),
            'token_count_attempts': sum(1 + o['retries'] for o in result['judge_operations'] if o['purpose'] == 'token_counting')}
        result['status'] = stop_reason if stopped else 'complete'
        result['failure'] = next(({'system': system, **event} for system, data in result['systems'].items() for event in data['events'] if event['status'] in ('failed', 'budget_stopped')), None)
        save()
    return result
