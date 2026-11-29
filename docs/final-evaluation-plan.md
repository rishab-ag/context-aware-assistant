# Historical comparative evaluation plan

**Historical planning record:** both batches were subsequently completed. See [final comparison](final-comparison.md) for current results and `evaluation_artifacts/evaluation-spending-ledger.json` for spending. Do not rerun completed batches.

Freeze: 13.7 source SHA-256 `1b11805c7b287471420ada372e05df5f0666b54b05cb9f198982256fd65b9d11`; model `gpt-5.4-mini`; judge `2-qualification-aware`; both systems' response limit 1,024, helper limit 512, zero retries. Preserve each system's own responses and independent state. Prior 13.3 results are historical and incompatible with 13.7; they are not reused for final-version metrics. The separately run 13.6 baseline and 13.7 proposed results for the revised pressure scenario are already validated by the comparator and must not be replayed merely to obtain another score.

The 11 custom scenarios below and the compact holdout remain unrun against 13.7. The holdout was not tuned against the final design, but shares a synthetic generator with the development scenario and its provider-measured context pressure is unverified. Expectations are AI-authored synthetic criteria, not independently human-reviewed labels. The optional older `12_context_pressure_optional.jsonl` is not required for the minimum assignment and is excluded from this plan. The three official samples and midday update are unavailable and cannot be estimated or executed until supplied.

The typical cost is an **unvalidated planning proxy**, using roughly four characters/token, estimated growing history, 256 output tokens/call and one extraction per proposed turn. It is not a cap or a provider measurement. The conservative bound uses the actual estimator, 1,024/512 output limits, 9,024/15,000/20,000 generation/extraction/judge input reservation limits, a 1,024-token margin, two possible extractions per proposed turn, no retries, and zero cost for OpenAI count requests. Prices assumed per million tokens are $0.75 input, $0.075 cached and $4.50 output. A request exceeding a guard limit stops execution. Provider billing may differ.

| Scenario | Turns/system | Probes/system | Typical proxy | Guarded maximum |
| --- | ---: | ---: | ---: | ---: |
| 01_long_term_preference.jsonl | 11 | 1 | $0.097153 | $0.583068 |
| 02_account_contamination.jsonl | 2 | 1 | $0.014722 | $0.134328 |
| 03_cross_user.jsonl | 2 | 1 | $0.013704 | $0.134328 |
| 04_correction.jsonl | 3 | 1 | $0.021395 | $0.184188 |
| 05_abandoned_restart.jsonl | 2 | 1 | $0.014698 | $0.134328 |
| 06_unknown.jsonl | 1 | 1 | $0.008574 | $0.084468 |
| 07_temporary_override.jsonl | 3 | 1 | $0.021456 | $0.184188 |
| 08_multi_account.jsonl | 2 | 1 | $0.014706 | $0.134328 |
| 09_paraphrase_weakness.jsonl | 2 | 1 | $0.014725 | $0.134328 |
| 10_ambiguity_weakness.jsonl | 2 | 1 | $0.014714 | $0.134328 |
| 11_short_baseline.jsonl | 2 | 1 | $0.014715 | $0.134328 |
| 02_holdout.jsonl | 7 | 1 | $0.126194 | $0.383628 |
| **Total** | | | **$0.376756** | **$2.359836** |

The conservative total exceeds $1. An allocation below $1 can cover only a subset without lowering safeguards or pretending the full evaluation is complete. A single guarded Stage A containing custom scenarios 02, 03, 04 and 06 plus the compact holdout has a maximum of $0.920940. The seven remaining custom scenarios have a combined maximum of $1.438896. These are additional ceilings, not current authorization. Current remaining balance, pricing and cumulative ledger must be checked before any future paid execution.

## Exact commands after separate approval

Both commands run both systems with independent scenario directories, the same configuration, zero retries and synthetic diagnostics. Each command has one shared spending guard. Output directories must not already exist. Do not rerun completed scenarios automatically.

```sh
# Stage A: four custom scenarios plus holdout; maximum $0.920940.
docker compose run --build --rm app python -m evaluation run \
  --mode live --approve-paid --system both --synthetic-diagnostics \
  --output /data/final-137-stage-a --model gpt-5.4-mini \
  --input-price 0.75 --cached-input-price 0.075 --output-price 4.50 \
  --budget 0.93 --max-input 40000 --generation-input-limit 9024 \
  --extraction-input-limit 15000 --judge-input-limit 20000 --input-margin 1024 \
  --max-output 1024 --helper-max-output 512 --max-retries 0 \
  scenarios/custom/02_account_contamination.jsonl scenarios/custom/03_cross_user.jsonl \
  scenarios/custom/04_correction.jsonl scenarios/custom/06_unknown.jsonl \
  scenarios/compact_pressure/02_holdout.jsonl

# Stage B: remaining seven custom scenarios; maximum $1.438896.
docker compose run --build --rm app python -m evaluation run \
  --mode live --approve-paid --system both --synthetic-diagnostics \
  --output /data/final-137-stage-b --model gpt-5.4-mini \
  --input-price 0.75 --cached-input-price 0.075 --output-price 4.50 \
  --budget 1.44 --max-input 40000 --generation-input-limit 9024 \
  --extraction-input-limit 15000 --judge-input-limit 20000 --input-margin 1024 \
  --max-output 1024 --helper-max-output 512 --max-retries 0 \
  scenarios/custom/01_long_term_preference.jsonl scenarios/custom/05_abandoned_restart.jsonl \
  scenarios/custom/07_temporary_override.jsonl scenarios/custom/08_multi_account.jsonl \
  scenarios/custom/09_paraphrase_weakness.jsonl scenarios/custom/10_ambiguity_weakness.jsonl \
  scenarios/custom/11_short_baseline.jsonl
```

## Reproducible reporting

Each run automatically writes a manifest, results, CSV and Markdown report. Regenerate each with `docker compose run --rm app python -m evaluation report /data/final-137-stage-a/results.json` and the analogous Stage B path. The already-completed pressure pair has its own generated `phase13-7-comparison.json`, produced by `evaluation.compare_runs`, which checks baseline dependencies and settings. Keep that pair and each new stage as separate source artifacts; use their per-probe rows and stated denominators for any aggregate only after verifying source, scenario hashes and rubric. The current tooling does not generate a single cross-stage aggregate automatically; do not silently merge or edit result JSON. Count each probe once, report unassessed probes and failed calls, and sum assistant and judge costs with unknown charges separate. Preserve partial results and do not restart failed stages automatically.

The guard is per run, not a project-wide shared ledger. Stage budgets must be approved and tracked cumulatively in `evaluation-spending-ledger.json`; simultaneous runs could exceed a combined allocation. The existing project total is estimated $0.18562275 plus unknown earlier charges.
