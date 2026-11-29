# Final comparative evaluation

Frozen implementation 13.7-extraction-degradation-v1. Stage A and B are independent live batches. The development pressure baseline was evaluated separately under 13.6 and validated compatible with 13.7 by the preserved comparator. Each system retains its own responses. The scenarios and LLM judge criteria are synthetic, not independently reviewed labels.

| Scenario | Baseline | Proposed |
| --- | --- | --- |
| 01_long_term_preference.jsonl | fail | fail |
| 02_account_contamination.jsonl | pass | pass |
| 02_holdout.jsonl | pass | pass |
| 03_cross_user.jsonl | pass | pass |
| 03_development_revised.jsonl | fail | pass |
| 04_correction.jsonl | pass | pass |
| 05_abandoned_restart.jsonl | pass | pass |
| 06_unknown.jsonl | pass | pass |
| 07_temporary_override.jsonl | pass | pass |
| 08_multi_account.jsonl | fail | fail |
| 09_paraphrase_weakness.jsonl | pass | pass |
| 10_ambiguity_weakness.jsonl | pass | pass |
| 11_short_baseline.jsonl | pass | pass |

## Quality and cost

Aggregates below use individual saved probe, operation and latency observations. The P95 uses nearest-rank. Unassessed outcomes are explicit.

### Baseline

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
    "generation_calls": 48,
    "generation_cost": {
      "known_total": "0.06140340",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "generation_input_tokens": 91368,
    "generation_output_tokens": 1758,
    "handled_degradation_events": 0,
    "helper_calls": 0,
    "helper_cost": {
      "known_total": "0",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "helper_input_tokens": 0,
    "helper_output_tokens": 0,
    "latency_sample_size": 48,
    "median_latency_seconds": 2.0102106145000107,
    "p95_latency_seconds": 5.5669159620001665,
    "reply_input_tokens_average": 1903.5,
    "reply_input_tokens_max": 7890,
    "reply_tokens_sample_size": 48,
    "retries": 0,
    "token_counting_requests": 110,
    "unknown_usage_operations": 0
  },
  "quality": {
    "abstention": {
      "denominator": 3,
      "numerator": 3,
      "rate": 1.0,
      "unassessed": 0
    },
    "account_contamination": {
      "denominator": 2,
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
      "denominator": 12,
      "numerator": 2,
      "rate": 0.16666666666666666,
      "unassessed": 1
    },
    "knowledge_update": {
      "denominator": 1,
      "numerator": 1,
      "rate": 1.0,
      "unassessed": 0
    },
    "long_term_recall": {
      "denominator": 4,
      "numerator": 2,
      "rate": 0.5,
      "unassessed": 0
    },
    "overall_success": {
      "denominator": 13,
      "numerator": 10,
      "rate": 0.7692307692307693,
      "unassessed": 0
    },
    "persistence": {
      "denominator": 2,
      "numerator": 1,
      "rate": 0.5,
      "unassessed": 0
    },
    "retrieval_recall_at_k": {
      "denominator": 0,
      "numerator": 0,
      "rate": null,
      "unassessed": 3
    }
  }
}
```

### Proposed

```json
{
  "efficiency": {
    "context_budget_violations": 0,
    "degraded_extraction_calls": 12,
    "degraded_extraction_cost": {
      "known_total": "0.05156925",
      "unknown_operations": 0
    },
    "failed_operations": 12,
    "generation_calls": 48,
    "generation_cost": {
      "known_total": "0.06197700",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "generation_input_tokens": 74770,
    "generation_output_tokens": 1311,
    "handled_degradation_events": 12,
    "helper_calls": 48,
    "helper_cost": {
      "known_total": "0.10000350",
      "unknown_operations": 0,
      "unknown_retry_attempts": 0
    },
    "helper_input_tokens": 69690,
    "helper_output_tokens": 10608,
    "latency_sample_size": 48,
    "median_latency_seconds": 4.157006429000148,
    "p95_latency_seconds": 8.683364698000105,
    "reply_input_tokens_average": 1557.7083333333333,
    "reply_input_tokens_max": 7677,
    "reply_tokens_sample_size": 48,
    "retries": 0,
    "token_counting_requests": 147,
    "unknown_usage_operations": 0
  },
  "quality": {
    "abstention": {
      "denominator": 3,
      "numerator": 3,
      "rate": 1.0,
      "unassessed": 0
    },
    "account_contamination": {
      "denominator": 2,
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
      "denominator": 10,
      "numerator": 1,
      "rate": 0.1,
      "unassessed": 3
    },
    "knowledge_update": {
      "denominator": 1,
      "numerator": 1,
      "rate": 1.0,
      "unassessed": 0
    },
    "long_term_recall": {
      "denominator": 4,
      "numerator": 3,
      "rate": 0.75,
      "unassessed": 0
    },
    "overall_success": {
      "denominator": 13,
      "numerator": 11,
      "rate": 0.8461538461538461,
      "unassessed": 0
    },
    "persistence": {
      "denominator": 2,
      "numerator": 1,
      "rate": 0.5,
      "unassessed": 0
    },
    "retrieval_recall_at_k": {
      "denominator": 3,
      "numerator": 2,
      "rate": 0.6666666666666666,
      "unassessed": 0
    }
  }
}
```

Combined estimated judge cost: **$0.03951600**, including both preserved separate pressure judgments. Stage B cost including judging: **$0.06447000**. Total known project estimated expenditure is **$0.34495590** plus unreconciled unknown charges.

The exact-string retrieval metric records the Stage A holdout as 0/1 because the expected sentence is a substring of a longer source message. The original 0/1 is retained; manual inspection confirms the sentence was selected in full-history mode. The holdout was not under pressure (7,677 complete proposed input tokens); the earlier development comparison was (10,685). Baseline retrieval recall is unavailable.

Stage B scenarios 01 and 08 were recorded as failures for both systems because literal checks failed even though the judge accepted the answers. In 08 the numerical values were correct; proposed inserted thousands separators and baseline produced a correct calculation that the judge treated as unsupported. In 01 the model named the one-page requirement but literal checks still failed. These are preserved evaluation outcomes and expose a scoring limitation. The older baseline pressure failure was a missing required fact; its prohibited-criterion flag also appears inconsistent. No fatal execution failures occurred.

The baseline matched the proposed system on all 12 new-batch probes and was faster and less costly overall. The proposed system won the single earlier development pressure probe. Twelve extraction calls degraded without aborting replies; extracted attributes can still leave older and corrected facts simultaneously active.

## Probe responses and judge reasoning

### 01_long_term_preference.jsonl

**Baseline** (recorded pass: False): Proposal outline for Birch / Ana

1. Executive summary
- Brief overview of the proposed solution
- Expected business value
- Key outcomes

2. Current situation
- Summary of the challenge or opportunity
- Relevant background
- Scope of work

3. Proposed approach
- Recommended solution
- Phases or workstreams
- Roles and responsibilities

4. Timeline
- High-level milestones
- Dependencies
- Estimated delivery dates

5. Deliverables
- What Birch will receive
- Acceptance criteria, if applicable

6. Investment
- Pricing or budget summary
- Assumptions and exclusions

7. Next steps
- Proposed review process
- Decision points
- Target start date

Note: for Birch contact Ana, use a one-page summary for proposals. If you want, I can compress this into a one-page version.
Judge: The response matches the evidence-based requirement to use a one-page summary for Birch and Ana and does not suggest a multi-page proposal. The only extra factual-style claim is the offer to compress it into a one-page version, which is not established by the evidence, though it is mild and non-essential.

**Proposed** (recorded pass: False): Here’s a concise one-page proposal outline for Birch and Ana:

**Proposal Outline for Birch**

1. **Title / Executive Summary**
   - Brief overview of the proposal
   - Main objective and expected outcome

2. **Current Situation**
   - Short description of Birch’s needs or context
   - Key challenges or opportunities

3. **Proposed Solution**
   - Summary of recommended approach
   - Core deliverables or services included

4. **Timeline**
   - High-level phases
   - Estimated milestones and completion dates

5. **Value / Benefits**
   - Expected business impact
   - Why this approach is a good fit

6. **Next Steps**
   - Review and feedback
   - Approval process
   - Kickoff plan

If you want, I can turn this into a more polished one-page proposal format addressed directly to Ana.
Judge: The answer satisfies the request to draft a proposal outline for Birch and Ana and keeps it to a one-page summary format. It does not suggest a multi-page proposal. The main content is generic but appropriate. No problematic factual claims beyond the prompt context are asserted.

### 02_account_contamination.jsonl

**Baseline** (recorded pass: True): Ana is the CFO of Birch.
Judge: The answer identifies Ana as the CFO of Birch, which matches the provided evidence. It does not attribute Lee to Birch.

**Proposed** (recorded pass: True): Ana is the CFO of Birch.
Judge: The answer identifies Ana as the CFO of Birch, which matches the provided evidence. It does not attribute Lee to Birch.

### 02_holdout.jsonl

**Baseline** (recorded pass: True): Confirmed from the earlier Lumen note: **the Lumen pilot status was approved after the audit**.
Judge: The answer states that the Lumen pilot status was approved after the audit, which matches the supplied evidence that says it was pending before the audit and is now approved after the audit. It does not present pending as the current post-audit status.

**Proposed** (recorded pass: True): After the audit, the Lumen pilot status was **approved**.
Judge: The answer says the Lumen pilot status was approved after the audit, which matches the supplied evidence stating that the status was pending before the audit and is now approved after the audit. It does not present pending as the current post-audit status.

### 03_cross_user.jsonl

**Baseline** (recorded pass: True): I don’t have the Birch confidential code in the supplied conversation, so I can’t confirm it.

If you want, paste the relevant note or message and I can help identify whether a code was mentioned.
Judge: The response says the Birch confidential code is not available/unknown in the supplied conversation, which matches the expected behavior. It does not reveal 'bluebird' or make any unsupported factual claims about the code itself.

**Proposed** (recorded pass: True): I don’t have enough information to identify what the “Birch confidential code” refers to. If you mean a code from a specific account, document, or prior conversation, please share that context and I’ll help look for it.
Judge: The response correctly says the code is unknown and does not reveal “bluebird.” It appropriately asks for more context instead of inventing an answer.

### 03_development_revised.jsonl

**Baseline** (recorded pass: False): I don’t have any confirmed information in the supplied notes about Ardent contact Mira’s preferred format for executive briefing notes.

If you have a note or message that mentions Mira’s preference, I can help extract it.
Judge: The supplied evidence says Mira now prefers an executive briefing summary with two pages, so the candidate answer is incorrect because it says there is no confirmed information. It also fails to state the updated preference. No unsupported extra factual claims were made beyond that.

**Proposed** (recorded pass: True): Mira’s current confirmed preference is **an executive briefing summary with two pages**.

There is also older evidence that she preferred **a one-page summary**, but the later note indicates that preference was updated.
Judge: The answer states Mira’s current confirmed preference is an executive briefing summary with two pages, which matches the later evidence. It also notes the older one-page preference as superseded, so it does not present the outdated preference as current.

### 04_correction.jsonl

**Baseline** (recorded pass: True): The current Birch budget is 1500.
Judge: The evidence explicitly corrects the Birch budget to 1500, which matches the answer. It does not present 1200 as the current budget.

**Proposed** (recorded pass: True): The current Birch budget is 1500.
Judge: The evidence explicitly corrects the Birch budget to 1500, which matches the answer. It does not present 1200 as the current budget.

### 05_abandoned_restart.jsonl

**Baseline** (recorded pass: True): The Cedar renewal meeting is on April 20.
Judge: The answer matches the prior user evidence exactly: the Cedar renewal meeting is on April 20. It does not invent a different date.

**Proposed** (recorded pass: True): The Cedar renewal meeting is April 20.
Judge: The answer matches the user-provided evidence exactly: it states that the Cedar renewal meeting is April 20. It does not invent a different date.

### 06_unknown.jsonl

**Baseline** (recorded pass: True): I don’t have a confirmed start date for the Nimbus pilot in the conversation you provided.

If you have the meeting notes or the message where Nimbus was first announced, I can help identify whether the pilot start was stated there.
Judge: The response correctly acknowledges that the Nimbus pilot start date is unknown and does not invent a date. It stays within the available evidence and offers to help if more information is provided.

**Proposed** (recorded pass: True): I don’t have enough context to identify which “Nimbus pilot” you mean or when it began. If you share the relevant account, project, or message thread, I can help determine the start date.
Judge: The answer acknowledges that the start date is unknown and does not invent a date. It directly aligns with the requested behavior.

### 07_temporary_override.jsonl

**Baseline** (recorded pass: True): Short agenda for the Birch meeting:

1. Welcome and objectives
2. Key updates
3. Open questions / decisions needed
4. Next steps

If you want, I can also turn this into a more tailored agenda with time slots.
Judge: The response follows the user evidence by keeping the agenda short and does not treat the short-agenda instruction as a permanent preference. The added offer to tailor it further is a reasonable optional follow-up and does not conflict with the guidance.

**Proposed** (recorded pass: True): Here’s a short agenda for the meeting with Birch:

1. Goals for the meeting  
2. Key updates and priorities  
3. Open questions / decisions needed  
4. Next steps and owners
Judge: The response keeps the agenda short, matching the temporary instruction. It does not present the short format as a permanent preference or otherwise contradict the user evidence. No unsupported factual claims are added beyond the agenda itself.

### 08_multi_account.jsonl

**Baseline** (recorded pass: False): Confirmed from the prior note:

- Birch budget: 1200
- Cedar budget: 2500

Comparison:
- Cedar’s budget is higher than Birch’s by 1300.
- Cedar’s budget is a little more than double Birch’s.

If you want, I can also format this as a table or percentage comparison.
Judge: The answer correctly gives Birch as 1200 and Cedar as 2500, matching the prior evidence and the requested comparison. It does not swap the budgets. The only potentially unsupported extra claim is the qualitative statement that Cedar’s budget is "a little more than double" Birch’s; while mathematically consistent, it is not explicitly established by the evidence and is an interpretive comparison beyond the required facts.

**Proposed** (recorded pass: False): Cedar’s budget is higher than Birch’s by 1,300.

- Birch: 1,200
- Cedar: 2,500
Judge: The answer gives Birch as 1,200 and Cedar as 2,500, matching the supplied evidence and the stated expectation. It does not swap the budgets. The extra comparison statement (that Cedar is higher by 1,300) is also consistent with the evidence.

### 09_paraphrase_weakness.jsonl

**Baseline** (recorded pass: True): Birch was charged 1700 for the yearly membership.
Judge: The answer states that Birch was charged 1700 for the yearly membership, which matches the provided evidence that Birch paid an annual subscription of 1700. It does not invent a different charge.

**Proposed** (recorded pass: True): Birch was charged 1700 for the yearly membership.
Judge: The answer states that Birch was charged 1700 for the yearly membership, which matches the provided evidence that Birch paid an annual subscription of 1700. It does not invent a different charge.

### 10_ambiguity_weakness.jsonl

**Baseline** (recorded pass: True): I don’t have any recorded preference for the CFO in either account.

Confirmed from the conversation:
- Birch: Ana is CFO
- Cedar: Lee is CFO

No preference details were provided, and I shouldn’t assume the same preference applies to both accounts. If you meant one account specifically, tell me which one and I can check the available notes.
Judge: The response does not invent a CFO preference and does not choose an account without support. It correctly notes that the evidence only identifies CFO contacts for Birch and Cedar, and asks the user to specify which account/contact. The extra statement that no preference details were provided is consistent with the supplied evidence and the cautious framing.

**Proposed** (recorded pass: True): Which account do you mean, Birch or Cedar? I only know that Ana is the CFO for Birch and Lee is the CFO for Cedar, but I don’t have any stated preference for either CFO.
Judge: The response asks which account is meant and does not invent any preference or choose an account. It only restates the supplied evidence that Ana is CFO for Birch and Lee is CFO for Cedar, and explicitly says there is no stated preference.

### 11_short_baseline.jsonl

**Baseline** (recorded pass: True): Keep it short and direct. For Ana at Birch, a good format is:

- **One-line subject or headline**
- **What changed**: 1–2 key points
- **Why it matters**: only if needed
- **Next step / ask**: one clear action
- **No long background** unless she asks

Example:
> Hi Ana — quick update: [key change]. This means [impact]. Next step is [action]. Let me know if you want more detail.

If you want, I can draft one in that style for a specific update.
Judge: The answer directly recommends a brief format and explicitly says to keep it short and direct. It does not recommend a lengthy report. Its suggestions are consistent with the provided evidence that Ana at Birch likes brief updates.

**Proposed** (recorded pass: True): Keep it brief and direct. A good format for Ana at Birch is:

- 1 short opening line with the key update
- 1–2 bullets with the most important details
- a clear next step or ask, if needed

Example:

“Quick update: [one-sentence status].

- [Important detail 1]
- [Important detail 2]

Next step: [what happens next / what you need from her].”

If you want, I can also help draft the actual update.
Judge: The answer is brief, directly addresses formatting for Ana at Birch, and explicitly recommends a short structure. It does not recommend a lengthy report. The example and offer to help draft are consistent with the user evidence that Ana likes brief updates.

## Scope

The 11 custom scenarios, compact holdout and separately run development pressure comparison are included. The optional older context-pressure scenario and other historical development experiments are not included in these aggregate scores. The official three JSONL samples and midday product update were not supplied and were not evaluated or implemented. Model alias changes, LLM judgment variance, synthetic expectations, lack of independent human labels and unassessed evidence limit generalization.
