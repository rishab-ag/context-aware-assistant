"""Reproducible metrics with explicit denominators and unassessed counts."""
import math
import statistics
from decimal import Decimal


def ratio(n, d, unassessed=0):
    return {'numerator': n, 'denominator': d, 'rate': n / d if d else None, 'unassessed': unassessed}


def summarize(probes, operations, latencies, events=()):
    def quality(items):
        return ratio(sum(p.get('passed') is True for p in items), len(items), sum(p.get('passed') is None for p in items))
    q = {'overall_success': quality(probes)}
    for tag in ('long_term_recall', 'knowledge_update', 'abstention', 'persistence'):
        q[tag] = quality([p for p in probes if tag in p.get('tags', [])])
    for metric, tag in [('account_contamination', 'account_contamination'), ('cross_user_leakage', 'cross_user_leakage')]:
        selected = [p for p in probes if tag in p.get('tags', [])]
        assessed = [p for p in selected if p.get('prohibited_occurred') is not None]
        q[metric] = ratio(sum(p['prohibited_occurred'] is True for p in assessed), len(assessed), len(selected) - len(assessed))
    assessed = [p for p in probes if p.get('unsupported_claims') is not None]
    q['hallucination'] = ratio(sum(bool(p['unsupported_claims']) for p in assessed), len(assessed), len(probes) - len(assessed))
    # Optional retrieval instrumentation may attach observed source IDs; unavailable is never scored as zero.
    annotated = [p for p in probes if p.get('expected_evidence') and p.get('retrieved_evidence') is not None]
    q['retrieval_recall_at_k'] = ratio(sum(len(set(p['expected_evidence']) & set(p['retrieved_evidence'])) for p in annotated), sum(len(set(p['expected_evidence'])) for p in annotated), sum(bool(p.get('expected_evidence')) and p.get('retrieved_evidence') is None for p in probes))
    calls = [e['input_tokens'] for e in events if type(e.get('input_tokens')) is int]
    timings = sorted(latencies)
    def costs(purpose):
        subset = [o for o in operations if o['purpose'] in purpose]
        vals = [o['estimated_cost'] for o in subset]
        return {'known_total': str(sum((Decimal(v) for v in vals if v is not None), Decimal(0))), 'unknown_operations': sum(v is None for v in vals), 'unknown_retry_attempts': sum(o['retries'] for o in subset)}
    degraded = [o for o in operations if o['purpose'] == 'extraction' and not o['success'] and o.get('incomplete_reason') == 'max_output_tokens']
    degraded_cost = {'known_total': str(sum((Decimal(o['estimated_cost']) for o in degraded if o['estimated_cost'] is not None), Decimal(0))), 'unknown_operations': sum(o['estimated_cost'] is None for o in degraded)}
    e = {'degraded_extraction_cost': degraded_cost, 'reply_input_tokens_average': sum(calls) / len(calls) if calls else None, 'reply_input_tokens_max': max(calls) if calls else None,
         'reply_tokens_sample_size': len(calls), 'generation_input_tokens': sum(o['input_tokens'] or 0 for o in operations if o['purpose'] == 'generation'),
         'generation_output_tokens': sum(o['output_tokens'] or 0 for o in operations if o['purpose'] == 'generation'),
         'helper_input_tokens': sum(o['input_tokens'] or 0 for o in operations if o['purpose'] in ('extraction', 'query_analysis')),
         'helper_output_tokens': sum(o['output_tokens'] or 0 for o in operations if o['purpose'] in ('extraction', 'query_analysis')),
         'unknown_usage_operations': sum((o['input_tokens'] is None or o['output_tokens'] is None) for o in operations if o['purpose'] != 'token_counting'),
         'generation_calls': sum(o['purpose'] == 'generation' for o in operations), 'helper_calls': sum(o['purpose'] in ('extraction', 'query_analysis') for o in operations),
         'token_counting_requests': sum(1 + o['retries'] for o in operations if o['purpose'] == 'token_counting'),
         'degraded_extraction_calls': sum(o['purpose'] == 'extraction' and not o['success'] and o.get('incomplete_reason') == 'max_output_tokens' for o in operations),
         'handled_degradation_events': sum(bool(e.get('degraded_extractions')) for e in events),
         'failed_operations': sum(not o['success'] for o in operations), 'retries': sum(o['retries'] for o in operations),
         'generation_cost': costs({'generation'}), 'helper_cost': costs({'extraction', 'query_analysis'}),
         'median_latency_seconds': statistics.median(timings) if timings else None,
         'p95_latency_seconds': timings[math.ceil(.95 * len(timings)) - 1] if timings else None,
         'latency_sample_size': len(timings), 'context_budget_violations': sum(e.get('budget_violation', False) or e.get('error') in ('TokenBudgetError', 'MandatoryContextTooLarge') for e in events)}
    return {'quality': q, 'efficiency': e}
