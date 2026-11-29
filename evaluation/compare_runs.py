"""Compare a frozen 13.6 baseline with a separate compatible proposed run."""
import argparse
import json
from pathlib import Path
from evaluation.compatibility import baseline_fingerprint
from pilot.version import source_fingerprint

KEYS = ('model','api_key_env','max_output_tokens','helper_max_output_tokens','reasoning_effort',
        'max_retries','max_input_tokens','input_margin','purpose_input_limits','pricing','judge_rubric_version')


def compare(baseline_dir, proposed_dir, output):
    baseline_dir, proposed_dir, output = map(lambda x: Path(x).resolve(), (baseline_dir, proposed_dir, output))
    if baseline_dir == proposed_dir or any(output.is_relative_to(d) for d in (baseline_dir, proposed_dir)):
        raise ValueError('Comparison output must be separate from both preserved runs')
    bm = json.loads((baseline_dir/'manifest.json').read_text()); pm = json.loads((proposed_dir/'manifest.json').read_text())
    br = json.loads((baseline_dir/'results.json').read_text()); pr = json.loads((proposed_dir/'results.json').read_text())
    ref = json.loads((Path(__file__).parent/'baseline_136_fingerprint.json').read_text())
    if bm['mode'] != 'live' or pm['mode'] != 'live' or br['mode'] != 'live' or pr['mode'] != 'live':
        raise ValueError('Only live artifacts may be compared')
    if bm['source_sha256'] != ref['source_sha256'] or pm.get('baseline_compatibility') != ref['files'] or baseline_fingerprint() != ref['files']:
        raise ValueError('Baseline dependencies do not match the verified 13.6 image')
    if pm['source_sha256'] != source_fingerprint():
        raise ValueError('Proposed source does not match the current comparison implementation')
    if bm['scenarios'] != pm['scenarios'] or bm['scenarios'] != br['scenarios'] or pm['scenarios'] != pr['scenarios']:
        raise ValueError('Scenario hashes differ')
    if any(bm.get(k) != pm.get(k) for k in KEYS):
        raise ValueError('Model, judge or spending settings differ')
    base = br['systems']['baseline']; proposed = pr['systems']['proposed']
    if pr['status'] != 'complete' or any(p.get('status') != 'completed' for p in base['probes'] + proposed['probes']):
        raise ValueError('Both systems must have completed their probes')
    if any(e['status'] not in ('ok','degraded') for e in base['events'] + proposed['events']):
        raise ValueError('Run contains incomplete or failed events')
    if [(e['event'],e['type']) for e in base['events']] != [(e['event'],e['type']) for e in proposed['events']]:
        raise ValueError('Scenario event sequences differ')
    if [(p['scenario'],p['event']) for p in base['probes']] != [(p['scenario'],p['event']) for p in proposed['probes']]:
        raise ValueError('Probe identities differ')
    result = {'note':'Separate independent live runs; original artifacts are unchanged.',
              'baseline_run':str(baseline_dir), 'proposed_run':str(proposed_dir),
              'baseline_source_sha256':bm['source_sha256'], 'proposed_source_sha256':pm['source_sha256'],
              'scenario':bm['scenarios'], 'judge_rubric_version':bm['judge_rubric_version'],
              'baseline':{'probes':base['probes'],'metrics':base['metrics'],'judge_metrics':br['judge_metrics']},
              'proposed':{'probes':proposed['probes'],'metrics':proposed['metrics'],'judge_metrics':pr['judge_metrics']}}
    with output.open('x') as stream: json.dump(result,stream,indent=2,ensure_ascii=False); stream.write('\n')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline_dir'); parser.add_argument('proposed_dir'); parser.add_argument('--output',required=True)
    args=parser.parse_args(); compare(args.baseline_dir,args.proposed_dir,args.output)
    print(f'Comparison saved to {args.output}')


if __name__ == '__main__': main()
