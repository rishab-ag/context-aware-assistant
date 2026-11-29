import json
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from evaluation.budget import BudgetError, SpendingGuard
from evaluation.estimate import estimate
from evaluation.judge import Judge, Verdict
from evaluation.metrics import summarize
from evaluation.mock import client_factory, mock_assistants
from evaluation.report import generate
from evaluation.runner import run
from evaluation.scenarios import ScenarioError, load_scenario
from pilot.llm.client import LLMConfig, Pricing, ResponsesClient, operation_guard


def scenario(tmp_path):
    path = tmp_path / 'test.jsonl'
    events = [
        {'type':'start','user':'u','session':'s','ts':'2026-01-01T00:00:00Z'},
        {'type':'msg','user':'u','session':'s','ts':'2026-01-01T00:01:00Z','text':'Acme is active.'},
        {'type':'restart'},
        {'type':'probe','user':'u','session':'s','ts':'2026-01-01T00:02:00Z','text':'Acme status?', 'expect':{'should':'active','should_not':'invent','tags':['long_term_recall']}},
    ]
    path.write_text(''.join(json.dumps(e)+'\n' for e in events))
    return load_scenario(path)


CONFIG = {'model':'test','api_key_env':'KEY','max_retries':0, 'max_output_tokens':10}


def test_parser_validation(tmp_path):
    s = scenario(tmp_path)
    assert len(s['events']) == 4 and len(s['sha256']) == 64
    for text in ('{bad', json.dumps({'type':'probe'}), json.dumps({'type':'evil'})):
        path = tmp_path / 'invalid.jsonl'; path.write_text(text)
        with pytest.raises(ScenarioError): load_scenario(path)


def test_replay_restart_isolation_and_deterministic_report(tmp_path):
    s = scenario(tmp_path)
    judge = lambda path: Judge(client_factory(path, LLMConfig('test','KEY',max_retries=0)))
    with mock_assistants():
        result = run([s], ['baseline','proposed'], tmp_path/'run', CONFIG, judge, mode='mock')
    assert result['status'] == 'complete'
    for system in ('baseline','proposed'):
        probe = result['systems'][system]['probes'][0]
        assert probe['status'] == 'completed' and probe['passed'] is None
        assert result['systems'][system]['metrics']['quality']['overall_success']['denominator'] == 1
        assert len(result['systems'][system]['events']) == 4
    assert (tmp_path/'run'/'state'/'baseline'/'0'/'baseline'/'pilot.sqlite3').exists()
    assert (tmp_path/'run'/'state'/'proposed'/'0'/'pilot.sqlite3').exists()
    path = tmp_path/'run'/'results.json'; generate(path)
    first = (path.parent/'report.md').read_bytes(), (path.parent/'results.csv').read_bytes()
    generate(path)
    assert first == ((path.parent/'report.md').read_bytes(), (path.parent/'results.csv').read_bytes())
    assert 'not an evaluated answer' in path.read_text()


def test_expectation_not_passed_to_assistant_and_judge_only_same_user(tmp_path, monkeypatch):
    import evaluation.runner as r
    s = scenario(tmp_path)
    s['events'].insert(1, {'type':'start','user':'v','session':'s','ts':'2026-01-01T00:00:00Z'})
    s['events'].insert(2, {'type':'msg','user':'v','session':'s','ts':'2026-01-01T00:00:00Z','text':'other user private'})
    calls=[]
    class Fake:
        def __init__(self, path, config): pass
        def start_session(self,*args): pass
        def end_session(self,*args): pass
        def chat(self,*args): calls.append(args); return NS(text='active', input_tokens=10)
    class J:
        client = None
        def evaluate(self,q,exp,answer,evidence):
            assert 'other user private' not in evidence
            return Verdict(required_satisfied=True,prohibited_occurred=False,unsupported_claims=[],justification='ok')
    monkeypatch.setitem(r.SYSTEMS,'baseline',Fake)
    out=run([s],['baseline'],tmp_path/'out',CONFIG,J(),mode='mock')
    assert all(len(args) == 4 and not any(isinstance(x,dict) for x in args) for args in calls)
    assert out['systems']['baseline']['probes'][0]['passed'] is True


def test_judge_validation_cache_and_null():
    with pytest.raises(ValidationError): Verdict(required_satisfied='yes', prohibited_occurred=False, unsupported_claims=[], justification='bad')
    value=Verdict(required_satisfied=None,prohibited_occurred=False,unsupported_claims=None,justification='unclear')
    client=NS(generate_structured=Mock(return_value=NS(value=value)))
    judge=Judge(client); exp={'should':'a','should_not':'b'}
    assert judge.evaluate('q',exp,'answer',['source']).passed is None
    assert Verdict(required_satisfied=True, prohibited_occurred=False, unsupported_claims=['invented claim'], justification='unsupported').passed is False
    judge.evaluate('q',exp,'answer',['source'])
    assert client.generate_structured.call_count == 1


def test_failed_probes_counted_and_unassessed_metrics():
    probes=[{'passed':True,'tags':['abstention'],'unsupported_claims':[],'prohibited_occurred':False},
            {'passed':False,'tags':['abstention'],'unsupported_claims':None,'prohibited_occurred':None},
            {'passed':None,'tags':['abstention'],'unsupported_claims':None,'prohibited_occurred':None}]
    q=summarize(probes,[],[])['quality']
    assert q['overall_success'] == {'numerator':1,'denominator':3,'rate':1/3,'unassessed':1}
    assert q['abstention']['denominator'] == 3 and q['hallucination']['denominator'] == 1
    assert q['retrieval_recall_at_k']['rate'] is None


def test_cost_estimate_and_invalid_values(tmp_path):
    s=scenario(tmp_path)
    e=estimate([s],['baseline','proposed'],input_rate='1',output_rate='2',count_cost='.01',max_input=1000,max_output=10,max_retries=1)
    assert Decimal(e['estimated_maximum']) > 0 and e['max_count_attempts'] > 0
    with pytest.raises(BudgetError): estimate([s],['proposed'],input_rate=None,output_rate='2',count_cost='0',max_input=100,max_output=10,max_retries=0)


def test_guard_reserves_before_all_provider_attempts_and_unknown_usage(tmp_path):
    p=NS(responses=NS(input_tokens=NS(count=Mock(return_value=NS(input_tokens=100))),create=Mock(return_value=NS(usage=None))))
    c=ResponsesClient(str(tmp_path/'client'),LLMConfig('m','KEY',max_output_tokens=10,max_retries=0,pricing=Pricing('1','1','2')),client=p)
    guard=SpendingGuard(tmp_path/'budget.json','0.00001','0.001',10,1000)
    with operation_guard(guard), pytest.raises(BudgetError): c.generate_text('system',[{'role':'user','content':'hello'}])
    assert not p.responses.input_tokens.count.called and not p.responses.create.called
    guard=SpendingGuard(tmp_path/'budget2.json','1','0.001',10,1000)
    with operation_guard(guard), pytest.raises(BudgetError,match='Unknown usage'):
        c.generate_text('system',[{'role':'user','content':'hello'}])
    assert guard.stopped and len(guard.reservations) == 2 and guard.reserved > Decimal('0.001')
    with pytest.raises(BudgetError): SpendingGuard(tmp_path/'bad.json','1',None,10,1000)


def test_budget_exhaustion_keeps_partial_results(tmp_path):
    s=scenario(tmp_path)
    cfg={**CONFIG,'pricing':Pricing('1','1','1')}
    judge=lambda p: Judge(client_factory(p,LLMConfig('test','KEY',max_retries=0,max_output_tokens=10,pricing=Pricing('1','1','1'))))
    guard=lambda p: SpendingGuard(p,'0','0.01',10,1000)
    with mock_assistants():
        result=run([s],['baseline','proposed'],tmp_path/'out',cfg,judge,mode='mock',guard=guard)
    assert result['status']=='budget_stopped' and (tmp_path/'out'/'results.json').exists()
    assert result['systems']['baseline']['probes'][0]['status']=='pending'
    assert result['systems']['proposed']['probes'][0]['status']=='pending'


def test_cli_defaults_to_dry_run_and_live_requires_approval(tmp_path,capsys):
    from evaluation.__main__ import main
    scenario(tmp_path)
    path=str(tmp_path/'test.jsonl')
    assert main(['run',path])==0 and 'dry-run' in capsys.readouterr().out
    with pytest.raises(SystemExit): main(['run','--mode','live','--output',str(tmp_path/'out'),path])
    assert not (tmp_path/'out').exists()


def test_guard_retries_each_reserve_and_cached_rate_is_conservative(tmp_path):
    import openai
    import httpx2
    request=httpx2.Request('POST','https://example.invalid')
    error=openai.APIConnectionError(request=request)
    count=Mock(side_effect=[error, NS(input_tokens=10)])
    create=Mock(return_value=NS(usage=NS(input_tokens=10,output_tokens=1,input_tokens_details=NS(cached_tokens=10)),status='completed',output=[],output_text='ok'))
    provider=NS(responses=NS(input_tokens=NS(count=count),create=create))
    config=LLMConfig('m','KEY',max_output_tokens=5,max_retries=1,backoff_seconds=0,pricing=Pricing('1','10','1'))
    client=ResponsesClient(str(tmp_path/'db'),config,client=provider,sleep=lambda _: None)
    guard=SpendingGuard(tmp_path/'ledger.json','1','0.001',5,1000)
    with operation_guard(guard): client.generate_text('s',[{'role':'user','content':'m'}])
    assert len(guard.reservations)==3
    assert guard.reservations[-1]['maximum']==str(Decimal(155)/Decimal(1000000))
    assert count.call_count==2 and create.call_count==1


def test_retrieval_recall_annotations_count_only_instrumented():
    probes=[{'passed':True,'tags':[], 'expected_evidence':['source1','source2'], 'retrieved_evidence':['source1'], 'unsupported_claims':[]},
            {'passed':None,'tags':[], 'expected_evidence':['source3'], 'retrieved_evidence':None}]
    assert summarize(probes,[],[])['quality']['retrieval_recall_at_k']=={'numerator':1,'denominator':2,'rate':.5,'unassessed':1}


def test_live_budget_cannot_exceed_project_ceiling(tmp_path):
    from evaluation.__main__ import main
    scenario(tmp_path)
    with pytest.raises(SystemExit):
        main(['run','--mode','live','--approve-paid','--budget','6','--input-price','0','--cached-input-price','0','--output-price','0','--count-request-max','0','--output',str(tmp_path/'out'),str(tmp_path/'test.jsonl')])
    assert not (tmp_path/'out').exists()


def test_openai_counting_defaults_to_free_for_offline_estimate(capsys):
    from evaluation.__main__ import main
    assert main(['run', '--input-price', '.75', '--cached-input-price', '.075',
                 '--output-price', '4.50', 'scenarios/custom/06_unknown.jsonl']) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload['estimate']['estimated_maximum'] != 'unknown: pricing bounds not provided'


def test_scenario_plan_counts_calls():
    from evaluation.plan import scenario_plan
    plan = scenario_plan('scenarios/custom/06_unknown.jsonl')
    assert (plan['turns'], plan['probes']) == (1, 1)
    assert (plan['baseline_generation'], plan['proposed_generation'], plan['judge_max']) == (1, 1, 2)
    assert Decimal(plan['expected_usd']) < Decimal(plan['maximum_usd'])


def test_live_replay_stops_before_retrying_a_failed_turn(tmp_path, monkeypatch):
    from evaluation import runner

    class FailingAssistant:
        calls = 0
        def __init__(self, data_dir, config):
            pass
        def start_session(self, user_id, session_id, ts):
            pass
        def chat(self, user_id, session_id, message, ts):
            FailingAssistant.calls += 1
            raise RuntimeError('simulated failure')

    monkeypatch.setitem(runner.SYSTEMS, 'proposed', FailingAssistant)
    guard = SpendingGuard(tmp_path / 'guard.json', '0.12', '0', 1024, 12000)
    judge = NS(client=NS())
    result = run([scenario(tmp_path)], ['proposed'], tmp_path / 'result', CONFIG,
                 judge, mode='live', guard=guard, approved=True)
    assert result['status'] == 'failed'
    assert FailingAssistant.calls == 1
    assert [event['type'] for event in result['systems']['proposed']['events']] == ['start', 'msg']
    assert result['systems']['proposed']['probes'][0]['status'] == 'pending'


def test_mock_manifest_records_implementation_version_and_fingerprint(tmp_path):
    from evaluation.__main__ import main
    from pilot.version import IMPLEMENTATION_VERSION, source_fingerprint
    output = tmp_path / 'versioned'
    assert main(['run', '--mode', 'mock', '--output', str(output),
                 'scenarios/custom/06_unknown.jsonl']) == 0
    manifest = json.loads((output / 'manifest.json').read_text())
    assert manifest['implementation_version'] == IMPLEMENTATION_VERSION
    assert manifest['source_sha256'] == source_fingerprint()


def test_purpose_limit_is_enforced_before_generation(tmp_path):
    from types import SimpleNamespace as NS
    from pilot.llm.client import LLMConfig, Pricing
    guard = SpendingGuard(tmp_path/'purpose.json', '1', '0', 10, 20000, {'extraction': 1000})
    config = LLMConfig('mock', 'KEY', pricing=Pricing('1','1','1'))
    params = {'model': 'mock', 'input': [], 'max_output_tokens': 10}
    guard.after(config, 'token_counting', params, NS(input_tokens=995))
    with pytest.raises(BudgetError):
        guard.before(config, 'extraction', params)
    assert guard.reserved == 0


def test_estimate_separate_reply_and_helper_output_limits():
    scenario = {'events': [{'type':'msg'}, {'type':'probe'}]}
    result = estimate([scenario], ['baseline','proposed'], input_rate='0.75', output_rate='4.5', count_cost='0', max_input=20000, max_output=1024, helper_max_output=512, max_retries=0, purpose_limits={'generation':9024,'extraction':15000,'evaluation':20000})
    assert result['purpose_bounds']['generation']['max_output'] == 1024
    assert result['purpose_bounds']['extraction']['max_output'] == 512
    assert result['purpose_bounds']['evaluation']['max_output'] == 512
    assert result['purpose_bounds']['generation']['attempts'] == 4
    assert result['purpose_bounds']['extraction']['attempts'] == 4
    assert result['purpose_bounds']['evaluation']['attempts'] == 2


def test_handled_degradation_metrics_account_failed_extraction_cost():
    operations = [{'purpose':'extraction','input_tokens':2428,'output_tokens':512,'success':False,'incomplete_reason':'max_output_tokens','estimated_cost':'0.004125','retries':0}]
    events = [{'status':'degraded','input_tokens':100,'degraded_extractions':[{'reason':'max_output_tokens'}]}]
    efficiency = summarize([],operations,[],events)['efficiency']
    assert efficiency['degraded_extraction_calls'] == 1 and efficiency['handled_degradation_events'] == 1
    assert efficiency['helper_cost']['known_total'] == '0.004125'
    assert efficiency['degraded_extraction_cost']['known_total'] == '0.004125'


def test_replay_continues_after_handled_degradation(tmp_path, monkeypatch):
    from pilot.assistant import Reply
    class Fake:
        def __init__(self, path, config): self._last_degradations = []
        def start_session(self, *args): pass
        def end_session(self, *args): pass
        def chat(self, user, session, text, ts):
            self._last_degradations = [{'message_id':1,'operation':'extraction','reason':'max_output_tokens'}] if text == 'Acme is active.' else []
            return Reply('mock', 42)
    monkeypatch.setitem(__import__('evaluation.runner',fromlist=['SYSTEMS']).SYSTEMS, 'proposed', Fake)
    result=run([scenario(tmp_path)], ['proposed'], tmp_path/'degraded', CONFIG, lambda p: Judge(client_factory(p,LLMConfig('test','KEY'))), mode='mock')
    events=result['systems']['proposed']['events']
    assert result['status']=='complete' and next(e for e in events if e['type']=='msg')['status']=='degraded'
    assert next(e for e in events if e['type']=='probe')['status']=='ok'
    assert result['systems']['proposed']['metrics']['efficiency']['handled_degradation_events']==1


def test_fatal_provider_error_stops_live_replay_without_retry(tmp_path, monkeypatch):
    from pilot.llm.client import NetworkError
    class Fake:
        def __init__(self, path, config): pass
        def start_session(self, *args): pass
        def chat(self, *args): raise NetworkError('provider failure')
    monkeypatch.setitem(__import__('evaluation.runner',fromlist=['SYSTEMS']).SYSTEMS, 'proposed', Fake)
    result=run([scenario(tmp_path)], ['proposed'], tmp_path/'fatal', CONFIG, lambda p: Judge(client_factory(p,LLMConfig('test','KEY'))), mode='live', approved=True, guard=lambda p: SpendingGuard(p,'1','0',10,20000))
    assert result['status']=='failed' and result['failure']['error']=='NetworkError'
    assert result['failure']['operation']=='assistant_chat' and result['failure']['event']==1
    assert not any(e['type']=='probe' for e in result['systems']['proposed']['events'])


def test_separate_run_comparison_checks_compatibility_and_preserves_inputs(tmp_path):
    from evaluation.compare_runs import compare, KEYS
    from evaluation.compatibility import baseline_fingerprint
    from pilot.version import source_fingerprint
    baseline=tmp_path/'old'; proposed=tmp_path/'new'; baseline.mkdir(); proposed.mkdir()
    ref=json.loads((Path('evaluation')/'baseline_136_fingerprint.json').read_text())
    shared={k:'same' for k in KEYS}; shared.update(mode='live',scenarios=[{'name':'s','sha256':'123'}])
    bm={**shared,'source_sha256':ref['source_sha256']}
    pm={**shared,'source_sha256':source_fingerprint(),'baseline_compatibility':baseline_fingerprint()}
    probe={'scenario':'s','event':2,'status':'completed','passed':False}
    event={'status':'ok','event':2,'type':'probe'}
    br={'mode':'live','status':'failed','scenarios':shared['scenarios'],'systems':{'baseline':{'probes':[probe],'events':[event],'metrics':{}}},'judge_metrics':{}}
    pr={'mode':'live','status':'complete','scenarios':shared['scenarios'],'systems':{'proposed':{'probes':[probe],'events':[event],'metrics':{}}},'judge_metrics':{}}
    for d,m,r in ((baseline,bm,br),(proposed,pm,pr)):
        (d/'manifest.json').write_text(json.dumps(m)); (d/'results.json').write_text(json.dumps(r))
    original=(baseline/'results.json').read_bytes()
    report=compare(baseline,proposed,tmp_path/'comparison.json')
    assert report['baseline']['probes'][0]['passed'] is False and (baseline/'results.json').read_bytes()==original
    pm['max_output_tokens']=100; (proposed/'manifest.json').write_text(json.dumps(pm))
    with pytest.raises(ValueError,match='settings differ'): compare(baseline,proposed,tmp_path/'other.json')
