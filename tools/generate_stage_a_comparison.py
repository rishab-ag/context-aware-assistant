import json, math, statistics
from decimal import Decimal
from pathlib import Path
root=Path(__file__).resolve().parents[1]
art=root/'evaluation_artifacts'
d=json.loads((art/'final-137-stage-a/results.json').read_text())
b=json.loads((art/'phase13-6-revised-pressure/results.json').read_text())
p=json.loads((art/'phase13-7-proposed-only/results.json').read_text())
comparison=json.loads((art/'phase13-7-comparison.json').read_text())
m=json.loads((art/'final-137-stage-a/manifest.json').read_text())
assert m['source_sha256']=='1b11805c7b287471420ada372e05df5f0666b54b05cb9f198982256fd65b9d11' and m['judge_rubric_version']=='2-qualification-aware' and d['status']=='complete'
assert all(x['passed'] is not None for z in d['systems'].values() for x in z['probes'])
rows=['# Consolidated live comparison: 13.7','', 'Generated from the saved Stage A results and previously validated separately run 13.6 baseline / 13.7 proposed comparison. These are six synthetic probes per system; criteria are not independent human labels. Original artifacts and judgments remain unchanged.','', '| Scenario | Baseline | Proposed |','| --- | --- | --- |']
for x,y in zip(d['systems']['baseline']['probes'],d['systems']['proposed']['probes']):
 assert x['scenario']==y['scenario']
 rows.append(f"| {x['scenario']} | {'pass' if x['passed'] else 'fail'} | {'pass' if y['passed'] else 'fail'} |")
rows+=['| Revised development pressure (prior compatible pair) | fail | pass |','','## Answers and judgments','']
for x,y in zip(d['systems']['baseline']['probes'],d['systems']['proposed']['probes']):
 rows+=['### '+x['scenario'],'']
 for name,z in [('Baseline',x),('Proposed',y)]: rows += [f"**{name}:** {z['answer']}",f"Judge: {z['justification']}",'']
rows+=['The prior pressure pair and the baseline judge’s inconsistent prohibited-criterion flag are documented in [results-13.7.md](results-13.7.md).','','## Combined efficiency','', '| Measure | Baseline | Proposed |','| --- | ---: | ---: |']
cols=[]
for name,prior in [('baseline',b),('proposed',p)]:
 x=d['systems'][name]; y=prior['systems'][name]; ops=x['operations']+y['operations']; lat=sorted(x['latencies']+y['latencies']); events=x['events']+y['events']; probes=x['probes']+y['probes']
 by=lambda purpose:[o for o in ops if o['purpose']==purpose]
 gen,ext=by('generation'),by('extraction')
 toks=lambda a,k:sum(o[k] or 0 for o in a)
 cost=lambda a:sum((Decimal(o['estimated_cost']) for o in a if o['estimated_cost'] is not None),Decimal(0))
 reply=[e['input_tokens'] for e in events if type(e.get('input_tokens')) is int]
 cols.append([f"{sum(q['passed'] is True for q in probes)}/{len(probes)}",f"{sum(reply)/len(reply):.2f} / {max(reply)}",f"{toks(gen,'input_tokens')} / {toks(gen,'output_tokens')}",f"{toks(ext,'input_tokens')} / {toks(ext,'output_tokens')}",f"{statistics.median(lat):.2f} / {lat[math.ceil(.95*len(lat))-1]:.2f}",f"${cost(gen)+cost(ext):.8f}",f"{sum(not o['success'] for o in ext)}/{len(ext)}",str(sum(e.get('budget_violation',False) for e in events))])
for i,label in enumerate(['Probe success','Reply input tokens average / max','Generation input / output','Extraction input / output','Median / P95 latency, seconds','Assistant cost','Degraded extraction calls','Context violations']): rows.append(f'| {label} | {cols[0][i]} | {cols[1][i]} |')
rows+=['','Combined judge cost is $0.03061050: $0.01482900 for Stage A, $0.00788475 for the prior baseline and $0.00789675 for the prior proposed run. Stage A estimated cost including judging is $0.09486315. P95 uses the nearest-rank method on 24 replies per system.','', 'Stage A: both systems passed all five probes; no account contamination or cross-user leakage was recorded (0/1 each), knowledge correction passed 1/1, and abstention passed 2/2. Unsupported claims were absent in 4/4 assessed probes per system; holdout unsupported-claim detail was unassessed. No fatal execution failure occurred. Five proposed extraction calls degraded on the holdout.','', 'The holdout did not establish context pressure: proposed full-history preflight at the probe was 7,677 tokens, and the selected history included the original source. Baseline answered correctly at 7,890 tokens. The instrumented proposed retrieval-recall metric is 0/1 because it compares an annotated sentence with complete source-message strings using exact equality. The expected sentence occurs inside the first retrieved source; this is a measurement mismatch, not evidence that the sentence was missing. The prior development pressure run has separately annotated recall 1/1; its 10,685-token full history did require retrieval mode.','', 'The prior baseline’s missing-preference answer was an incorrect answer, while extraction failures were handled degradations. The holdout’s judge returned null for unsupported-claim detail, not a clean assessment. The aggregate is a small synthetic sample and is not a general performance estimate.','']
out=root/'docs/comparative-stage-a.md'; out.write_text('\n'.join(rows)); print(out)
