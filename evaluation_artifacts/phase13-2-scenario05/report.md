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
    "generation_calls": 2,
    "generation_cost": {
      "known_total": "0.00061350",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "generation_input_tokens": 488,
    "generation_output_tokens": 55,
    "helper_calls": 0,
    "helper_cost": {
      "known_total": "0",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "helper_input_tokens": 0,
    "helper_output_tokens": 0,
    "latency_sample_size": 2,
    "median_latency_seconds": 3.457009346500058,
    "p95_latency_seconds": 3.610899432999986,
    "reply_input_tokens_average": 244.0,
    "reply_input_tokens_max": 295,
    "reply_tokens_sample_size": 2,
    "retries": 0,
    "token_counting_requests": 4,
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
      "denominator": 0,
      "numerator": 0,
      "rate": null,
      "unassessed": 0
    },
    "overall_success": {
      "denominator": 1,
      "numerator": 1,
      "rate": 1.0,
      "unassessed": 0
    },
    "persistence": {
      "denominator": 1,
      "numerator": 1,
      "rate": 1.0,
      "unassessed": 0
    },
    "retrieval_recall_at_k": {
      "denominator": 0,
      "numerator": 0,
      "rate": null,
      "unassessed": 0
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
    "generation_calls": 2,
    "generation_cost": {
      "known_total": "0.00113175",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "generation_input_tokens": 633,
    "generation_output_tokens": 146,
    "helper_calls": 2,
    "helper_cost": {
      "known_total": "0.002196",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "helper_input_tokens": 1926,
    "helper_output_tokens": 167,
    "latency_sample_size": 2,
    "median_latency_seconds": 4.180976774999976,
    "p95_latency_seconds": 5.001622890999897,
    "reply_input_tokens_average": 316.5,
    "reply_input_tokens_max": 317,
    "reply_tokens_sample_size": 2,
    "retries": 0,
    "token_counting_requests": 6,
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
      "numerator": 1,
      "rate": 1.0,
      "unassessed": 0
    },
    "knowledge_update": {
      "denominator": 0,
      "numerator": 0,
      "rate": null,
      "unassessed": 0
    },
    "long_term_recall": {
      "denominator": 0,
      "numerator": 0,
      "rate": null,
      "unassessed": 0
    },
    "overall_success": {
      "denominator": 1,
      "numerator": 0,
      "rate": 0.0,
      "unassessed": 0
    },
    "persistence": {
      "denominator": 1,
      "numerator": 0,
      "rate": 0.0,
      "unassessed": 0
    },
    "retrieval_recall_at_k": {
      "denominator": 0,
      "numerator": 0,
      "rate": null,
      "unassessed": 0
    }
  }
}
```

## Per-scenario comparison

| Scenario | Baseline passed / total | Proposed passed / total |
| --- | --- | --- |
| 05_abandoned_restart.jsonl | 1 / 1 (0 unassessed) | 0 / 1 (0 unassessed) |

## Judge usage

Calls: 2; input tokens: 533; output tokens: 177; known estimated cost: 0.00119625; unknown costs: 0; additional retry attempts with unknown cost: 0.

Equal or better comparisons require assessed results; an unassessed mock or failed probe is not evidence of comparative quality.

Token-count request cost and failed-request usage may be unknown.

On 1 assessed pairs, baseline was equal on 0 and better on 1.
