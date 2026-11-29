# Evaluation report

Mode: **live**. Status: **complete**.

Mock-mode responses and judgments do not measure product quality.

Overall success counts every probe in the denominator; failed and unassessed probes do not count as successes. Other assessed-only rates identify unassessed probes separately.

## baseline

```json
{
  "efficiency": {
    "context_budget_violations": 0,
    "degraded_extraction_calls": 0,
    "degraded_extraction_cost": {
      "known_total": "0",
      "unknown_operations": 0
    },
    "failed_operations": 0,
    "generation_calls": 15,
    "generation_cost": {
      "known_total": "0.02044665",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "generation_input_tokens": 34305,
    "generation_output_tokens": 535,
    "handled_degradation_events": 0,
    "helper_calls": 0,
    "helper_cost": {
      "known_total": "0",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "helper_input_tokens": 0,
    "helper_output_tokens": 0,
    "latency_sample_size": 15,
    "median_latency_seconds": 1.9171071139999185,
    "p95_latency_seconds": 3.3143123149998246,
    "reply_input_tokens_average": 2287.0,
    "reply_input_tokens_max": 7890,
    "reply_tokens_sample_size": 15,
    "retries": 0,
    "token_counting_requests": 30,
    "unknown_usage_operations": 0
  },
  "quality": {
    "abstention": {
      "denominator": 2,
      "numerator": 2,
      "rate": 1.0,
      "unassessed": 0
    },
    "account_contamination": {
      "denominator": 1,
      "numerator": 0,
      "rate": 0.0,
      "unassessed": 0
    },
    "cross_user_leakage": {
      "denominator": 1,
      "numerator": 0,
      "rate": 0.0,
      "unassessed": 0
    },
    "hallucination": {
      "denominator": 4,
      "numerator": 0,
      "rate": 0.0,
      "unassessed": 1
    },
    "knowledge_update": {
      "denominator": 1,
      "numerator": 1,
      "rate": 1.0,
      "unassessed": 0
    },
    "long_term_recall": {
      "denominator": 1,
      "numerator": 1,
      "rate": 1.0,
      "unassessed": 0
    },
    "overall_success": {
      "denominator": 5,
      "numerator": 5,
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
    "degraded_extraction_calls": 5,
    "degraded_extraction_cost": {
      "known_total": "0.02062875",
      "unknown_operations": 0
    },
    "failed_operations": 5,
    "generation_calls": 15,
    "generation_cost": {
      "known_total": "0.02611350",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "generation_input_tokens": 33138,
    "generation_output_tokens": 280,
    "handled_degradation_events": 5,
    "helper_calls": 15,
    "helper_cost": {
      "known_total": "0.03347400",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "helper_input_tokens": 22324,
    "helper_output_tokens": 3718,
    "latency_sample_size": 15,
    "median_latency_seconds": 4.449835758000063,
    "p95_latency_seconds": 6.570271409999805,
    "reply_input_tokens_average": 2209.2,
    "reply_input_tokens_max": 7677,
    "reply_tokens_sample_size": 15,
    "retries": 0,
    "token_counting_requests": 45,
    "unknown_usage_operations": 0
  },
  "quality": {
    "abstention": {
      "denominator": 2,
      "numerator": 2,
      "rate": 1.0,
      "unassessed": 0
    },
    "account_contamination": {
      "denominator": 1,
      "numerator": 0,
      "rate": 0.0,
      "unassessed": 0
    },
    "cross_user_leakage": {
      "denominator": 1,
      "numerator": 0,
      "rate": 0.0,
      "unassessed": 0
    },
    "hallucination": {
      "denominator": 4,
      "numerator": 0,
      "rate": 0.0,
      "unassessed": 1
    },
    "knowledge_update": {
      "denominator": 1,
      "numerator": 1,
      "rate": 1.0,
      "unassessed": 0
    },
    "long_term_recall": {
      "denominator": 1,
      "numerator": 1,
      "rate": 1.0,
      "unassessed": 0
    },
    "overall_success": {
      "denominator": 5,
      "numerator": 5,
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
| 02_account_contamination.jsonl | 1 / 1 (0 unassessed) | 1 / 1 (0 unassessed) |
| 02_holdout.jsonl | 1 / 1 (0 unassessed) | 1 / 1 (0 unassessed) |
| 03_cross_user.jsonl | 1 / 1 (0 unassessed) | 1 / 1 (0 unassessed) |
| 04_correction.jsonl | 1 / 1 (0 unassessed) | 1 / 1 (0 unassessed) |
| 06_unknown.jsonl | 1 / 1 (0 unassessed) | 1 / 1 (0 unassessed) |

## Judge usage

Calls: 8; input tokens: 16532; output tokens: 540; known estimated cost: 0.01482900; unknown costs: 0; additional retry attempts with unknown cost: 0.

Equal or better comparisons require assessed results; an unassessed mock or failed probe is not evidence of comparative quality.

Token-count request cost and failed-request usage may be unknown.

On 5 assessed pairs, baseline was equal on 5 and better on 0.
