from datetime import datetime, timedelta, timezone
import sqlite3

import pytest

from pilot.memory.manager import MemoryManager
from pilot.memory.retriever import MemoryRetriever, RetrievalRequest
from pilot.memory.schemas import EntityReference, ExtractionResult, MemoryCandidate
from pilot.memory.store import MemoryStore

T = datetime(2026, 1, 1, tzinfo=timezone.utc)


@pytest.fixture
def env(tmp_path):
    store = MemoryStore(str(tmp_path))
    store.start_session('u', 's', T)
    manager = MemoryManager(store)
    def make_account(name):
        text = f'{name} is active.'
        mid = store.add_message('u','s','user',text,T)
        entity = EntityReference(status='new', account_id=None, name=name, stakeholder_id=None, reason='new')
        candidate = MemoryCandidate(account=entity,memory_type='business_fact',subject=name,attribute='status',value='active',source_message_id=mid,source_quote=text,recorded_at=T,effective_at=None,event_status=None,assertion_status='confirmed',scope='durable')
        manager.process('u',mid,ExtractionResult(candidates=(candidate,),rejected=()))
        return next(a for a in manager.identities('u') if a.name == name)
    a, b = make_account('Acme'), make_account('Contoso')
    return store,manager,MemoryRetriever(store),a,b


def add(env, account, text, *, attribute='topic', value='confirmed', kind='business_fact', subject=None, ts=T, scope='durable', assertion='confirmed', event=None, stakeholder=None):
    store,manager,*_ = env
    mid = store.add_message('u','s','user',text,ts)
    entity = EntityReference(status='resolved',account_id=account.account_id,name=account.name,stakeholder_id=stakeholder,reason='known')
    candidate = MemoryCandidate(account=entity,memory_type=kind,subject=subject or account.name,attribute=attribute,value=value,source_message_id=mid,source_quote=text,recorded_at=ts,effective_at=None,event_status=event,assertion_status=assertion,scope=scope)
    decision = manager.process('u',mid,ExtractionResult(candidates=(candidate,),rejected=()))[0]
    assert decision.action != 'IGNORE',decision
    return mid,decision


def req(a, query, **kwargs):
    return RetrievalRequest(user_id='u',account_ids=(a.account_id,),entity_status='resolved',query=query,as_of=T+timedelta(days=100),**kwargs)


def texts(result):
    return [x.text for x in result.evidence]


def test_old_preference_after_unrelated_sessions_and_proposal_priority(env):
    store,_,retriever,a,b = env
    add(env,a,'Acme proposal format is one-page.',kind='account_preference',attribute='proposal format',value='one-page')
    for i in range(15):
        store.start_session('u',f'other{i}',T)
        store.add_message('u',f'other{i}','user',f'Contoso reported unrelated result {i}.',T+timedelta(days=i))
    result = retriever.retrieve(req(a,'Prepare an Acme proposal',intent='proposal drafting'))
    assert any('one-page' in text for text in texts(result))
    assert all(e.account_id == a.account_id and 'Contoso' not in e.text for e in result.evidence)
    assert result.evidence[0].ranking.preference_for_intent


def test_stakeholder_and_alias(env):
    store,manager,retriever,a,b = env
    add(env,a,'Acme contact Dana is CFO.',kind='stakeholder',subject='Dana',attribute='role',value='CFO')
    person = next(x for x in manager.identities('u') if x.account_id==a.account_id).stakeholders[0]
    mid = store.add_message('u','s','user','Acme is also called AC.',T)
    manager.add_alias('u',a.account_id,'AC',mid,'Acme is also called AC.')
    result = retriever.retrieve(req(a,'Who is the CFO for AC?',stakeholder_ids=(person.stakeholder_id,)))
    assert any('Dana' in x for x in texts(result))
    assert any(e.ranking.stakeholder_match for e in result.evidence)


def test_early_raw_information_long_session_and_index_trigger(env):
    store,_,retriever,a,b = env
    mid = store.add_message('u','s','user','Acme pilot started in April.',T)
    for i in range(50): store.add_message('u','s','user',f'Contoso routine update {i}.',T+timedelta(minutes=i))
    result = retriever.retrieve(req(a,'When did the pilot start?',session_id='s'))
    assert any(e.evidence_id==str(mid) and e.retrieval_method=='fts_message' for e in result.evidence)
    assert all('Contoso' not in e.text for e in result.evidence)


def test_multi_account_retrieval_and_ambiguity(env):
    _,_,r,a,b=env
    add(env,a,'Acme renewal is pending.',attribute='renewal',value='pending')
    add(env,b,'Contoso renewal is approved.',attribute='renewal',value='approved')
    both = RetrievalRequest(user_id='u',account_ids=(a.account_id,b.account_id),entity_status='resolved',query='Compare renewal',as_of=T+timedelta(days=1))
    assert {e.account_id for e in r.retrieve(both).evidence} == {a.account_id,b.account_id}
    assert r.retrieve(req(a,'Compare Acme and Contoso renewal')).status=='ambiguous'
    assert r.retrieve(RetrievalRequest(user_id='u',entity_status='ambiguous',as_of=T)).status=='ambiguous'
    assert r.retrieve(RetrievalRequest(user_id='u',entity_status='unresolved',as_of=T)).status=='unresolved'


def test_cross_user_and_unknown_ids(env):
    store,_,r,a,b=env
    store.start_session('v','s',T)
    store.add_message('v','s','user','Acme secret renewal detail.',T)
    assert r.retrieve(RetrievalRequest(user_id='v',account_ids=(a.account_id,),entity_status='resolved',query='secret',as_of=T)).status=='unknown_account'
    assert r.retrieve(req(a,'secret')).status=='no_evidence'
    assert r.retrieve(req(a,'renewal',stakeholder_ids=('unknown',))).status=='unknown_stakeholder'


def test_current_historical_and_point_in_time(env):
    _,_,r,a,b=env
    add(env,a,'Acme proposal format is one-page.',attribute='format',value='one-page',kind='account_preference')
    add(env,a,'Acme proposal format is now three-page.',attribute='format',value='three-page',kind='account_preference',ts=T+timedelta(days=1))
    current = r.retrieve(req(a,'proposal format',intent='draft'))
    structured = [e for e in current.evidence if e.retrieval_method=='structured']
    assert any('three-page' in e.text for e in structured)
    assert all('one-page' not in e.text for e in structured)
    past = r.retrieve(RetrievalRequest(user_id='u',account_ids=(a.account_id,),entity_status='resolved',query='proposal format',as_of=T))
    assert any('one-page' in e.text for e in past.evidence)
    assert all('three-page' not in e.text for e in past.evidence)
    history = r.retrieve(req(a,'proposal format',historical=True))
    assert {e.lifecycle for e in history.evidence if e.retrieval_method=='structured'} >= {'superseded','active'}


def test_temporary_tentative_disputed_labels(env):
    _,_,r,a,b=env
    add(env,a,'Acme proposal format is one-page.',attribute='format',value='one-page',kind='account_preference')
    add(env,a,'Acme board meeting proposal format is five-page.',attribute='format',value='five-page',kind='account_preference',scope='temporary')
    add(env,a,'Acme proposal format might be two-page.',attribute='format',value='two-page',kind='account_preference',assertion='tentative')
    add(env,a,'Acme proposal format is three-page.',attribute='format',value='three-page',kind='account_preference')
    result = r.retrieve(req(a,'proposal format'))
    structured=[e for e in result.evidence if e.retrieval_method=='structured']
    assert all(e.scope!='temporary' for e in structured)
    assert any(e.assertion_status=='tentative' for e in structured)
    assert any(e.lifecycle=='disputed' for e in structured)
    scoped=r.retrieve(req(a,'proposal format',temporary_scope='board meeting'))
    assert any(e.scope=='temporary' and 'expiry_unknown' in e.applicability for e in scoped.evidence)


def test_special_characters_empty_and_paraphrase_limit(env):
    store,_,r,a,b=env
    store.add_message('u','s','user','Acme launch was postponed.',T)
    assert r.retrieve(req(a,'" OR * : ( )')).status=='no_evidence'
    assert r.retrieve(req(a,'')).status=='no_evidence'
    assert r.retrieve(req(a,'launch postponed')).status=='ok'
    assert r.retrieve(req(a,'deferred rollout')).status=='no_evidence'


def test_mixed_account_passages_and_recent_assistant_untrusted(env):
    store,_,r,a,b=env
    store.add_message('u','s','user','Acme renewal is pending. Contoso renewal is approved.',T)
    store.add_message('u','s','user','Acme and Contoso renewal details are confidential.',T)
    store.add_message('u','s','assistant','Acme draft is ready. Contoso has a secret.',T)
    result=r.retrieve(req(a,'renewal',session_id='s'))
    assert all('Contoso' not in e.text and all('Contoso' not in x.quote for x in e.sources) for e in result.evidence)
    assert any('Acme renewal is pending' in e.text for e in result.evidence)
    assert any(e.role=='assistant' and e.assertion_status=='conversation_only' for e in result.evidence)


def test_dedup_ranking_restart_and_rollback(env,tmp_path):
    store,_,r,a,b=env
    mid,_=add(env,a,'Acme renewal is pending.',attribute='renewal',value='pending')
    q=req(a,'renewal pending')
    one=r.retrieve(q)
    assert len([e for e in one.evidence if any(s.message_id==mid for s in e.sources)])==1
    assert one == r.retrieve(q)
    with pytest.raises(RuntimeError):
        with store._connection() as conn:
            conn.execute('INSERT INTO messages(user_id,session_id,role,content,timestamp,processing_status) VALUES (?,?,?,?,?,?)',('u','s','user','Acme quasarword',T.isoformat(timespec='microseconds'),'pending'))
            raise RuntimeError('rollback')
    assert r.retrieve(req(a,'quasarword')).status=='no_evidence'
    reopened=MemoryRetriever(MemoryStore(str(tmp_path)))
    assert reopened.retrieve(q)==one


def test_followup_account_switch_and_future_exclusion(env):
    store,_,r,a,b=env
    store.add_message('u','s','user','Acme renewal is pending.',T)
    store.add_message('u','s','user','Contoso renewal is confirmed.',T+timedelta(days=1))
    store.add_message('u','s','user','Acme renewal is urgent.',T+timedelta(days=50))
    query=RetrievalRequest(user_id='u',session_id='s',account_ids=(b.account_id,),entity_status='resolved',query='renewal',as_of=T+timedelta(days=2))
    result=r.retrieve(query)
    assert result.status=='ok' and all('Acme' not in e.text for e in result.evidence)
    query=RetrievalRequest(user_id='u',account_ids=(a.account_id,),entity_status='resolved',query='urgent',as_of=T+timedelta(days=2))
    assert r.retrieve(query).status=='no_evidence'


def test_temporary_evidence_does_not_leak_into_default_raw_or_recent(env):
    _,_,r,a,b=env
    add(env,a,'Acme board meeting proposal format is five-page.',attribute='format',value='five-page',kind='account_preference',scope='temporary')
    normal=r.retrieve(req(a,'proposal format',session_id='s'))
    assert all('five-page' not in e.text and all('five-page' not in s.quote for s in e.sources) for e in normal.evidence)
    scoped=r.retrieve(req(a,'proposal format',session_id='s',temporary_scope='board meeting'))
    assert any('five-page' in e.text for e in scoped.evidence)


def test_context_only_is_not_reported_as_matching_evidence(env):
    store,_,r,a,b=env
    store.add_message('u','s','assistant','Acme draft is ready.',T)
    result=r.retrieve(req(a,'nonexistentword',session_id='s'))
    assert result.status=='no_evidence'
    assert result.evidence and all(e.retrieval_method=='recent_context' for e in result.evidence)


def test_other_users_cannot_influence_scoped_bm25(env):
    store,_,r,a,b=env
    store.add_message('u','s','user','Acme launch completed.',T)
    before=r.retrieve(req(a,'launch completed'))
    store.start_session('v','s',T)
    for i in range(20): store.add_message('v','s','user',f'Acme launch completed other user {i}.',T)
    assert r.retrieve(req(a,'launch completed')) == before


def test_source_passage_when_memory_source_mentions_multiple_accounts(env):
    store,manager,r,a,b=env
    text='Acme renewal is pending. Contoso renewal is approved.'
    mid=store.add_message('u','s','user',text,T)
    entity=EntityReference(status='resolved',account_id=a.account_id,name=a.name,stakeholder_id=None,reason='known')
    c=MemoryCandidate(account=entity,memory_type='business_fact',subject='Acme',attribute='renewal',value='pending',source_message_id=mid,source_quote='Acme renewal is pending.',recorded_at=T,effective_at=None,event_status=None,assertion_status='confirmed',scope='durable')
    assert manager.process('u',mid,ExtractionResult(candidates=(c,),rejected=()))[0].action != 'IGNORE'
    with store._connection() as conn:
        conn.execute('UPDATE memory_sources SET quote=? WHERE user_id=? AND message_id=?', (text, 'u', mid))
    result=r.retrieve(req(a,'renewal pending'))
    assert any(e.retrieval_method=='structured' and e.sources[0].quote=='Acme renewal is pending.' for e in result.evidence)
    assert all('Contoso' not in s.quote for e in result.evidence for s in e.sources)


def test_index_backfill_and_future_account_visibility(tmp_path):
    store=MemoryStore(str(tmp_path));store.start_session('u','s',T);manager=MemoryManager(store)
    future=T+timedelta(days=1)
    text='Zenith renewal is active.'
    mid=store.add_message('u','s','user',text,future)
    e=EntityReference(status='new',account_id=None,name='Zenith',stakeholder_id=None,reason='new')
    c=MemoryCandidate(account=e,memory_type='business_fact',subject='Zenith',attribute='renewal',value='active',source_message_id=mid,source_quote=text,recorded_at=future,effective_at=None,event_status=None,assertion_status='confirmed',scope='durable')
    manager.process('u',mid,ExtractionResult(candidates=(c,),rejected=()))
    aid=manager.identities('u')[0].account_id
    r=MemoryRetriever(store)
    before=RetrievalRequest(user_id='u',account_ids=(aid,),entity_status='resolved',query='renewal',as_of=T)
    assert r.retrieve(before).status=='unknown_account'
    after=before.model_copy(update={'as_of':future})
    assert r.retrieve(after).status=='ok'


def test_preference_recalled_from_source_when_attribute_is_generic(env):
    _,_,r,a,_=env
    add(env,a,'Acme requests one-page proposals.',kind='account_preference',attribute='format',value='one-page')
    result=r.retrieve(req(a,'draft a proposal',intent='proposal drafting'))
    assert any(e.retrieval_method=='structured' and 'one-page' in e.text for e in result.evidence)


def test_untrusted_memory_fields_and_invalid_quotes_are_not_returned(env):
    store,_,r,a,b=env
    mid,decision=add(env,a,'Acme renewal is pending.',attribute='renewal',value='pending')
    with store._connection() as conn:
        conn.execute('UPDATE memories SET subject=? WHERE user_id=? AND memory_id=?', ('Contoso', 'u', decision.memory_id))
    result=r.retrieve(req(a,'renewal pending'))
    assert all(e.retrieval_method!='structured' for e in result.evidence)
    with store._connection() as conn:
        conn.execute('UPDATE memories SET subject=? WHERE user_id=? AND memory_id=?', ('Acme', 'u', decision.memory_id))
        conn.execute('UPDATE memory_sources SET quote=? WHERE user_id=? AND memory_id=?', ('fabricated quote', 'u', decision.memory_id))
    result=r.retrieve(req(a,'renewal pending'))
    assert all(e.retrieval_method!='structured' for e in result.evidence)


def test_stakeholder_name_expands_search_but_does_not_displace_relevance(env):
    store,manager,r,a,_=env
    add(env,a,'Acme contact Dana is CFO.',kind='stakeholder',subject='Dana',attribute='role',value='CFO')
    person = next(x for x in manager.identities('u') if x.account_id==a.account_id).stakeholders[0]
    store.add_message('u','s','user','Acme Dana attended the picnic.',T+timedelta(days=1))
    result = r.retrieve(req(a,'CFO role',stakeholder_ids=(person.stakeholder_id,)))
    assert result.evidence and 'CFO' in result.evidence[0].text
    assert all('picnic' not in e.text for e in result.evidence)


def test_question_is_context_not_factual_evidence(env):
    store,_,r,a,_=env
    store.add_message('u','s','user','When is Acme renewal?',T)
    result = r.retrieve(req(a,'renewal',session_id='s'))
    assert result.status=='no_evidence'
    assert all(e.retrieval_method=='recent_context' for e in result.evidence)


@pytest.mark.parametrize('kind', ['event', 'commitment', 'deadline'])
def test_time_bound_records_retrievable_even_with_temporary_scope(env, kind):
    _, _, retriever, account, _ = env
    add(env, account, 'Acme review meeting is April 20.', attribute='meeting date',
        value='April 20', kind=kind, scope='temporary', assertion='tentative', event='planned')
    result = retriever.retrieve(RetrievalRequest(user_id='u', account_ids=(account.account_id,), entity_status='resolved', query='review meeting', as_of=T+timedelta(days=200)))
    record = next(e for e in result.evidence if 'April 20' in e.text)
    assert record.scope == 'event_record'
    assert record.assertion_status == 'tentative'
    assert record.event_status == 'planned'
    assert record.applicability == 'event_record_occurrence_and_current_validity_unverified'


def test_legacy_temporary_event_raw_fallback_when_memory_does_not_match(env):
    store, _, retriever, account, _ = env
    mid, _ = add(env, account, 'Acme meeting is April 20.', attribute='meeting',
                 value='April 20', kind='event', scope='temporary', event='planned')
    with store._connection() as db:
        db.execute('DELETE FROM memory_fts WHERE rowid IN (SELECT rowid FROM memories WHERE user_id=? AND memory_type=?)', ('u','event'))
    result = retriever.retrieve(req(account, 'April meeting'))
    assert any(s.message_id == mid and s.quote == 'Acme meeting is April 20.' for e in result.evidence for s in e.sources)


def test_rescheduled_and_cancelled_messages_are_not_current_raw_facts(env):
    store, _, retriever, account, _ = env
    store.add_message('u','s','user','Acme meeting was scheduled for April 20.',T)
    store.add_message('u','s','user','Acme meeting was rescheduled to April 25.',T+timedelta(days=1))
    store.add_message('u','s','user','Acme meeting on April 25 was cancelled.',T+timedelta(days=2))
    result = retriever.retrieve(req(account, 'meeting April'))
    raw = [e for e in result.evidence if e.retrieval_method == 'fts_message']
    assert len(raw) == 3
    assert all(e.applicability == 'historical_context_not_current' and e.lifecycle == 'unknown' for e in raw)


def test_misclassified_temporary_business_fact_does_not_suppress_raw(env):
    _, _, retriever, account, _ = env
    mid, _ = add(env, account, 'Acme contract deadline is May 5.', attribute='deadline',
                 value='May 5', kind='business_fact', scope='temporary')
    result = retriever.retrieve(req(account, 'contract deadline'))
    assert any(e.retrieval_method == 'fts_message' and any(s.message_id == mid for s in e.sources) for e in result.evidence)


def test_preference_misclassification_with_event_status_does_not_hide_raw_source(env):
    _, _, retriever, account, _ = env
    mid, _ = add(env, account, 'Acme renewal meeting is May 5.', attribute='meeting',
                 value='May 5', kind='account_preference', scope='temporary', event='planned')
    result = retriever.retrieve(req(account, 'renewal meeting'))
    assert any(e.retrieval_method == 'fts_message' and any(s.message_id == mid for s in e.sources) for e in result.evidence)
