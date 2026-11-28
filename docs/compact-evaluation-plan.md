# Compact evaluation freeze

- Implementation: `13.5-compact-evaluation-v1`.
- Source fingerprint: `a6aea117138ee147803e7bc584c2b7d184f09359589daa142d9e4936b533166b` (hash scope is the `pilot`, `baseline` and `evaluation` Python sources).
- Judge rubric: `2-qualification-aware`; existing historical scores retain their original rubric.
- Development scenario SHA-256: `0741d2c554d48683cb67d0ed370386ecad19747a01d535f441128e2bcde84e38`.
- Holdout scenario SHA-256: `6d29726c53194e3d40d2ced2138d3c3d719477aa360123a143e29d3a773175e0`.

The two candidate scenarios are synthetic and share a generator. Scenario sizes and the free count command are documented in `scenarios/compact_pressure/README.md`. Only the development scenario was used in a forced-retrieval regression. Do not use the holdout for tuning; independently reviewed scenarios are still needed for a strong generalization claim. No provider count or live evaluation was run in this phase.

A hypothetical single-scenario run with the documented enforced limits has a $0.351372 maximum reservation; it requires separate user approval. The default mock counting endpoint cannot measure context pressure. Pricing, user-only provider counts, output locations, and the remaining balance should be checked before any separately approved live run. Scenario and source hashes must match this freeze; otherwise create a new freeze rather than overwriting prior results.
