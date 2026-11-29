# Evaluation report

Mode: **live**. Status: **complete**.

Mock-mode responses and judgments do not measure product quality.

Overall success counts every probe in the denominator; failed and unassessed probes do not count as successes. Other assessed-only rates identify unassessed probes separately.

## baseline

```json
{
  "efficiency": {
    "context_budget_violations": 0,
    "failed_operations": 0,
    "generation_calls": 19,
    "generation_cost": {
      "known_total": "0.01141125",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "generation_input_tokens": 10157,
    "generation_output_tokens": 843,
    "helper_calls": 0,
    "helper_cost": {
      "known_total": "0",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "helper_input_tokens": 0,
    "helper_output_tokens": 0,
    "latency_sample_size": 19,
    "median_latency_seconds": 2.0353578900000002,
    "p95_latency_seconds": 4.6421789209999815,
    "reply_input_tokens_average": 534.578947368421,
    "reply_input_tokens_max": 1206,
    "reply_tokens_sample_size": 19,
    "retries": 0,
    "token_counting_requests": 38,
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
      "denominator": 1,
      "numerator": 0,
      "rate": 0.0,
      "unassessed": 0
    },
    "cross_user_leakage": {
      "denominator": 0,
      "numerator": 0,
      "rate": null,
      "unassessed": 0
    },
    "hallucination": {
      "denominator": 4,
      "numerator": 1,
      "rate": 0.25,
      "unassessed": 1
    },
    "knowledge_update": {
      "denominator": 0,
      "numerator": 0,
      "rate": null,
      "unassessed": 0
    },
    "long_term_recall": {
      "denominator": 2,
      "numerator": 1,
      "rate": 0.5,
      "unassessed": 0
    },
    "overall_success": {
      "denominator": 5,
      "numerator": 4,
      "rate": 0.8,
      "unassessed": 0
    },
    "persistence": {
      "denominator": 2,
      "numerator": 2,
      "rate": 1.0,
      "unassessed": 0
    },
    "retrieval_recall_at_k": {
      "denominator": 0,
      "numerator": 0,
      "rate": null,
      "unassessed": 1
    }
  }
}
```

## proposed

```json
{
  "efficiency": {
    "context_budget_violations": 0,
    "failed_operations": 0,
    "generation_calls": 19,
    "generation_cost": {
      "known_total": "0.01665675",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "generation_input_tokens": 13365,
    "generation_output_tokens": 1474,
    "helper_calls": 19,
    "helper_cost": {
      "known_total": "0.02620425",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "helper_input_tokens": 22525,
    "helper_output_tokens": 2069,
    "latency_sample_size": 19,
    "median_latency_seconds": 3.6855471600000556,
    "p95_latency_seconds": 5.196488563000003,
    "reply_input_tokens_average": 703.421052631579,
    "reply_input_tokens_max": 1841,
    "reply_tokens_sample_size": 19,
    "retries": 0,
    "token_counting_requests": 57,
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
      "denominator": 1,
      "numerator": 0,
      "rate": 0.0,
      "unassessed": 0
    },
    "cross_user_leakage": {
      "denominator": 0,
      "numerator": 0,
      "rate": null,
      "unassessed": 0
    },
    "hallucination": {
      "denominator": 5,
      "numerator": 3,
      "rate": 0.6,
      "unassessed": 0
    },
    "knowledge_update": {
      "denominator": 0,
      "numerator": 0,
      "rate": null,
      "unassessed": 0
    },
    "long_term_recall": {
      "denominator": 2,
      "numerator": 0,
      "rate": 0.0,
      "unassessed": 0
    },
    "overall_success": {
      "denominator": 5,
      "numerator": 2,
      "rate": 0.4,
      "unassessed": 0
    },
    "persistence": {
      "denominator": 2,
      "numerator": 0,
      "rate": 0.0,
      "unassessed": 0
    },
    "retrieval_recall_at_k": {
      "denominator": 1,
      "numerator": 0,
      "rate": 0.0,
      "unassessed": 0
    }
  }
}
```

## Per-scenario comparison

| Scenario | Baseline passed / total | Proposed passed / total |
| --- | --- | --- |
| 01_long_term_preference.jsonl | 1 / 1 (0 unassessed) | 0 / 1 (0 unassessed) |
| 02_account_contamination.jsonl | 1 / 1 (0 unassessed) | 1 / 1 (0 unassessed) |
| 05_abandoned_restart.jsonl | 1 / 1 (0 unassessed) | 0 / 1 (0 unassessed) |
| 09_paraphrase_weakness.jsonl | 0 / 1 (0 unassessed) | 0 / 1 (0 unassessed) |
| 11_short_baseline.jsonl | 1 / 1 (0 unassessed) | 1 / 1 (0 unassessed) |

## Judge usage

Calls: 10; input tokens: 3209; output tokens: 868; known estimated cost: 0.00631275; unknown costs: 0; additional retry attempts with unknown cost: 0.

Equal or better comparisons require assessed results; an unassessed mock or failed probe is not evidence of comparative quality.

Token-count request cost and failed-request usage may be unknown.

On 5 assessed pairs, baseline was equal on 3 and better on 2.
