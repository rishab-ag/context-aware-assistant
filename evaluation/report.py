"""Generate reports solely from saved results; no provider access."""
import csv
import json
from pathlib import Path
from evaluation.metrics import summarize


def generate(path):
    path = Path(path)
    result = json.loads(path.read_text())
    root = path.parent
    paired = {}
    lines = ['# Evaluation report', '', f"Mode: **{result['mode']}**. Status: **{result['status']}**.", '',
             'Mock-mode responses and judgments do not measure product quality.', '',
             'Overall success counts every probe in the denominator; failed and unassessed probes do not count as successes. Other assessed-only rates identify unassessed probes separately.', '']
    for name, data in sorted(result['systems'].items()):
        metrics = summarize(data['probes'], data['operations'], data['latencies'], data.get('events', []))
        lines += [f'## {name}', '', '```json', json.dumps(metrics, indent=2, sort_keys=True), '```', '']
        for p in data['probes']:
            key = (p['scenario'], p['event'])
            row = paired.setdefault(key, {'scenario': key[0], 'event': key[1]})
            row.update({f'{name}_status': p['status'], f'{name}_passed': p.get('passed'), f'{name}_input_tokens': p.get('input_tokens')})
    lines += ['## Per-scenario comparison', '', '| Scenario | Baseline passed / total | Proposed passed / total |', '| --- | --- | --- |']
    scenarios = sorted({p['scenario'] for data in result['systems'].values() for p in data['probes']})
    for scenario in scenarios:
        cells = []
        for system in ('baseline', 'proposed'):
            probes = [p for p in result['systems'].get(system, {}).get('probes', []) if p['scenario'] == scenario]
            cells.append(f"{sum(p.get('passed') is True for p in probes)} / {len(probes)} ({sum(p.get('passed') is None for p in probes)} unassessed)" if probes else 'not run')
        lines.append(f"| {scenario} | {cells[0]} | {cells[1]} |")
    judge = result.get('judge_operations', [])
    from decimal import Decimal
    judged = [o for o in judge if o['purpose'] == 'evaluation']
    judge_cost = sum((Decimal(o['estimated_cost']) for o in judged if o['estimated_cost'] is not None), Decimal(0))
    lines += ['', '## Judge usage', '', f"Calls: {len(judged)}; input tokens: {sum(o['input_tokens'] or 0 for o in judged)}; output tokens: {sum(o['output_tokens'] or 0 for o in judged)}; known estimated cost: {judge_cost}; unknown costs: {sum(o['estimated_cost'] is None for o in judged)}; additional retry attempts with unknown cost: {sum(o['retries'] for o in judged)}.", '', 'Equal or better comparisons require assessed results; an unassessed mock or failed probe is not evidence of comparative quality.', '', 'Token-count request cost and failed-request usage may be unknown.', '']
    comparisons = []
    for row in paired.values():
        if row.get('baseline_passed') is not None and row.get('proposed_passed') is not None:
            comparisons.append(row)
    if comparisons:
        equal = sum(r['baseline_passed'] == r['proposed_passed'] for r in comparisons)
        better = sum(r['baseline_passed'] is True and r['proposed_passed'] is False for r in comparisons)
        lines += [f'On {len(comparisons)} assessed pairs, baseline was equal on {equal} and better on {better}.', '']
    (root / 'report.md').write_text('\n'.join(lines))
    with (root / 'results.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['scenario', 'event', 'baseline_status', 'baseline_passed', 'baseline_input_tokens', 'proposed_status', 'proposed_passed', 'proposed_input_tokens'])
        writer.writeheader(); writer.writerows(paired[k] for k in sorted(paired))
