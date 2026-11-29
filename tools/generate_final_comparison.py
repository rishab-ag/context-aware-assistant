"""Regenerate the final synthetic comparison from preserved live artifacts."""
import json
from decimal import Decimal
from pathlib import Path
from evaluation.metrics import summarize
from pilot.version import source_fingerprint
root=Path(__file__).resolve().parents[1]; a=root/'evaluation_artifacts'
def get(name,file='results.json'): return json.loads((a/name/file).read_text())
x,y=get('final-137-stage-a'),get('final-137-stage-b'); mb=get('final-137-stage-b','manifest.json'); ma=get('final-137-stage-a','manifest.json'); oldb=get('phase13-6-revised-pressure'); oldp=get('phase13-7-proposed-only'); oldcompare=json.loads((a/'phase13-7-comparison.json').read_text())
for m in (ma,mb):
 assert m['source_sha256']=='1b11805c7b287471420ada372e05df5f0666b54b05cb9f198982256fd65b9d11' and m['judge_rubric_version']=='2-qualification-aware' and m['mode']=='live'
for key in ('model','pricing','max_output_tokens','helper_max_output_tokens','max_retries','judge_rubric_version','baseline_compatibility','reasoning_effort','purpose_input_limits'):
 assert ma[key]==mb[key], key
assert source_fingerprint()==ma['source_sha256']; assert x['status']==y['status']=='complete'
rows=['# Final comparative evaluation','', 'Frozen implementation 13.7-extraction-degradation-v1. Stage A and B are independent live batches. The development pressure baseline was evaluated separately under 13.6 and validated compatible with 13.7 by the preserved comparator. Each system retains its own responses. The scenarios and LLM judge criteria are synthetic, not independently reviewed labels.','', '| Scenario | Baseline | Proposed |','| --- | --- | --- |']
probe_data={}; stats={}
for name,old in [('baseline',oldb),('proposed',oldp)]:
 parts=[x['systems'][name],y['systems'][name],old['systems'][name]]
 combined={k:sum((z[k] for z in parts),[]) for k in ('probes','operations','latencies','events')}
 assert len({(z['scenario'],z['event']) for z in combined['probes']})==len(combined['probes'])
 probe_data[name]={z['scenario']:z for z in combined['probes']}; stats[name]=summarize(combined['probes'],combined['operations'],combined['latencies'],combined['events'])
for scenario in sorted(probe_data['baseline']):
 assert scenario in probe_data['proposed']; v=[]
 for sys in ('baseline','proposed'):
  z=probe_data[sys][scenario]; v.append('unassessed' if z['passed'] is None else ('pass' if z['passed'] else 'fail'))
 rows.append(f"| {scenario} | {v[0]} | {v[1]} |")
rows+=['','## Quality and cost','', 'Aggregates below use individual saved probe, operation and latency observations. The P95 uses nearest-rank. Unassessed outcomes are explicit.','']
for sys in ('baseline','proposed'):
 rows+=['### '+sys.title(),'','```json',json.dumps(stats[sys],indent=2,sort_keys=True),'```','']
judges=Decimal(x['judge_metrics']['known_cost'])+Decimal(y['judge_metrics']['known_cost'])+Decimal('0.00788475')+Decimal('0.00789675')
rows += [f'Combined estimated judge cost: **${judges}**, including both preserved separate pressure judgments. Stage B cost including judging: **$0.06447000**. Total known project estimated expenditure is **$0.34495590** plus unreconciled unknown charges.','', 'The exact-string retrieval metric records the Stage A holdout as 0/1 because the expected sentence is a substring of a longer source message. The original 0/1 is retained; manual inspection confirms the sentence was selected in full-history mode. The holdout was not under pressure (7,677 complete proposed input tokens); the earlier development comparison was (10,685). Baseline retrieval recall is unavailable.','', 'Stage B scenarios 01 and 08 were recorded as failures for both systems because literal checks failed even though the judge accepted the answers. In 08 the numerical values were correct; proposed inserted thousands separators and baseline produced a correct calculation that the judge treated as unsupported. In 01 the model named the one-page requirement but literal checks still failed. These are preserved evaluation outcomes and expose a scoring limitation. The older baseline pressure failure was a missing required fact; its prohibited-criterion flag also appears inconsistent. No fatal execution failures occurred.','', 'The baseline matched the proposed system on all 12 new-batch probes and was faster and less costly overall. The proposed system won the single earlier development pressure probe. Twelve extraction calls degraded without aborting replies; extracted attributes can still leave older and corrected facts simultaneously active.','', '## Probe responses and judge reasoning','']
for scenario in sorted(probe_data['baseline']):
 rows += ['### '+scenario,'']
 for sys in ('baseline','proposed'):
  p=probe_data[sys][scenario]; rows += [f"**{sys.title()}** (recorded pass: {p['passed']}): {p.get('answer','[no answer]')}",f"Judge: {p.get('justification')}",'']
rows += ['## Scope','', 'The 11 custom scenarios, compact holdout and separately run development pressure comparison are included. The optional older context-pressure scenario and other historical development experiments are not included in these aggregate scores. The official three JSONL samples and midday product update were not supplied and were not evaluated or implemented. Model alias changes, LLM judgment variance, synthetic expectations, lack of independent human labels and unassessed evidence limit generalization.','']
(root/'docs/final-comparison.md').write_text('\n'.join(rows)); print(json.dumps({'baseline':stats['baseline'],'proposed':stats['proposed'],'judge_cost':str(judges)},indent=2))
