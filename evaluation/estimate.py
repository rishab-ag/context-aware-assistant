"""Conservative scenario-wide cost bound given caller-supplied pricing limits."""
import math
from decimal import Decimal
from evaluation.budget import amount, BudgetError


def estimate(scenarios, systems, *, input_rate, output_rate, count_cost, cached_input_rate=None, max_input, max_output, max_retries, purpose_limits=None, helper_max_output=None):
    inp, out, count = amount(input_rate), amount(output_rate), amount(count_cost)
    if cached_input_rate is not None:
        inp = max(inp, amount(cached_input_rate))
    if type(max_input) is not int or max_input <= 0 or type(max_output) is not int or max_output <= 0 or type(max_retries) is not int or not 0 <= max_retries <= 5:
        raise BudgetError('Invalid token or retry bounds')
    turn_count = sum(e['type'] in ('msg','probe') for s in scenarios for e in s['events'])
    probes = sum(e['type'] == 'probe' for s in scenarios for e in s['events'])
    if helper_max_output is None:
        helper_max_output = max_output
    if type(helper_max_output) is not int or helper_max_output < 1:
        raise BudgetError('Invalid helper output bound')
    limits = dict(purpose_limits or {})
    if any(type(v) is not int or v < 1 or v > max_input for v in limits.values()):
        raise BudgetError('Invalid purpose input bound')
    counts = models = 0
    purposes = {'generation': 0, 'extraction': 0, 'evaluation': 0}
    for system in systems:
        for s in scenarios:
            prior = 0
            for e in s['events']:
                if e['type'] not in ('msg','probe'): continue
                if system == 'proposed':
                    counts += 8  # two helpers, full-history check, four builder counts, generation preflight
                    models += 3  # two helpers and response
                    purposes['generation'] += 1; purposes['extraction'] += 2
                else:
                    counts += 3 + math.ceil(math.log2(2 * prior + 2))
                    models += 1; purposes['generation'] += 1
                if e['type'] == 'probe': counts += 1; models += 1; purposes['evaluation'] += 1
                prior += 1
    attempts = max_retries + 1
    counts *= attempts; models *= attempts
    breakdown = {purpose: {'attempts': n * attempts, 'max_input': limits.get(purpose, max_input), 'max_output': max_output if purpose == 'generation' else helper_max_output,
                           'maximum': str(n * attempts * (limits.get(purpose, max_input) * inp + (max_output if purpose == 'generation' else helper_max_output) * out) / Decimal(1000000))}
                 for purpose, n in purposes.items()}
    total = counts * count + sum(Decimal(item['maximum']) for item in breakdown.values())
    return {'turns_per_system': turn_count, 'probes_per_system': probes, 'max_count_attempts': counts,
            'max_model_attempts': models, 'purpose_bounds': breakdown, 'estimated_maximum': str(total), 'currency': 'configured currency'}
