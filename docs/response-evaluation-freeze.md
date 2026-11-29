# Response evaluation freeze

- Implementation: `13.6-bounded-output-v1`
- Source fingerprint: `287ae755f8d14a82528a70da4fc8ae3970063aa20bd3a104905d83dc6171f531`
- Scenario: `scenarios/compact_pressure/03_development_revised.jsonl`
- Scenario SHA-256: `bd01fbb8fbb8b195c8fe6b348516ec30c71d58958e54d594f1d282bcbb679fb9`
- Judge rubric: `2-qualification-aware`
- Model: `gpt-5.4-mini`, provider-default reasoning (documented default `none`), same for both assistants
- Reply output: 1,024; helper and judge output: 512; reply input: 8,000; retries: 0
- Price assumptions per million tokens: input $0.75, cached $0.075, output $4.50; OpenAI token counts $0
- Guard: 40,000 global count bound, reply/extraction/judge input reservations 9,024/15,000/20,000, 1,024-token margin
- Dry-run maximum: $0.483348 including both systems and judging; failed attempts retain their reservations.

The existing historical run artifacts and corrected scenario are unchanged. The prior incomplete reason is unknown. The next live run requires fresh user approval, current pricing verification and an unused result directory. These estimates do not guarantee invoice amounts or that every live helper request fits the guard.
