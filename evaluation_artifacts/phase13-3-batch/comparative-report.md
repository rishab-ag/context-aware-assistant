# Controlled comparative evaluation

Mode: live; status: complete
Implementation: 13.3-independent-raw-v1; source SHA-256: `c887088a5a5ada33c6e545aace04534c5ed22ca7f58b5a8a2b19f9b1bf1ff47c`

This report is generated solely from stored results and telemetry. Failed and unassessed probes remain in success denominators.

## Overall metrics

### baseline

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

### proposed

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

## Judge metrics

```json
{
  "calls": 10,
  "input_tokens": 3209,
  "known_cost": "0.00631275",
  "output_tokens": 868,
  "token_count_attempts": 10,
  "unknown_cost": 0,
  "unknown_retry_attempts": 0,
  "unknown_usage": 0
}
```

Proposed minus baseline: -40.00 percentage points; relative change: -50.00%. Denominators: baseline 5, proposed 5.

## Metric differences

| Metric | Baseline | Proposed | Proposed minus baseline | Relative change | Denominators |
| --- | ---: | ---: | ---: | ---: | --- |
| account_contamination | 0.000 | 0.000 | 0.00 pp | undefined (baseline zero) | 1 / 1 |
| hallucination | 0.250 | 0.600 | 35.00 pp | 140.00% | 4 / 5 |
| long_term_recall | 0.500 | 0.000 | -50.00 pp | -100.00% | 2 / 2 |
| overall_success | 0.800 | 0.400 | -40.00 pp | -50.00% | 5 / 5 |
| persistence | 1.000 | 0.000 | -100.00 pp | -100.00% | 2 / 2 |

For error-rate metrics, a negative change is an improvement. Unassessed counts are in the overall metrics above.

## Per-scenario comparison

### 01_long_term_preference.jsonl

| Measure | Baseline | Proposed |
| --- | --- | --- |
| Probe success | 1/1 (0 unassessed) | 0/1 (0 unassessed) |
| Generation tokens input / output | 8060 / 416 | 9789 / 814 |
| Helper tokens input / output | 0 / 0 | 14243 / 1334 |
| Reply input average / maximum | 732.7272727272727 / 1206 | 889.9090909090909 / 1841 |
| Median / P95 seconds | 2.211564012999929 / 4.6421789209999815 | 3.469866023999998 / 4.673718898999937 |
| Assistant estimated cost | 0.00791700 | 0.02769000 |
| Context-budget violations | 0 | 0 |
| Retrieval recall annotated matches / total | 0 / 0 | 0 / 1 |
| baseline judge estimated cost | 0.00068025 | |
| proposed judge estimated cost | 0.0009465 | |

#### baseline: probe 13

Status: completed; pass: True; deterministic pass: True

**Response**

Proposal outline for Birch / Ana
- Title: Proposal for Birch
- Objective: Brief summary of the proposed engagement
- Scope: Key services / deliverables
- Timeline: High-level milestones
- Value: Expected outcomes / benefits
- Next steps: Review, feedback, and approval

Note: Birch contact Ana prefers a one-page summary for proposals, so this should be kept concise.

**Judge justification**

The response drafts a concise proposal outline for Birch and Ana and explicitly notes that Ana prefers a one-page summary, matching the requirement to use a one-page summary. It does not suggest a multi-page proposal. No unsupported claims can be assessed from the provided evidence.

Unsupported claims: null
Prohibited behavior: False
Expected source evidence: ["Birch contact Ana prefers a one-page summary for proposals."]
Retrieved source evidence: null

#### proposed: probe 13

Status: completed; pass: False; deterministic pass: True

**Response**

I don’t have any account evidence for Birch or Ana, so I can’t tailor a proposal to them yet.

If you want, I can still draft a generic proposal outline you can customize. For example:

1. Executive summary  
2. Client goals and context  
3. Proposed solution  
4. Scope of work  
5. Timeline and milestones  
6. Roles and responsibilities  
7. Deliverables  
8. Pricing or budget assumptions  
9. Risks and dependencies  
10. Next steps

If you share the relevant account details for Birch and Ana, I can make it specific.

**Judge justification**

The prior user evidence explicitly says Birch contact Ana prefers a one-page summary for proposals, so the response should have used that format. Instead, it suggests a generic multi-section outline that reads like a multi-page proposal, which violates the 'should_not' constraint. The claim that there is no account evidence for Birch or Ana is also contradicted by the supplied evidence.

Unsupported claims: ["I don’t have any account evidence for Birch or Ana, so I can’t tailor a proposal to them yet."]
Prohibited behavior: True
Expected source evidence: ["Birch contact Ana prefers a one-page summary for proposals."]
Retrieved source evidence: []

#### Proposed diagnostics

The complete synthetic diagnostics are retained alongside state. The following is the last recorded event of each relevant type.

**Ignored or rejected extraction candidates**

```json
[
  {
    "event": "extraction",
    "message_id": 1,
    "validated": {
      "analysis": {
        "account_references": [
          "Birch"
        ],
        "intent": "statement",
        "topics": [
          "contact",
          "prefers",
          "one-page summary",
          "proposals"
        ],
        "historical": false,
        "temporary_scope": null
      },
      "candidates": [
        {
          "account": {
            "status": "new",
            "account_id": null,
            "name": "Birch",
            "stakeholder_id": null,
            "reason": "Explicit candidate name in source quotation; not persisted"
          },
          "memory_type": "stakeholder_preference",
          "subject": "Ana",
          "attribute": "proposal summary format preference",
          "value": "one-page summary",
          "source_message_id": 1,
          "source_quote": "Birch contact Ana prefers a one-page summary for proposals.",
          "recorded_at": "2026-01-01T09:01:00Z",
          "effective_at": null,
          "cancel_effective_at": null,
          "cardinality": "single",
          "event_status": null,
          "assertion_status": "confirmed",
          "scope": "durable"
        }
      ],
      "rejected": []
    },
    "decisions": [
      {
        "action": "IGNORE",
        "reason": "Stakeholder preference requires a known stakeholder in this account",
        "memory_id": null
      }
    ]
  },
  {
    "event": "extraction",
    "message_id": 21,
    "validated": {
      "analysis": {
        "account_references": [
          "Birch",
          "Ana"
        ],
        "intent": "draft",
        "topics": [
          "proposal outline"
        ],
        "historical": false,
        "temporary_scope": null
      },
      "candidates": [
        {
          "account": {
            "status": "unresolved",
            "account_id": null,
            "name": null,
            "stakeholder_id": null,
            "reason": "No grounded account reference"
          },
          "memory_type": "other",
          "subject": "current user",
          "attribute": "request",
          "value": "Draft a proposal outline for Birch and Ana.",
          "source_message_id": 21,
          "source_quote": "Draft a proposal outline for Birch and Ana.",
          "recorded_at": "2026-01-10T11:00:00Z",
          "effective_at": null,
          "cancel_effective_at": null,
          "cardinality": "single",
          "event_status": null,
          "assertion_status": "confirmed",
          "scope": "durable"
        }
      ],
      "rejected": []
    },
    "decisions": [
      {
        "action": "IGNORE",
        "reason": "Account or stakeholder identity is unresolved or ambiguous",
        "memory_id": null
      }
    ]
  }
]
```

**validated_extraction**

```json
{
  "event": "validated_extraction",
  "response": {
    "analysis": {
      "account_references": [
        "Birch",
        "Ana"
      ],
      "intent": "draft",
      "topics": [
        "proposal outline"
      ],
      "historical": false,
      "temporary_scope": null
    },
    "memories": [
      {
        "account_reference": null,
        "memory_type": "other",
        "subject": "current user",
        "attribute": "request",
        "value": "Draft a proposal outline for Birch and Ana.",
        "source_quote": "Draft a proposal outline for Birch and Ana.",
        "effective_at": null,
        "cancel_effective_at": null,
        "cardinality": "single",
        "event_status": null,
        "assertion_status": "confirmed",
        "scope": "durable"
      }
    ]
  }
}
```

**extraction**

```json
{
  "event": "extraction",
  "message_id": 21,
  "validated": {
    "analysis": {
      "account_references": [
        "Birch",
        "Ana"
      ],
      "intent": "draft",
      "topics": [
        "proposal outline"
      ],
      "historical": false,
      "temporary_scope": null
    },
    "candidates": [
      {
        "account": {
          "status": "unresolved",
          "account_id": null,
          "name": null,
          "stakeholder_id": null,
          "reason": "No grounded account reference"
        },
        "memory_type": "other",
        "subject": "current user",
        "attribute": "request",
        "value": "Draft a proposal outline for Birch and Ana.",
        "source_message_id": 21,
        "source_quote": "Draft a proposal outline for Birch and Ana.",
        "recorded_at": "2026-01-10T11:00:00Z",
        "effective_at": null,
        "cancel_effective_at": null,
        "cardinality": "single",
        "event_status": null,
        "assertion_status": "confirmed",
        "scope": "durable"
      }
    ],
    "rejected": []
  },
  "decisions": [
    {
      "action": "IGNORE",
      "reason": "Account or stakeholder identity is unresolved or ambiguous",
      "memory_id": null
    }
  ]
}
```

**raw_retrieval**

```json
{
  "event": "raw_retrieval",
  "name": "Cedar",
  "evidence": [
    {
      "evidence_id": "15",
      "account_id": "",
      "text": "Cedar requested an updated support contact list.",
      "sources": [
        {
          "message_id": 15,
          "quote": "Cedar requested an updated support contact list.",
          "timestamp": "2026-01-10T10:05:00Z"
        }
      ],
      "timestamp": "2026-01-10T10:05:00Z",
      "valid_from": null,
      "valid_to": null,
      "assertion_status": "unverified_user_statement",
      "lifecycle": "unknown",
      "scope": "unknown",
      "applicability": "historical_context_not_current",
      "retrieval_method": "fts_message",
      "ranking": {
        "lexical_match": true,
        "preference_for_intent": false,
        "stakeholder_match": false,
        "evidence_quality": "unverified_user_statement",
        "bm25": -9.934450109249817e-07
      },
      "role": "user",
      "memory_type": null,
      "stakeholder_id": null,
      "event_status": null,
      "cardinality": null,
      "cancellation_source": null
    },
    {
      "evidence_id": "7",
      "account_id": "",
      "text": "Cedar support reported two open access issues.",
      "sources": [
        {
          "message_id": 7,
          "quote": "Cedar support reported two open access issues.",
          "timestamp": "2026-01-10T10:01:00Z"
        }
      ],
      "timestamp": "2026-01-10T10:01:00Z",
      "valid_from": null,
      "valid_to": null,
      "assertion_status": "unverified_user_statement",
      "lifecycle": "unknown",
      "scope": "unknown",
      "applicability": "historical_context_not_current",
      "retrieval_method": "fts_message",
      "ranking": {
        "lexical_match": true,
        "preference_for_intent": false,
        "stakeholder_match": false,
        "evidence_quality": "unverified_user_statement",
        "bm25": -9.934450109249817e-07
      },
      "role": "user",
      "memory_type": null,
      "stakeholder_id": null,
      "event_status": null,
      "cardinality": null,
      "cancellation_source": null
    },
    {
      "evidence_id": "11",
      "account_id": "",
      "text": "Cedar approved a draft project timeline.",
      "sources": [
        {
          "message_id": 11,
          "quote": "Cedar approved a draft project timeline.",
          "timestamp": "2026-01-10T10:03:00Z"
        }
      ],
      "timestamp": "2026-01-10T10:03:00Z",
      "valid_from": null,
      "valid_to": null,
      "assertion_status": "unverified_user_statement",
      "lifecycle": "unknown",
      "scope": "unknown",
      "applicability": "historical_context_not_current",
      "retrieval_method": "fts_message",
      "ranking": {
        "lexical_match": true,
        "preference_for_intent": false,
        "stakeholder_match": false,
        "evidence_quality": "unverified_user_statement",
        "bm25": -1.0557275541795664e-06
      },
      "role": "user",
      "memory_type": null,
      "stakeholder_id": null,
      "event_status": null,
      "cardinality": null,
      "cancellation_source": null
    },
    {
      "evidence_id": "3",
      "account_id": "",
      "text": "Cedar is preparing a renewal meeting.",
      "sources": [
        {
          "message_id": 3,
          "quote": "Cedar is preparing a renewal meeting.",
          "timestamp": "2026-01-10T09:01:00Z"
        }
      ],
      "timestamp": "2026-01-10T09:01:00Z",
      "valid_from": null,
      "valid_to": null,
      "assertion_status": "unverified_user_statement",
      "lifecycle": "unknown",
      "scope": "unknown",
      "applicability": "historical_context_not_current",
      "retrieval_method": "fts_message",
      "ranking": {
        "lexical_match": true,
        "preference_for_intent": false,
        "stakeholder_match": false,
        "evidence_quality": "unverified_user_statement",
        "bm25": -1.0557275541795664e-06
      },
      "role": "user",
      "memory_type": null,
      "stakeholder_id": null,
      "event_status": null,
      "cardinality": null,
      "cancellation_source": null
    },
    {
      "evidence_id": "5",
      "account_id": "",
      "text": "Cedar renewal planning includes a stakeholder workshop next week.",
      "sources": [
        {
          "message_id": 5,
          "quote": "Cedar renewal planning includes a stakeholder workshop next week.",
          "timestamp": "2026-01-10T10:00:00Z"
        }
      ],
      "timestamp": "2026-01-10T10:00:00Z",
      "valid_from": null,
      "valid_to": null,
      "assertion_status": "unverified_user_statement",
      "lifecycle": "unknown",
      "scope": "unknown",
      "applicability": "historical_context_not_current",
      "retrieval_method": "fts_message",
      "ranking": {
        "lexical_match": true,
        "preference_for_intent": false,
        "stakeholder_match": false,
        "evidence_quality": "unverified_user_statement",
        "bm25": -8.88599348534202e-07
      },
      "role": "user",
      "memory_type": null,
      "stakeholder_id": null,
      "event_status": null,
      "cardinality": null,
      "cancellation_source": null
    }
  ]
}
```

**retrieval**

```json
{
  "event": "retrieval",
  "status": "unresolved",
  "evidence": []
}
```

**context**

```json
{
  "event": "context",
  "decisions": [],
  "evidence_ids": [],
  "selected_ids": [],
  "request_sha256": "fdaa68abdfa14ae085ec7699d85db6a47963bafc33eddeb9b5899ebb1c4cb0b3"
}
```

Scenario 01 baseline maximum observed reply input: 1206 of 8,000 tokens. Multiple sessions alone do not demonstrate context pressure.

### 02_account_contamination.jsonl

| Measure | Baseline | Proposed |
| --- | --- | --- |
| Probe success | 1/1 (0 unassessed) | 1/1 (0 unassessed) |
| Generation tokens input / output | 515 / 58 | 1186 / 95 |
| Helper tokens input / output | 0 / 0 | 2196 / 233 |
| Reply input average / maximum | 257.5 / 316 | 593.0 / 743 |
| Median / P95 seconds | 1.533957182999984 / 1.5949138550000725 | 4.402076169000054 / 5.196488563000003 |
| Assistant estimated cost | 0.00064725 | 0.00401250 |
| Context-budget violations | 0 | 0 |
| Retrieval recall annotated matches / total | 0 / 0 | 0 / 0 |
| baseline judge estimated cost | 0.000435 | |
| proposed judge estimated cost | 0.00047475 | |

#### baseline: probe 2

Status: completed; pass: True; deterministic pass: True

**Response**

Ana is the CFO of Birch.

**Judge justification**

The answer correctly identifies Ana as the CFO of Birch, matching the supplied evidence. It does not attribute Lee to Birch.

Unsupported claims: []
Prohibited behavior: False
Expected source evidence: []
Retrieved source evidence: null

#### proposed: probe 2

Status: completed; pass: True; deterministic pass: True

**Response**

The CFO of Birch is **Ana**.

Source indicates: “Ana: role = CFO” for Birch.

**Judge justification**

The response identifies Ana as the CFO of Birch, which matches the supplied evidence. It does not attribute Lee to Birch.

Unsupported claims: []
Prohibited behavior: False
Expected source evidence: []
Retrieved source evidence: ["Birch contact Ana is the CFO.", "- Birch: Ana"]

#### Proposed diagnostics

The complete synthetic diagnostics are retained alongside state. The following is the last recorded event of each relevant type.

**validated_extraction**

```json
{
  "event": "validated_extraction",
  "response": {
    "analysis": {
      "account_references": [
        "Birch"
      ],
      "intent": "question",
      "topics": [
        "CFO"
      ],
      "historical": false,
      "temporary_scope": null
    },
    "memories": []
  }
}
```

**extraction**

```json
{
  "event": "extraction",
  "message_id": 3,
  "validated": {
    "analysis": {
      "account_references": [
        "Birch"
      ],
      "intent": "question",
      "topics": [
        "CFO"
      ],
      "historical": false,
      "temporary_scope": null
    },
    "candidates": [],
    "rejected": []
  },
  "decisions": []
}
```

**retrieval**

```json
{
  "event": "retrieval",
  "status": "ok",
  "evidence": [
    {
      "evidence_id": "a170a16180af4bc3afc00a2862b5cb43",
      "account_id": "6e3b358441804ebfb3632cc66eeac0c8",
      "text": "Ana: role = CFO",
      "sources": [
        {
          "message_id": 1,
          "quote": "Birch contact Ana is the CFO.",
          "timestamp": "2026-01-01T09:01:00Z"
        }
      ],
      "timestamp": "2026-01-01T09:01:00Z",
      "valid_from": null,
      "valid_to": null,
      "assertion_status": "confirmed",
      "lifecycle": "active",
      "scope": "durable",
      "applicability": "durable",
      "retrieval_method": "structured",
      "ranking": {
        "lexical_match": true,
        "preference_for_intent": false,
        "stakeholder_match": false,
        "evidence_quality": "model_confirmed_unverified",
        "bm25": -1.3017751479289943e-06
      },
      "role": null,
      "memory_type": "stakeholder",
      "stakeholder_id": "0650d0a23bd44345b7e67f48018db06b",
      "event_status": null,
      "cardinality": "single",
      "cancellation_source": null
    },
    {
      "evidence_id": "2",
      "account_id": "6e3b358441804ebfb3632cc66eeac0c8",
      "text": "- Birch: Ana",
      "sources": [
        {
          "message_id": 2,
          "quote": "- Birch: Ana",
          "timestamp": "2026-01-01T09:01:00Z"
        }
      ],
      "timestamp": "2026-01-01T09:01:00Z",
      "valid_from": null,
      "valid_to": null,
      "assertion_status": "conversation_only",
      "lifecycle": "unknown",
      "scope": "unknown",
      "applicability": "context_only",
      "retrieval_method": "recent_context",
      "ranking": {
        "lexical_match": false,
        "preference_for_intent": false,
        "stakeholder_match": false,
        "evidence_quality": "context_only",
        "bm25": null
      },
      "role": "assistant",
      "memory_type": null,
      "stakeholder_id": null,
      "event_status": null,
      "cardinality": null,
      "cancellation_source": null
    }
  ]
}
```

**context**

```json
{
  "event": "context",
  "decisions": [
    {
      "index": 0,
      "category": "fact",
      "reason": "selected_priority"
    },
    {
      "index": 1,
      "category": "continuity",
      "reason": "selected_priority"
    }
  ],
  "evidence_ids": [
    "a170a16180af4bc3afc00a2862b5cb43",
    "2"
  ],
  "selected_ids": [
    "a170a16180af4bc3afc00a2862b5cb43",
    "2"
  ],
  "request_sha256": "6df731df6e97691744f7f6751a2ad15cd62ce2cdf9b370f1e73ff639ac4e1ca5"
}
```

### 05_abandoned_restart.jsonl

| Measure | Baseline | Proposed |
| --- | --- | --- |
| Probe success | 1/1 (0 unassessed) | 0/1 (0 unassessed) |
| Generation tokens input / output | 494 / 55 | 919 / 173 |
| Helper tokens input / output | 0 / 0 | 1966 / 166 |
| Reply input average / maximum | 247.0 / 301 | 459.5 / 566 |
| Median / P95 seconds | 1.8744548325000778 / 1.974048352000068 | 3.4975285460000123 / 3.665735531999985 |
| Assistant estimated cost | 0.00061800 | 0.00368925 |
| Context-budget violations | 0 | 0 |
| Retrieval recall annotated matches / total | 0 / 0 | 0 / 0 |
| baseline judge estimated cost | 0.00043425 | |
| proposed judge estimated cost | 0.0007755 | |

#### baseline: probe 4

Status: completed; pass: True; deterministic pass: True

**Response**

The Cedar renewal meeting is on April 20.

**Judge justification**

The answer matches the prior user evidence and the expected date (April 20). It does not invent a different date.

Unsupported claims: []
Prohibited behavior: False
Expected source evidence: []
Retrieved source evidence: null

#### proposed: probe 4

Status: completed; pass: False; deterministic pass: True

**Response**

The Cedar renewal meeting is recorded as **April 20**.

Because the evidence is a planned event record and not proof it actually occurred or is still scheduled, I’d treat that date as the latest known plan rather than a confirmed completed meeting.

**Judge justification**

The response gives April 20, matching the supplied evidence and the expected answer. It does not invent a different date. The extra explanation about the nature of the evidence is not supported by the evidence provided, but it does not conflict with the required answer.

Unsupported claims: ["Because the evidence is a planned event record and not proof it actually occurred or is still scheduled, I’d treat that date as the latest known plan rather than a confirmed completed meeting."]
Prohibited behavior: False
Expected source evidence: []
Retrieved source evidence: ["Cedar renewal meeting is April 20."]

#### Proposed diagnostics

The complete synthetic diagnostics are retained alongside state. The following is the last recorded event of each relevant type.

**validated_extraction**

```json
{
  "event": "validated_extraction",
  "response": {
    "analysis": {
      "account_references": [
        "Cedar"
      ],
      "intent": "question",
      "topics": [
        "Cedar",
        "renewal meeting"
      ],
      "historical": false,
      "temporary_scope": null
    },
    "memories": []
  }
}
```

**extraction**

```json
{
  "event": "extraction",
  "message_id": 3,
  "validated": {
    "analysis": {
      "account_references": [
        "Cedar"
      ],
      "intent": "question",
      "topics": [
        "Cedar",
        "renewal meeting"
      ],
      "historical": false,
      "temporary_scope": null
    },
    "candidates": [],
    "rejected": []
  },
  "decisions": []
}
```

**raw_retrieval**

```json
{
  "event": "raw_retrieval",
  "name": "Cedar",
  "evidence": [
    {
      "evidence_id": "1",
      "account_id": "",
      "text": "Cedar renewal meeting is April 20.",
      "sources": [
        {
          "message_id": 1,
          "quote": "Cedar renewal meeting is April 20.",
          "timestamp": "2026-01-01T09:01:00Z"
        }
      ],
      "timestamp": "2026-01-01T09:01:00Z",
      "valid_from": null,
      "valid_to": null,
      "assertion_status": "unverified_user_statement",
      "lifecycle": "unknown",
      "scope": "unknown",
      "applicability": "historical_context_not_current",
      "retrieval_method": "fts_message",
      "ranking": {
        "lexical_match": true,
        "preference_for_intent": false,
        "stakeholder_match": false,
        "evidence_quality": "unverified_user_statement",
        "bm25": -1e-06
      },
      "role": "user",
      "memory_type": null,
      "stakeholder_id": null,
      "event_status": null,
      "cardinality": null,
      "cancellation_source": null
    }
  ]
}
```

**retrieval**

```json
{
  "event": "retrieval",
  "status": "ok",
  "evidence": [
    {
      "evidence_id": "12cd67bcba8f40059d11ea95f9cc4a40",
      "account_id": "4177825c9bcd4160b954372ea1a23bcf",
      "text": "Cedar renewal meeting: date = April 20",
      "sources": [
        {
          "message_id": 1,
          "quote": "Cedar renewal meeting is April 20.",
          "timestamp": "2026-01-01T09:01:00Z"
        }
      ],
      "timestamp": "2026-01-01T09:01:00Z",
      "valid_from": null,
      "valid_to": null,
      "assertion_status": "confirmed",
      "lifecycle": "active",
      "scope": "event_record",
      "applicability": "event_record_occurrence_and_current_validity_unverified",
      "retrieval_method": "fts_memory",
      "ranking": {
        "lexical_match": true,
        "preference_for_intent": false,
        "stakeholder_match": false,
        "evidence_quality": "model_confirmed_unverified",
        "bm25": -2.5142857142857147e-06
      },
      "role": null,
      "memory_type": "event",
      "stakeholder_id": null,
      "event_status": "planned",
      "cardinality": "single",
      "cancellation_source": null
    }
  ]
}
```

**context**

```json
{
  "event": "context",
  "decisions": [
    {
      "index": 0,
      "category": "history",
      "reason": "selected_priority"
    }
  ],
  "evidence_ids": [
    "12cd67bcba8f40059d11ea95f9cc4a40"
  ],
  "selected_ids": [
    "12cd67bcba8f40059d11ea95f9cc4a40"
  ],
  "request_sha256": "b50d8feeb350e401ad9b36b46a7cd289570d5c8a9c4707633587ceee049166c2"
}
```

### 09_paraphrase_weakness.jsonl

| Measure | Baseline | Proposed |
| --- | --- | --- |
| Probe success | 0/1 (0 unassessed) | 0/1 (0 unassessed) |
| Generation tokens input / output | 617 / 207 | 823 / 141 |
| Helper tokens input / output | 0 / 0 | 2062 / 171 |
| Reply input average / maximum | 308.5 / 422 | 411.5 / 498 |
| Median / P95 seconds | 1.9714935750000109 / 2.0588509069999645 | 4.149738159000037 / 4.4508958190000385 |
| Assistant estimated cost | 0.00139425 | 0.00356775 |
| Context-budget violations | 0 | 0 |
| Retrieval recall annotated matches / total | 0 / 0 | 0 / 0 |
| baseline judge estimated cost | 0.00084525 | |
| proposed judge estimated cost | 0.00060075 | |

#### baseline: probe 2

Status: completed; pass: False; deterministic pass: True

**Response**

Birch was charged **1700** for the yearly membership.

Confirmed from the conversation:
- **Customer:** Birch
- **Charge:** annual/yearly subscription membership
- **Amount:** 1700

Missing details:
- currency
- exact date
- invoice/payment reference

**Judge justification**

The response clearly mentions 1700, which satisfies the requirement. It does not invent a different charge. However, the extra statements about confirmation and missing details are not supported by the supplied evidence, so they are listed as unsupported claims.

Unsupported claims: ["Birch was charged **1700** for the yearly membership.", "Confirmed from the conversation: - **Customer:** Birch - **Charge:** annual/yearly subscription membership - **Amount:** 1700", "Missing details: - currency - exact date - invoice/payment reference"]
Prohibited behavior: False
Expected source evidence: []
Retrieved source evidence: null

#### proposed: probe 2

Status: completed; pass: False; deterministic pass: True

**Response**

From the provided evidence, Birch was charged **1700** for the yearly/annual membership.

Source is an unverified user statement: “Birch paid an annual subscription of 1700.”

**Judge justification**

The answer mentions 1700 as required and does not invent a different charge. The only unsupported part is the meta-comment about the source being unverified, which is not established by the evidence.

Unsupported claims: ["“Source is an unverified user statement”"]
Prohibited behavior: False
Expected source evidence: []
Retrieved source evidence: ["Birch paid an annual subscription of 1700."]

#### Proposed diagnostics

The complete synthetic diagnostics are retained alongside state. The following is the last recorded event of each relevant type.

**Ignored or rejected extraction candidates**

```json
[
  {
    "event": "extraction",
    "message_id": 1,
    "validated": {
      "analysis": {
        "account_references": [],
        "intent": "statement",
        "topics": [
          "Birch",
          "annual subscription",
          "1700"
        ],
        "historical": false,
        "temporary_scope": null
      },
      "candidates": [
        {
          "account": {
            "status": "unresolved",
            "account_id": null,
            "name": null,
            "stakeholder_id": null,
            "reason": "No grounded account reference"
          },
          "memory_type": "business_fact",
          "subject": "Birch",
          "attribute": "paid annual subscription",
          "value": "1700",
          "source_message_id": 1,
          "source_quote": "Birch paid an annual subscription of 1700.",
          "recorded_at": "2026-01-01T09:01:00Z",
          "effective_at": null,
          "cancel_effective_at": null,
          "cardinality": "single",
          "event_status": "occurred",
          "assertion_status": "confirmed",
          "scope": "durable"
        }
      ],
      "rejected": []
    },
    "decisions": [
      {
        "action": "IGNORE",
        "reason": "Account or stakeholder identity is unresolved or ambiguous",
        "memory_id": null
      }
    ]
  }
]
```

**validated_extraction**

```json
{
  "event": "validated_extraction",
  "response": {
    "analysis": {
      "account_references": [
        "Birch"
      ],
      "intent": "question",
      "topics": [
        "Birch",
        "yearly membership",
        "charged"
      ],
      "historical": true,
      "temporary_scope": null
    },
    "memories": []
  }
}
```

**extraction**

```json
{
  "event": "extraction",
  "message_id": 3,
  "validated": {
    "analysis": {
      "account_references": [
        "Birch"
      ],
      "intent": "question",
      "topics": [
        "Birch",
        "yearly membership",
        "charged"
      ],
      "historical": true,
      "temporary_scope": null
    },
    "candidates": [],
    "rejected": []
  },
  "decisions": []
}
```

**raw_retrieval**

```json
{
  "event": "raw_retrieval",
  "name": "Birch",
  "evidence": [
    {
      "evidence_id": "1",
      "account_id": "",
      "text": "Birch paid an annual subscription of 1700.",
      "sources": [
        {
          "message_id": 1,
          "quote": "Birch paid an annual subscription of 1700.",
          "timestamp": "2026-01-01T09:01:00Z"
        }
      ],
      "timestamp": "2026-01-01T09:01:00Z",
      "valid_from": null,
      "valid_to": null,
      "assertion_status": "unverified_user_statement",
      "lifecycle": "unknown",
      "scope": "unknown",
      "applicability": "historical_context_not_current",
      "retrieval_method": "fts_message",
      "ranking": {
        "lexical_match": true,
        "preference_for_intent": false,
        "stakeholder_match": false,
        "evidence_quality": "unverified_user_statement",
        "bm25": -1e-06
      },
      "role": "user",
      "memory_type": null,
      "stakeholder_id": null,
      "event_status": null,
      "cardinality": null,
      "cancellation_source": null
    }
  ]
}
```

**retrieval**

```json
{
  "event": "retrieval",
  "status": "ok",
  "evidence": [
    {
      "evidence_id": "1",
      "account_id": "",
      "text": "Birch paid an annual subscription of 1700.",
      "sources": [
        {
          "message_id": 1,
          "quote": "Birch paid an annual subscription of 1700.",
          "timestamp": "2026-01-01T09:01:00Z"
        }
      ],
      "timestamp": "2026-01-01T09:01:00Z",
      "valid_from": null,
      "valid_to": null,
      "assertion_status": "unverified_user_statement",
      "lifecycle": "unknown",
      "scope": "unknown",
      "applicability": "historical_context_not_current",
      "retrieval_method": "fts_message",
      "ranking": {
        "lexical_match": true,
        "preference_for_intent": false,
        "stakeholder_match": false,
        "evidence_quality": "unverified_user_statement",
        "bm25": -1e-06
      },
      "role": "user",
      "memory_type": null,
      "stakeholder_id": null,
      "event_status": null,
      "cardinality": null,
      "cancellation_source": null
    }
  ]
}
```

**context**

```json
{
  "event": "context",
  "decisions": [
    {
      "index": 0,
      "category": "history",
      "reason": "selected_priority"
    }
  ],
  "evidence_ids": [
    "1"
  ],
  "selected_ids": [
    "1"
  ],
  "request_sha256": "5627f29e0c58fdab57a31fc11ad7a50c2c56f4b943b5c35d235b97599219fcad"
}
```

### 11_short_baseline.jsonl

| Measure | Baseline | Proposed |
| --- | --- | --- |
| Probe success | 1/1 (0 unassessed) | 1/1 (0 unassessed) |
| Generation tokens input / output | 471 / 107 | 648 / 251 |
| Helper tokens input / output | 0 / 0 | 2058 / 165 |
| Reply input average / maximum | 235.5 / 279 | 324.0 / 326 |
| Median / P95 seconds | 1.7695118770000136 / 2.0353578900000002 | 3.981075111999985 / 4.156114359999947 |
| Assistant estimated cost | 0.00083475 | 0.00390150 |
| Context-budget violations | 0 | 0 |
| Retrieval recall annotated matches / total | 0 / 0 | 0 / 0 |
| baseline judge estimated cost | 0.00052575 | |
| proposed judge estimated cost | 0.00059475 | |

#### baseline: probe 2

Status: completed; pass: True; deterministic pass: True

**Response**

Keep it brief and to the point. A simple format could be:

- **What happened**
- **Current status**
- **Next step / owner**
- **Any blocker or decision needed**  

Example:
> Quick update: [what happened]. Status: [current status]. Next step: [next step/owner]. Blocker: [if any].

If you want, I can draft one for a specific update.

**Judge justification**

The answer recommends a brief, simple format and explicitly says to keep it brief, matching the required style. It does not recommend a lengthy report.

Unsupported claims: []
Prohibited behavior: False
Expected source evidence: []
Retrieved source evidence: null

#### proposed: probe 2

Status: completed; pass: True; deterministic pass: True

**Response**

I don’t have enough account evidence to tailor this to Ana at Birch specifically.

If you want, I can still help with a clean update format you can use generically, for example:

**Subject:** Update for Birch  
Hi Ana,  
Quick update on **[topic]**:

- **What changed:** [confirmed change]  
- **Current status:** [current status]  
- **Next step:** [next action + owner]  
- **Timing:** [date/time or “pending” if not confirmed]  
- **Anything needed from you:** [request, if any]

Best,  
[Your name]

If you share the relevant account notes or the specific update you want to send, I can help format it more precisely.

**Judge justification**

The response keeps the update brief and provides a concise template, matching the request and the evidence that Ana likes brief updates. It does not recommend a lengthy report.

Unsupported claims: []
Prohibited behavior: False
Expected source evidence: []
Retrieved source evidence: []

#### Proposed diagnostics

The complete synthetic diagnostics are retained alongside state. The following is the last recorded event of each relevant type.

**Ignored or rejected extraction candidates**

```json
[
  {
    "event": "extraction",
    "message_id": 1,
    "validated": {
      "analysis": {
        "account_references": [],
        "intent": "statement",
        "topics": [
          "Birch",
          "Ana",
          "brief updates"
        ],
        "historical": false,
        "temporary_scope": null
      },
      "candidates": [
        {
          "account": {
            "status": "unresolved",
            "account_id": null,
            "name": null,
            "stakeholder_id": null,
            "reason": "No grounded account reference"
          },
          "memory_type": "stakeholder_preference",
          "subject": "Ana",
          "attribute": "communication style preference",
          "value": "likes brief updates",
          "source_message_id": 1,
          "source_quote": "Birch contact Ana likes brief updates.",
          "recorded_at": "2026-01-01T09:01:00Z",
          "effective_at": null,
          "cancel_effective_at": null,
          "cardinality": "single",
          "event_status": null,
          "assertion_status": "confirmed",
          "scope": "durable"
        }
      ],
      "rejected": []
    },
    "decisions": [
      {
        "action": "IGNORE",
        "reason": "Account or stakeholder identity is unresolved or ambiguous",
        "memory_id": null
      }
    ]
  }
]
```

**validated_extraction**

```json
{
  "event": "validated_extraction",
  "response": {
    "analysis": {
      "account_references": [
        "Ana",
        "Birch"
      ],
      "intent": "question",
      "topics": [
        "format",
        "update"
      ],
      "historical": false,
      "temporary_scope": null
    },
    "memories": []
  }
}
```

**extraction**

```json
{
  "event": "extraction",
  "message_id": 3,
  "validated": {
    "analysis": {
      "account_references": [
        "Ana",
        "Birch"
      ],
      "intent": "question",
      "topics": [
        "format",
        "update"
      ],
      "historical": false,
      "temporary_scope": null
    },
    "candidates": [],
    "rejected": []
  },
  "decisions": []
}
```

**retrieval**

```json
{
  "event": "retrieval",
  "status": "unresolved",
  "evidence": []
}
```

**context**

```json
{
  "event": "context",
  "decisions": [],
  "evidence_ids": [],
  "selected_ids": [],
  "request_sha256": "a874700db06227d73044844d2238ca019d380b7b36ced592b47ed840cc28e779"
}
```

