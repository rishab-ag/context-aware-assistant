# Compact synthetic context-pressure candidates

Both scenarios have seven user turns (six message turns and one probe), including a restart. Each has about 39,700 user-content characters; at a rough four characters per token this is approximately 9,900 tokens before system instructions and assistant messages. This is a local heuristic, not a provider token count. The content consists of synthetic, templated portfolio updates grouped into weekly notes; it is not a human-reviewed, realistic customer transcript. The holdout is derived from a separate prior synthetic scenario but shares its generator and format, so it is not an independent naturalistic dataset. Neither scenario has been paid-evaluated. The holdout was not used for the retrieval regression.

The original scenarios and prior evaluation artifacts are unchanged. The development regression checks evidence reaches retrieval context using a mock counter forced above 8,000; it does not establish actual provider token pressure, quality or live cost. Only an actual provider count can verify the scenario's size. The separate opt-in command below sends user-history text to OpenAI's input-token counting endpoint; it makes no generation or extraction request. The complete user-only requests are a lower bound before unknown assistant responses; counts are not pre-authorized or automatically run.

```sh
python -m tools.count_scenario_history scenarios/compact_pressure/01_development.jsonl --model gpt-5.4-mini --verify-free-counts
```

One seven-turn scenario has a $0.351372 configured dry-run maximum with the bounds below, including two possible extraction calls per proposed turn, two judge calls, zero retries and free OpenAI token counts. These are enforced request ceilings, not guaranteed provider billing. A request over a ceiling stops the run. The 40,000 global cap applies to token-count attempts, while separate caps apply to billed generation, extraction and judging. The input reservation includes a 1,024-token margin.

```sh
python -m evaluation run --mode dry-run --system both --model gpt-5.4-mini --input-price 0.75 --cached-input-price 0.075 --output-price 4.50 --max-input 40000 --generation-input-limit 9024 --extraction-input-limit 15000 --judge-input-limit 20000 --input-margin 1024 --max-output 512 --max-retries 0 scenarios/compact_pressure/01_development.jsonl
```

Live execution requires separate explicit spending approval and a new result directory. Do not evaluate the holdout during tuning. Source fingerprint and rubric version are included in each run manifest.
