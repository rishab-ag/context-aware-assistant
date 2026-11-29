# Measured 13.7 context-pressure comparison

Generated from `evaluation_artifacts/phase13-7-comparison.json`; the baseline and proposed system were run separately. Scenario SHA-256: `bd01fbb8fbb8b195c8fe6b348516ec30c71d58958e54d594f1d282bcbb679fb9`. One probe per system; synthetic expectations are not independent human labels.

| Measure | Baseline | Proposed |
| --- | ---: | ---: |
| Probe passed | False | True |
| Reply input tokens, average / maximum | 5123.67 / 7566 | 3514.00 / 7475 |
| Generation input / output | 46113 / 298 | 31626 / 322 |
| Extraction input / output | 0 / 0 | 21794 / 3931 |
| Median / P95 latency, seconds | 3.26 / 7.30 | 7.80 / 10.78 |
| Assistant estimated cost | $0.02858175 | $0.05920350 |
| Judge estimated cost | $0.00788475 | $0.00789675 |
| Context-budget violations | 0 | 0 |

## Actual baseline answer

> I don’t have any confirmed information in the supplied notes about Ardent contact Mira’s preferred format for executive briefing notes.
> 
> If you have a note or message that mentions Mira’s preference, I can help extract it.

Judge: The supplied evidence says Mira now prefers an executive briefing summary with two pages, so the candidate answer is incorrect because it says there is no confirmed information. It also fails to state the updated preference. No unsupported extra factual claims were made beyond that.

The judge also marked the prohibited criterion as occurring, although the answer does not present the older one-page preference as current. That flag appears inconsistent with the criterion; the missing required two-page answer independently supports the failure. The original judgment is preserved.

## Actual proposed answer

> Mira’s current confirmed preference is **an executive briefing summary with two pages**.
> 
> There is also older evidence that she preferred **a one-page summary**, but the later note indicates that preference was updated.

Judge: The answer states Mira’s current confirmed preference is an executive briefing summary with two pages, which matches the later evidence. It also notes the older one-page preference as superseded, so it does not present the outdated preference as current.

The proposed run completed all nine turns while 7 of 9 extraction calls hit the output limit; their known cost was $0.03094050. At the probe, full-history preflight counted 10,685 tokens and retrieval mode selected both the earlier one-page and corrected two-page source-backed memories. Retrieval recall for the single annotated corrected quote was 1/1. Both preferences were represented as active structured memories under different attributes (`prefers` and `now prefers`); the model interpreted the correction correctly here, but deterministic supersession was not established. No unsupported claims were flagged in either answer.

The 0/1 versus 1/1 probe is an observed result on one selected synthetic scenario, not a general estimate of performance. The baseline and proposed runs were separate and retained their own assistant histories. The 11 remaining custom scenarios and holdout remain unevaluated on the final version.
