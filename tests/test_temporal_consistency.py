from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from pilot.memory.manager import MemoryManager
from pilot.memory.retriever import MemoryRetriever, RetrievalRequest
from pilot.memory.schemas import EntityReference, ExtractionResult, MemoryCandidate
from pilot.memory.store import MemoryStore

T = datetime(2026, 1, 1, tzinfo=timezone.utc)


@pytest.fixture
def env(tmp_path):
    store = MemoryStore(str(tmp_path)); store.start_session('u', 's', T)
    return store, MemoryManager(store), tmp_path


def put(env, value, *, recorded=T, effective=None, correction=False, cancel=None, scope='durable', assertion='confirmed', cardinality='single'):
    store, manager, _ = env
    iso = (effective or cancel).isoformat() if (effective or cancel) else ''
    cue = ' cancels scheduled ' if cancel else ' now is ' if correction else ' is '
    text = 'Acme' + cue + value + (' at ' + iso if iso else '') + '.'
    mid = store.add_message('u', 's', 'user', text, recorded)
    accounts = manager.identities('u')
    ref = EntityReference(status='resolved' if accounts else 'new', account_id=accounts[0].account_id if accounts else None, name='Acme', stakeholder_id=None, reason='test')
    c = MemoryCandidate(account=ref, memory_type='business_fact', subject='Acme', attribute='status', value=value,
        source_message_id=mid, source_quote=text, recorded_at=recorded, effective_at=effective,
        cancel_effective_at=cancel, cardinality=cardinality, event_status=None, assertion_status=assertion, scope=scope)
    decision = manager.process('u', mid, ExtractionResult(candidates=(c,), rejected=()))[0]
    return mid, decision


def values(env, when, *, known=None):
    _, manager, _ = env
    aid = manager.identities('u')[0].account_id
    return manager.as_of('u', aid, when, known_at=known)


def test_out_of_order_future_effective_and_historical_knowledge(env):
    put(env, 'active')
    put(env, 'inactive', recorded=T+timedelta(hours=1), effective=T+timedelta(days=4), correction=True)
    put(env, 'pending', recorded=T+timedelta(hours=2), effective=T+timedelta(days=2), correction=True)
    assert [x['value'] for x in values(env,T+timedelta(days=1))] == ['active']
    assert [x['value'] for x in values(env,T+timedelta(days=3))] == ['pending']
    assert [x['value'] for x in values(env,T+timedelta(days=5))] == ['inactive']
    assert [x['value'] for x in values(env,T+timedelta(days=3), known=T+timedelta(hours=1))] == ['active']
    assert [x['value'] for x in values(env,T+timedelta(days=3), known=T+timedelta(hours=2))] == ['pending']


def test_backdated_correction_available_only_after_recorded(env):
    put(env, 'active')
    put(env, 'inactive', recorded=T+timedelta(days=3), effective=T+timedelta(days=1), correction=True)
    assert [x['value'] for x in values(env,T+timedelta(days=2),known=T+timedelta(days=2))] == ['active']
    assert [x['value'] for x in values(env,T+timedelta(days=2),known=T+timedelta(days=4))] == ['inactive']
    assert [x['value'] for x in values(env,T+timedelta(days=4))] == ['inactive']


def test_identical_effective_and_recorded_times_use_insertion_order(env):
    put(env, 'active')
    when=T+timedelta(days=2)
    put(env, 'inactive', recorded=T+timedelta(hours=1),effective=when, correction=True)
    put(env, 'pending', recorded=T+timedelta(hours=1),effective=when, correction=True)
    assert [x['value'] for x in values(env,when)] == ['pending']


def test_explicit_cancel_scheduled_is_versioned_and_restart_safe(env):
    store, manager, path = env
    put(env, 'active')
    when=T+timedelta(days=5)
    mid, _ = put(env, 'inactive', recorded=T+timedelta(hours=1), effective=when, correction=True)
    _, cancel = put(env, 'inactive', recorded=T+timedelta(hours=2), cancel=when)
    assert cancel.action == 'CANCEL'
    assert [x['value'] for x in values(env,when,known=T+timedelta(hours=1))] == ['inactive']
    assert [x['value'] for x in values(env,when,known=T+timedelta(hours=2))] == ['active']
    assert store.get_message('u', mid).content.endswith(when.isoformat()+'.')
    reopened=MemoryManager(MemoryStore(str(path)))
    assert [x['value'] for x in reopened.as_of('u',manager.identities('u')[0].account_id,when)] == ['active']


def test_unmatched_cancellation_cannot_erase_facts(env):
    put(env,'active')
    _, decision=put(env,'inactive',recorded=T+timedelta(hours=1),cancel=T+timedelta(days=5))
    assert decision.action == 'IGNORE' and [x['value'] for x in values(env,T+timedelta(days=7))] == ['active']


def test_disputed_temporary_tentative_and_multi_values_are_independent(env):
    put(env,'active'); put(env,'inactive',recorded=T+timedelta(hours=1))
    put(env,'pending',recorded=T+timedelta(hours=2),scope='temporary')
    put(env,'uncertain',recorded=T+timedelta(hours=3),assertion='tentative')
    put(env,'alpha',recorded=T+timedelta(hours=4),cardinality='multi')
    put(env,'beta',recorded=T+timedelta(hours=5),cardinality='multi')
    items=values(env,T+timedelta(days=1))
    assert {x['value'] for x in items} == {'active','inactive','pending','uncertain','alpha','beta'}
    assert all(x['lifecycle']=='disputed' for x in items if x['value'] in ('active','inactive'))
    assert all(x['lifecycle']=='active' for x in items if x['value'] in ('alpha','beta'))
    put(env,'closed',recorded=T+timedelta(hours=6),correction=True)
    items=values(env,T+timedelta(days=1))
    assert {x['value'] for x in items} == {'closed','pending','uncertain','alpha','beta'}


def test_retriever_returns_only_correct_current_structured_revision(env):
    store, manager, _=env
    put(env,'active')
    put(env,'inactive',recorded=T+timedelta(hours=1),effective=T+timedelta(days=4),correction=True)
    put(env,'pending',recorded=T+timedelta(hours=2),effective=T+timedelta(days=2),correction=True)
    a=manager.identities('u')[0]
    retriever=MemoryRetriever(store)
    result=retriever.retrieve(RetrievalRequest(user_id='u',account_ids=(a.account_id,),entity_status='resolved',query='status active inactive pending',as_of=T+timedelta(days=3)))
    structured=[e for e in result.evidence if e.retrieval_method=='structured']
    assert {e.text for e in structured} == {'Acme: status = pending'}
    assert structured[0].lifecycle == 'active'


def test_historical_revision_end_matches_next_effective_change(env):
    store, manager, _ = env
    put(env, 'active')
    put(env, 'inactive', recorded=T+timedelta(hours=1), effective=T+timedelta(days=2), correction=True)
    put(env, 'pending', recorded=T+timedelta(hours=2), effective=T+timedelta(days=4), correction=True)
    account=manager.identities('u')[0]
    with store._connection() as conn:
        rows=manager.project(conn,'u',account.account_id,T+timedelta(days=5),historical=True)
    by_value={x['value']:x for x in rows}
    assert datetime.fromisoformat(by_value['active']['valid_to']) == T+timedelta(days=2)
    assert datetime.fromisoformat(by_value['inactive']['valid_to']) == T+timedelta(days=4)
    assert by_value['pending']['valid_to'] is None


def test_cancel_only_matching_revision_at_shared_effective_time(env):
    put(env,'active')
    when=T+timedelta(days=5)
    put(env,'inactive',recorded=T+timedelta(hours=1),effective=when,correction=True)
    put(env,'pending',recorded=T+timedelta(hours=2),effective=when,correction=True)
    _, d=put(env,'inactive',recorded=T+timedelta(hours=3),cancel=when)
    assert d.action == 'CANCEL'
    assert [x['value'] for x in values(env,when)] == ['pending']


def test_existing_database_gets_non_destructive_cardinality_migration(env):
    store,manager,path=env
    put(env,'active')
    with store._connection() as conn:
        conn.execute('ALTER TABLE memories DROP COLUMN cardinality')
    manager=MemoryManager(MemoryStore(str(path)))
    aid=manager.identities('u')[0].account_id
    assert [x['value'] for x in manager.as_of('u',aid,T)] == ['active']
    assert manager.as_of('u',aid,T)[0]['cardinality'] == 'single'


def test_historical_queries_do_not_leak_cancellation_before_recording(env):
    store,manager,_=env
    put(env,'active')
    when=T+timedelta(days=5)
    put(env,'inactive',recorded=T+timedelta(hours=1),effective=when,correction=True)
    put(env,'inactive',recorded=T+timedelta(hours=3),cancel=when)
    aid=manager.identities('u')[0].account_id
    with store._connection() as conn:
        before=manager.project(conn,'u',aid,when,known_at=T+timedelta(hours=2),historical=True)
        after=manager.project(conn,'u',aid,when,known_at=T+timedelta(hours=4),historical=True)
    assert {x['value'] for x in before} == {'active','inactive'}
    assert {x['value'] for x in after} == {'active','inactive'}
    assert next(x for x in after if x['value']=='inactive')['lifecycle'] == 'cancelled'


def test_retrieval_keeps_cancelled_revision_and_source_reference(env):
    store, manager, _ = env
    put(env,'active')
    when=T+timedelta(days=5)
    put(env,'inactive',recorded=T+timedelta(hours=1),effective=when,correction=True)
    cancel_mid,_=put(env,'inactive',recorded=T+timedelta(hours=2),cancel=when)
    account=manager.identities('u')[0]
    result=MemoryRetriever(store).retrieve(RetrievalRequest(user_id='u',account_ids=(account.account_id,),entity_status='resolved',query='status inactive',as_of=when,historical=True))
    cancelled=[x for x in result.evidence if x.lifecycle == 'cancelled']
    assert len(cancelled)==1 and cancelled[0].cancellation_source.message_id == cancel_mid
    from pilot.memory.ownership import verify_context
    verify_context(store,'u',(account,),result)


def test_forged_cancel_evidence_is_rejected(env):
    from pilot.memory.ownership import verify_context
    from pilot.memory.retriever import Source
    store, manager, _=env
    put(env,'active')
    when=T+timedelta(days=5)
    put(env,'inactive',recorded=T+timedelta(hours=1),effective=when,correction=True)
    mid,_=put(env,'inactive',recorded=T+timedelta(hours=2),cancel=when)
    account=manager.identities('u')[0]
    result=MemoryRetriever(store).retrieve(RetrievalRequest(user_id='u',account_ids=(account.account_id,),entity_status='resolved',query='inactive',as_of=when,historical=True))
    bad=next(x for x in result.evidence if x.lifecycle == 'cancelled').model_copy(update={'cancellation_source':Source(message_id=mid,quote='forged',timestamp=T+timedelta(hours=2))})
    forged=result.model_copy(update={'evidence':(bad,)})
    with pytest.raises(ValueError,match='Cancellation source'): verify_context(store,'u',(account,),forged)
