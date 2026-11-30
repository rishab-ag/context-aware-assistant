# Submission audit

The final measured comparison, per-probe responses, judging limitations and retained evidence are described in [final comparison](final-comparison.md). The evaluated implementation is `13.7-extraction-degradation-v1`; its source fingerprint and scenario hashes are preserved in the evaluation manifests.

## Remaining limitations

- Extraction is probabilistic. Twelve of 48 final-comparison extraction calls exhausted their output allowance and were deferred without aborting the reply. The original messages remain available, but structured coverage can be incomplete.
- An observed correction and predecessor used different extracted attribute names and both remained active. The model reconciled them in that probe; deterministic semantic supersession is not established.
- Account isolation, ambiguous references and long-history recall can still fail. Full-history mode relies partly on model behavior for separation between a user's accounts.
- Literal probe checks, LLM judging and retrieval evidence matching have documented limitations. Scenarios and expectations are synthetic rather than independently human reviewed. The holdout fit in context and shares a generator with the development scenario.
- The official three sample JSONL files and midday product update were not supplied. Their behavior and required adaptation cannot be verified.
- The spending guard is per run, not an automatically enforced project-wide cap; interrupted evaluations do not resume automatically. Earlier unknown charges and provider billing remain unreconciled.

Historical experiments, failure traces, obsolete plans and full synthetic telemetry have been archived locally under Git-ignored `out/`; they are not included in a Git clone. The minimal source evidence for the final report is retained in `evaluation_artifacts/`.
