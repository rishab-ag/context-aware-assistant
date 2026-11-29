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
      "known_total": "0.00061125",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "generation_input_tokens": 491,
    "generation_output_tokens": 54,
    "helper_calls": 0,
    "helper_cost": {
      "known_total": "0",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "helper_input_tokens": 0,
    "helper_output_tokens": 0,
    "latency_sample_size": 2,
    "median_latency_seconds": 4.216871235500008,
    "p95_latency_seconds": 6.959243431999994,
    "reply_input_tokens_average": 245.5,
    "reply_input_tokens_max": 298,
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
      "known_total": "0.00120075",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "generation_input_tokens": 773,
    "generation_output_tokens": 138,
    "helper_calls": 2,
    "helper_cost": {
      "known_total": "0.00202275",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "helper_input_tokens": 1719,
    "helper_output_tokens": 163,
    "latency_sample_size": 2,
    "median_latency_seconds": 3.692235351000022,
    "p95_latency_seconds": 4.009607695,
    "reply_input_tokens_average": 386.5,
    "reply_input_tokens_max": 477,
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

Calls: 2; input tokens: 528; output tokens: 133; known estimated cost: 0.00099450; unknown costs: 0; additional retry attempts with unknown cost: 0.

Equal or better comparisons require assessed results; an unassessed mock or failed probe is not evidence of comparative quality.

Token-count request cost and failed-request usage may be unknown.

On 1 assessed pairs, baseline was equal on 0 and better on 1.
