"""Offline, assumption-based cost planning; never contacts a provider."""
from decimal import Decimal
from pathlib import Path
import json

from evaluation.estimate import estimate
from evaluation.scenarios import load_scenario


def scenario_plan(path):
    scenario = load_scenario(path)
    turns = [e for e in scenario['events'] if e['type'] in ('msg', 'probe')]
    probes = sum(e['type'] == 'probe' for e in turns)
    # Rough English text approximation, plus fixed prompt/schema and output allowances.
    # This is not a tokenizer, provider usage prediction, or a safety bound.
    histories = {}
    typical_input = 0
    for event in turns:
        previous = histories.get(event['user'], 0)
        current = (len(event['text']) + 3) // 4
        history = min(7000, previous)
        typical_input += 2 * (600 + current + history)  # baseline and proposed replies
        typical_input += 1000 + current + min(previous, 3000)  # extraction
        if event['type'] == 'probe':
            typical_input += 2 * (500 + current + history + 256)  # two judges and answers
        histories[event['user']] = previous + current + 256  # own assistant response
    normal_models = 3 * len(turns) + 2 * probes
    typical_output = normal_models * 256  # includes hypothetical reasoning tokens
    typical = (Decimal(typical_input) * Decimal('.75') + Decimal(typical_output) * Decimal('4.5')) / 1000000
    bound = estimate([scenario], ['baseline', 'proposed'], input_rate='.75', cached_input_rate='.075',
                     output_rate='4.5', count_cost='0', max_input=12000, max_output=512, max_retries=0)
    return {'scenario': scenario['name'], 'sha256': scenario['sha256'], 'turns': len(turns), 'probes': probes,
            'baseline_generation': len(turns), 'proposed_generation': len(turns),
            'proposed_extraction_normal': len(turns), 'proposed_extraction_max': 2 * len(turns),
            'judge_max': 2 * probes, 'typical_assumed_input': typical_input,
            'typical_assumed_output': typical_output, 'expected_usd': str(typical),
            'maximum_usd': bound['estimated_maximum'], 'max_model_attempts': bound['max_model_attempts'],
            'max_count_attempts': bound['max_count_attempts']}


def main():
    plans = [scenario_plan(p) for p in sorted(Path('scenarios/custom').glob('*.jsonl'))]
    print(json.dumps({'assumptions': {'model': 'gpt-5.4-mini', 'input_usd_per_million': '0.75',
        'cached_usd_per_million': '0.075', 'output_usd_per_million': '4.50',
        'openai_count_usd': '0', 'max_input': 12000, 'input_margin': 1024,
        'max_output': 512, 'max_retries': 0}, 'scenarios': plans,
        'expected_total_usd': str(sum(Decimal(p['expected_usd']) for p in plans)),
        'maximum_total_usd': str(sum(Decimal(p['maximum_usd']) for p in plans))}, indent=2))


if __name__ == '__main__':
    main()
