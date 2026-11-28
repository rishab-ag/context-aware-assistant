from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from evaluation.budget import BudgetError
from evaluation.runner import run
from pilot.memory.retriever import _passages
from pilot.memory.entity_resolver import _mentioned
from pilot.memory.schemas import Account


def test_live_runner_requires_guard_before_any_output(tmp_path):
    with pytest.raises(BudgetError):
        run([], ['baseline'], tmp_path/'unsafe', {}, None, mode='live', approved=True)
    assert not (tmp_path/'unsafe').exists()
    with pytest.raises(BudgetError):
        run([], ['baseline'], tmp_path/'unapproved', {}, None, mode='live')
    assert not (tmp_path/'unapproved').exists()


def test_ambiguous_overlapping_account_names_are_not_mixed():
    accounts = (Account(user_id='u',account_id='a',name='Acme'), Account(user_id='u',account_id='b',name='Acme Labs'))
    assert [a.account_id for a in _mentioned('Acme Labs approved.', accounts)] == ['b']
    assert _passages('Acme Labs approved.', accounts, {'a'}) == []
    assert _passages('Acme and Acme Labs approved.', accounts, {'a','b'}) == []


def test_judge_outage_is_unassessed_not_a_quality_failure(tmp_path, monkeypatch):
    from evaluation import runner
    class Assistant:
        def __init__(self, path, config): pass
        def start_session(self, *args): pass
        def chat(self, *args): return SimpleNamespace(text='answer', input_tokens=10)
    class BrokenJudge:
        client = None
        def evaluate(self, *args): raise RuntimeError('judge unavailable')
    monkeypatch.setitem(runner.SYSTEMS, 'baseline', Assistant)
    scenario = {'name':'s', 'sha256':'x', 'events':[
        {'type':'start','user':'u','session':'s','ts':'2026-01-01T00:00:00Z'},
        {'type':'probe','user':'u','session':'s','ts':'2026-01-01T00:01:00Z','text':'question','expect':{'should':'answer','should_not':'bad'}}]}
    result = runner.run([scenario],['baseline'],tmp_path/'result',{},BrokenJudge(),mode='mock')
    probe = result['systems']['baseline']['probes'][0]
    assert probe['status'] == 'judging_failed' and probe['passed'] is None
    assert result['systems']['baseline']['metrics']['quality']['overall_success']['denominator'] == 1


def test_mock_runner_cannot_accidentally_create_live_provider(tmp_path, monkeypatch):
    from evaluation.judge import Judge
    from evaluation.mock import client_factory
    from pilot.llm.client import LLMConfig
    monkeypatch.delenv('UNSET_AUDIT_KEY', raising=False)
    scenario = {'name':'s', 'sha256':'x', 'events':[
        {'type':'start','user':'u','session':'s','ts':'2026-01-01T00:00:00Z'},
        {'type':'probe','user':'u','session':'s','ts':'2026-01-01T00:01:00Z','text':'hello','expect':{'should':'greet','should_not':'invent'}}]}
    judge = lambda path: Judge(client_factory(path, LLMConfig('mock','UNSET_AUDIT_KEY', max_retries=0)))
    result = run([scenario], ['baseline','proposed'], tmp_path/'safe', {'model':'mock','api_key_env':'UNSET_AUDIT_KEY','max_retries':0}, judge, mode='mock')
    assert all(result['systems'][s]['probes'][0]['status'] == 'completed' for s in ('baseline','proposed'))


def test_same_contact_name_is_scoped_to_explicit_account():
    from pilot.memory.entity_resolver import EntityResolver
    from pilot.memory.schemas import ProposedMemory, Stakeholder
    left = Account(user_id='u', account_id='a', name='Acme', stakeholders=(Stakeholder(stakeholder_id='a1', name='Dana'),))
    right = Account(user_id='u', account_id='b', name='Contoso', stakeholders=(Stakeholder(stakeholder_id='b1', name='Dana'),))
    text = "Contoso's Dana prefers concise notes."
    proposal = ProposedMemory(account_reference='Contoso', memory_type='stakeholder_preference', subject='Dana', attribute='notes', value='concise', source_quote=text, effective_at=None, event_status=None, assertion_status='confirmed', scope='durable')
    ref = EntityResolver().resolve(proposal, text, '', (left, right))
    assert ref.account_id == 'b' and ref.stakeholder_id == 'b1'


def test_raw_history_cannot_recover_unknown_unregistered_account(tmp_path):
    from pilot.memory.store import MemoryStore
    from pilot.memory.retriever import MemoryRetriever, RetrievalRequest
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    store = MemoryStore(str(tmp_path)); store.start_session('u', 's', now)
    store.add_message('u', 's', 'user', 'UnknownCo launched in April.', now)
    retriever = MemoryRetriever(store)
    result = retriever.retrieve(RetrievalRequest(user_id='u', entity_status='unresolved', query='UnknownCo launched', as_of=now))
    assert result.status == 'unresolved' and not result.evidence


def test_successful_retry_does_not_hide_unknown_attempt_cost():
    from evaluation.metrics import summarize
    op = {'purpose':'generation','input_tokens':10,'output_tokens':5,'estimated_cost':'0.01','success':True,'retries':2}
    cost = summarize([], [op], [])['efficiency']['generation_cost']
    assert cost['known_total'] == '0.01' and cost['unknown_retry_attempts'] == 2
