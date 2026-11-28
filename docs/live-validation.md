# Live integration check

The user approved exactly two `gpt-5.4-mini` live tests. Both ran once with application and SDK retries disabled; no other live scenarios were run as part of this check. Test data was synthetic. No credentials or model response text are recorded here.

| Operation | Preflight input tokens | Provider input tokens | Cached input tokens | Provider output tokens | Generation latency | Result |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Text generation | 16 | 16 | 0 | 6 | 3.232 s | passed |
| Structured memory extraction | 562 | 562 | 0 | 83 | 3.895 s | passed |

Counting endpoint latency was 2.782 s and 0.299 s, respectively. The test assertions confirm text generation and nonempty source-quoted extraction; this is not an independent assessment of extraction accuracy. Count endpoint values are preflight counts, not additional provider-reported generation usage.

Total reported generation usage: 578 input, 89 output and 0 cached input tokens. At OpenAI's [published standard `gpt-5.4-mini` rates](https://developers.openai.com/api/docs/models/gpt-5.4-mini) of $0.75 per million input and $4.50 per million output tokens, the estimated generation cost is $0.000039 for text and $0.000795 for extraction, or **$0.000834** total. This is an estimate, not a billing statement; token-counting overhead, account-specific pricing or adjustments and any other unreported usage remain unknown. The telemetry for these calls did not have pricing configured; costs above were calculated afterward from the provider-reported token counts. Both generation operations reported zero retries.

Earlier live requests in the previous validation attempt failed with HTTP 429; their successful token-count preflights and failed generation requests did not report generation usage or cost. Those amounts, along with any other project spend, remain unknown. The recorded $0.000834 must not be used as a claim of cumulative project spend or remaining balance.
