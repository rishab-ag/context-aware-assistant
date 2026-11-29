# Evaluation report

Mode: **live**. Status: **failed**.

Mock-mode responses and judgments do not measure product quality.

Overall success counts every probe in the denominator; failed and unassessed probes do not count as successes. Other assessed-only rates identify unassessed probes separately.

## baseline

```json
{
  "efficiency": {
    "context_budget_violations": 0,
    "failed_operations": 0,
    "generation_calls": 9,
    "generation_cost": {
      "known_total": "0.02858175",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "generation_input_tokens": 46113,
    "generation_output_tokens": 298,
    "helper_calls": 0,
    "helper_cost": {
      "known_total": "0",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "helper_input_tokens": 0,
    "helper_output_tokens": 0,
    "latency_sample_size": 9,
    "median_latency_seconds": 3.2588611729999997,
    "p95_latency_seconds": 7.295452096000002,
    "reply_input_tokens_average": 5123.666666666667,
    "reply_input_tokens_max": 7566,
    "reply_tokens_sample_size": 9,
    "retries": 0,
    "token_counting_requests": 32,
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
      "numerator": 0,
      "rate": 0.0,
      "unassessed": 0
    },
    "overall_success": {
      "denominator": 1,
      "numerator": 0,
      "rate": 0.0,
      "unassessed": 0
    },
    "persistence": {
      "denominator": 0,
      "numerator": 0,
      "rate": null,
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
    "failed_operations": 1,
    "generation_calls": 1,
    "generation_cost": {
      "known_total": "0.0002685",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "generation_input_tokens": 220,
    "generation_output_tokens": 23,
    "helper_calls": 2,
    "helper_cost": {
      "known_total": "0.0062355",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "helper_input_tokens": 3424,
    "helper_output_tokens": 815,
    "latency_sample_size": 2,
    "median_latency_seconds": 6.046261161499999,
    "p95_latency_seconds": 6.503315190000002,
    "reply_input_tokens_average": 220.0,
    "reply_input_tokens_max": 220,
    "reply_tokens_sample_size": 1,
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
      "denominator": 0,
      "numerator": 0,
      "rate": null,
      "unassessed": 1
    },
    "knowledge_update": {
      "denominator": 0,
      "numerator": 0,
      "rate": null,
      "unassessed": 0
    },
    "long_term_recall": {
      "denominator": 1,
      "numerator": 0,
      "rate": 0.0,
      "unassessed": 1
    },
    "overall_success": {
      "denominator": 1,
      "numerator": 0,
      "rate": 0.0,
      "unassessed": 1
    },
    "persistence": {
      "denominator": 0,
      "numerator": 0,
      "rate": null,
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

## Per-scenario comparison

| Scenario | Baseline passed / total | Proposed passed / total |
| --- | --- | --- |
| 03_development_revised.jsonl | 0 / 1 (0 unassessed) | 0 / 1 (1 unassessed) |

## Judge usage

Calls: 1; input tokens: 10027; output tokens: 81; known estimated cost: 0.00788475; unknown costs: 0; additional retry attempts with unknown cost: 0.

Equal or better comparisons require assessed results; an unassessed mock or failed probe is not evidence of comparative quality.

Token-count request cost and failed-request usage may be unknown.
