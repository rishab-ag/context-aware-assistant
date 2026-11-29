# Evaluation report

Mode: **live**. Status: **complete**.

Mock-mode responses and judgments do not measure product quality.

Overall success counts every probe in the denominator; failed and unassessed probes do not count as successes. Other assessed-only rates identify unassessed probes separately.

## proposed

```json
{
  "efficiency": {
    "context_budget_violations": 0,
    "degraded_extraction_calls": 7,
    "degraded_extraction_cost": {
      "known_total": "0.03094050",
      "unknown_operations": 0
    },
    "failed_operations": 7,
    "generation_calls": 9,
    "generation_cost": {
      "known_total": "0.02516850",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "generation_input_tokens": 31626,
    "generation_output_tokens": 322,
    "handled_degradation_events": 7,
    "helper_calls": 9,
    "helper_cost": {
      "known_total": "0.03403500",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "helper_input_tokens": 21794,
    "helper_output_tokens": 3931,
    "latency_sample_size": 9,
    "median_latency_seconds": 7.801632358999996,
    "p95_latency_seconds": 10.775532491999911,
    "reply_input_tokens_average": 3514.0,
    "reply_input_tokens_max": 7475,
    "reply_tokens_sample_size": 9,
    "retries": 0,
    "token_counting_requests": 30,
    "unknown_usage_operations": 0
  },
  "quality": {
    "abstention": {
      "denominator": 0,
      "numerator": 0,
      "rate": null,
      "unassessed": 0
    },
    "account_contamination": {
      "denominator": 0,
      "numerator": 0,
      "rate": null,
      "unassessed": 0
    },
    "cross_user_leakage": {
      "denominator": 0,
      "numerator": 0,
      "rate": null,
      "unassessed": 0
    },
    "hallucination": {
      "denominator": 1,
      "numerator": 0,
      "rate": 0.0,
      "unassessed": 0
    },
    "knowledge_update": {
      "denominator": 0,
      "numerator": 0,
      "rate": null,
      "unassessed": 0
    },
    "long_term_recall": {
      "denominator": 1,
      "numerator": 1,
      "rate": 1.0,
      "unassessed": 0
    },
    "overall_success": {
      "denominator": 1,
      "numerator": 1,
      "rate": 1.0,
      "unassessed": 0
    },
    "persistence": {
      "denominator": 0,
      "numerator": 0,
      "rate": null,
      "unassessed": 0
    },
    "retrieval_recall_at_k": {
      "denominator": 1,
      "numerator": 1,
      "rate": 1.0,
      "unassessed": 0
    }
  }
}
```

## Per-scenario comparison

| Scenario | Baseline passed / total | Proposed passed / total |
| --- | --- | --- |
| 03_development_revised.jsonl | not run | 1 / 1 (0 unassessed) |

## Judge usage

Calls: 1; input tokens: 10025; output tokens: 84; known estimated cost: 0.00789675; unknown costs: 0; additional retry attempts with unknown cost: 0.

Equal or better comparisons require assessed results; an unassessed mock or failed probe is not evidence of comparative quality.

Token-count request cost and failed-request usage may be unknown.
