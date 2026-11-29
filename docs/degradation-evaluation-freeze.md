# Proposed-only evaluation freeze

- Implementation `13.7-extraction-degradation-v1`; source SHA-256 `1b11805c7b287471420ada372e05df5f0666b54b05cb9f198982256fd65b9d11`.
- Scenario `03_development_revised.jsonl`, SHA-256 `bd01fbb8fbb8b195c8fe6b348516ec30c71d58958e54d594f1d282bcbb679fb9`.
- Saved baseline and judged result: Docker volume `/data/phase13-6-revised-pressure`, original source SHA-256 `287ae755f8d14a82528a70da4fc8ae3970063aa20bd3a104905d83dc6171f531`. Its archived image was verified against that fingerprint. Baseline-compatible component hashes are saved in `evaluation/baseline_136_fingerprint.json`.
- Model `gpt-5.4-mini`, provider-default reasoning; reply output 1,024, helper output 512, reply input 8,000, zero retries; rubric `2-qualification-aware`.
- Pricing per million: $0.75 input, $0.075 cached input, $4.50 output; OpenAI count requests assumed free. Global count ceiling 40,000; generation/extraction/judge input reservation ceilings 9,024/15,000/20,000 with margin 1,024.
- Proposed-only conservative maximum $0.363660: generation $0.102384, extraction $0.243972, judge $0.017304. It includes at most two extraction attempts per turn and one judge call. This is a reservation bound under configured prices, not guaranteed billing; a request exceeding a ceiling stops the run.

The earlier baseline's known generation and judge cost was $0.03646650. Baseline and proposed are separate live runs with their own manifests; a comparison is not a same-time paired execution. The baseline failed its judged probe; retain that result even if the proposed system also fails. Degraded extraction events are not themselves answer-quality successes.

A new paid run needs explicit approval, current pricing and balance verification. After a completed proposed-only run, generate a separate comparison without editing either original result:

```sh
docker compose run --rm app python -m evaluation.compare_runs /data/phase13-6-revised-pressure /data/phase13-7-proposed-only --output /data/phase13-7-comparison.json
```

The comparator checks live mode, baseline source and dependency fingerprints, scenario hashes, configuration, judge rubric, completed events and the proposed source fingerprint. It rejects mismatches and never updates either original artifact. The repository does not automatically resume the failed 13.6 proposed state; the new proposed-only replay uses fresh state. The official sample JSONLs and midday update remain unavailable.
