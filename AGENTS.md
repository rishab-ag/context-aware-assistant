# Repository engineering rules

- Read `docs/assignment.md` in full before implementing the assignment. Work only on the current authorized phase. Do not commit automatically.
- Preserve the interface in `pilot/assistant.py`; state belongs under `data_dir`, business time comes from `ts`, session IDs are scoped by user, and users never share information. Do not rely on `end_session` for persistence.
- Reply-generating calls must fit 8,000 input tokens, including all prompt content; report the count on each reply. Track helper usage and cost separately. Use configured model and API-key environment variable; never commit secrets or private runtime data.
- Do not hardcode scenario facts or expected answers. Ground facts in original conversation evidence, handle account ambiguity and corrections, and avoid invented facts. Use parameterized SQL.
- Baseline and evaluation must follow the assignment; report measured results, assumptions, limitations, spend and failures honestly. Do not invent data or outcomes. The midday update and supplied scenarios require their actual content.
- Keep components focused and dependencies minimal. Add tests appropriate to the change; report commands and results. Do not claim unimplemented functionality works.

## Mandatory API cost controls

- Use mocked LLM responses for deterministic development and testing. Reuse previously recorded model responses as test fixtures where appropriate.
- Never execute paid API calls without explicit approval. Live tests must never run automatically as part of the default test suite.
- Avoid unnecessary model calls and excessive input or output tokens. Preserve reproducibility without requiring repeated paid evaluations.
- Track cumulative API usage and estimated cost, including retries, extraction, generation and evaluation. Keep unknown usage or cost explicitly unknown.
- Do not retry insufficient-quota or billing errors.
- Before paid evaluations, estimate the maximum expenditure and obtain explicit approval.
- Implement configurable evaluation spending limits and stop before exceeding them; treat unknown costs conservatively.
