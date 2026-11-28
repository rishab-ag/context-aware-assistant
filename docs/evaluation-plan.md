# Comparative evaluation plan

Prepared 2026-11-29; no evaluation calls were made. Prices are USD per million tokens: input $0.75, cached input $0.075, output $4.50 for [gpt-5.4-mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini). [OpenAI documents](https://help.openai.com/en/articles/4936856-understanding-and-counting-tokens) the Responses input-token endpoint as free. This is provider-specific, subject to change and does not make generation free. Regional processing may cost more; these figures assume standard pricing.

The offline command `python -m evaluation.plan` reproduces this table and scenario SHA-256 hashes. Typical is an unvalidated planning proxy, not a measured result: approximately one token per four characters, 600 input tokens of fixed reply overhead, 1,000 for extraction, 500 for judging, accumulated prior input and 256 output tokens per operation, including reasoning. It assumes one extraction per turn, no retries, no cache discount, independent responses and two judge calls per probe. Real prompts, schemas, retrieval, tokenization, reasoning and generated text can differ considerably. The context-pressure scenario can fail its input bound; its estimate is especially uncertain.

Maximum assumes at most 12,000 input tokens and 512 output tokens per model request, zero retries, full uncached input price, two extraction attempts per proposed turn (one recovery), one generation per system per turn and one judge per system per probe. All attempts include output reasoning in the output cap. The guard charges a 1,024-token input margin within the 12,000 bound. A failed or longer count stops the run. With retries configured, multiply the bound by retry attempts; plan uses zero. Free token-count requests are still recorded and timed. Estimates depend on provider limits, pricing and the guard assumptions, and are not a billing guarantee.

| Scenario | Turns | Probes | Baseline generations | Proposed generations / normal extractions | Judge maximum | Typical USD | Maximum USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 01_long_term_preference.jsonl | 11 | 1 | 11 | 11 / 11 | 2 | $0.0972 | $0.5200 |
| 02_account_contamination.jsonl | 2 | 1 | 2 | 2 / 2 | 2 | $0.0147 | $0.1130 |
| 03_cross_user.jsonl | 2 | 1 | 2 | 2 / 2 | 2 | $0.0137 | $0.1130 |
| 04_correction.jsonl | 3 | 1 | 3 | 3 / 3 | 2 | $0.0214 | $0.1583 |
| 05_abandoned_restart.jsonl | 2 | 1 | 2 | 2 / 2 | 2 | $0.0147 | $0.1130 |
| 06_unknown.jsonl | 1 | 1 | 1 | 1 / 1 | 2 | $0.0086 | $0.0678 |
| 07_temporary_override.jsonl | 3 | 1 | 3 | 3 / 3 | 2 | $0.0215 | $0.1583 |
| 08_multi_account.jsonl | 2 | 1 | 2 | 2 / 2 | 2 | $0.0147 | $0.1130 |
| 09_paraphrase_weakness.jsonl | 2 | 1 | 2 | 2 / 2 | 2 | $0.0147 | $0.1130 |
| 10_ambiguity_weakness.jsonl | 2 | 1 | 2 | 2 / 2 | 2 | $0.0147 | $0.1130 |
| 11_short_baseline.jsonl | 2 | 1 | 2 | 2 / 2 | 2 | $0.0147 | $0.1130 |
| 12_context_pressure_optional.jsonl | 7 | 1 | 7 | 7 / 7 | 2 | $0.1689 | $0.3391 |

All 12: typical $0.41944425, maximum $2.034720. These are independent scenario sums, not measured spending. The maximum exceeds $1, so a complete $1 evaluation cannot be guaranteed.

## Stages and conditions

- Stage A: `06_unknown.jsonl`, cap $0.07. Its offline maximum is $0.067824.
- Stage B: remaining custom scenarios in individual runs, share at most $0.73. Run compact cases first; run 01 and optional pressure 12 only if the remaining reservation permits. This cap can stop before all scenarios are complete.
- Stage C: reserve $0.20 for official samples and the midday update scenario once their actual content arrives. The official JSONL files and midday product update have not been supplied; no costs or behavior can be estimated for them.

These allocations total $1, not an additional entitlement on top of earlier API usage. Reconcile provider billing and remaining project balance before approval. The guard applies independently per output directory; manually maintain a conservative cumulative ledger across all stages and processes and reduce each run budget to the allocation remaining. The guard does not protect against another process or undocumented billing behavior. Pricing, model access, prior spend, and provider usage must be verified before any paid run.

Run each scenario once in its own new output directory. Manifests capture scenario hashes, parameters, mode and pricing; reports identify mock/live mode and compare per scenario. Save the source scenario files and judge instructions before approval and compare their hashes with the manifest. Output is written incrementally. Completed scenario directories cannot be reused by the runner; keep them and skip completed scenarios. Interrupted scenarios cannot automatically resume: do not rerun them without accounting for prior charges and explicit renewed approval. No cross-run aggregate guard or approved-plan hash enforcement exists; those are readiness blockers for an unattended paid campaign.

The proposed and baseline assistants share model, output limits, pricing, timeout and retries; neither supplies reasoning settings. The judge uses the same model and limits. Scenario expectations are sent to the judge after assistant generation, not into assistant prompts. Every planned probe stays in the denominator, including failed and unassessed probes. Results from mocked execution are plumbing checks, not live results or verified clinical/business performance.

## Commands

From the repository root, safe offline checks:

```sh
.venv/bin/python -m evaluation validate scenarios/custom/*.jsonl
.venv/bin/python -m evaluation.plan
.venv/bin/python -m evaluation run --mode mock --output out/mock-06 scenarios/custom/06_unknown.jsonl
```

Future Stage A only, **after explicit approval** and budget reconciliation. Native loads the local `.env` automatically for live mode without overriding exported variables:

```sh
.venv/bin/python -m evaluation run --mode live --approve-paid --system both --model gpt-5.4-mini --input-price 0.75 --cached-input-price 0.075 --output-price 4.50 --max-input 12000 --input-margin 1024 --max-output 512 --max-retries 0 --budget 0.07 --output out/live-06 scenarios/custom/06_unknown.jsonl
```

Docker alternative; the named volume preserves results under `/data`. Use either native or Docker, never both for the same approved stage:

```sh
docker compose build
docker compose run --rm app python -m evaluation run --mode live --approve-paid --system both --model gpt-5.4-mini --input-price 0.75 --cached-input-price 0.075 --output-price 4.50 --max-input 12000 --input-margin 1024 --max-output 512 --max-retries 0 --budget 0.07 --output /data/live-06 scenarios/custom/06_unknown.jsonl
docker compose run --rm app cat /data/live-06/report.md
```

The per-count reservation defaults to zero only for this OpenAI Responses integration; `--count-request-max` can override it. Other providers must establish their own charge bounds. No live evaluation was run in preparing this plan.
