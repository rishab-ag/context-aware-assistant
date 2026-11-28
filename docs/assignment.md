# Take-home Test: Lead Gen AI Engineer

Oct 23, 2026 · @Mohammed Bilal Bara

## Overview and ground rules

You have one working day to research, design and build a fix for a real product problem, then show with evidence that it works. We care far more about how you reason and measure than about polish.

- **Time:** one day, 09:30 to 18:30 your local time, on a date we agree with you.
- **Build from scratch.** Start a new repository. You may use any open-source library, framework or managed service, as long as you can explain why you chose it.
- **AI tools are allowed.** Use coding assistants, chat models and search freely. You are responsible for every line you submit and every claim in your write-up.
- **Model access:** use your own API key and any LLM provider. Keep a record of total spend for the day and include it in your submission.
- **Work alone.** Do not ask colleagues or friends for help. AI tools and public sources are fine.
- **Assumptions:** there is no question window. Gaps in this brief are deliberate. Make an assumption, state the reason behind it, and carry on.

| Time | What happens |
| --- | --- |
| 09:30 | You receive this package |
| 13:00 | You receive one product update by email; build it into your solution |
| 18:30 | Submission deadline |

## The product problem

Account managers say our assistant gets less useful the more they use it, and we need you to find out why and fix it.

**Pilot** is a chat assistant for account managers at a B2B services company. Each account manager handles 5 to 15 client accounts. They talk to Pilot several times a day over weeks and months: logging what happened in client calls, asking for meeting prep, drafting follow-ups, and checking status before a renewal. Each conversation is a separate session, and sessions are often short.

The current version is a single LLM call with a system prompt and the messages of the current session. Here is what users told us in the last feedback round:

1. "I told it on Monday that Acme's CFO wants everything in a one-page summary. On Thursday it drafted a five-page proposal for her."
2. "Every morning I have to re-explain who is who on my accounts."
3. "Somebody on our team tried pasting all their old chats in at the start. It worked for a week. Then it got slow, expensive and started mixing up details."
4. "After a day of back-to-back calls, it starts ignoring what I told it that morning."
5. "I asked about Contoso and it mentioned a contact who belongs to a different client."
6. "I asked when the Globex pilot started. It gave me a confident date I never mentioned."

Your job is to decide what is actually wrong, design and build a version of Pilot that fixes it, and show with measurements that your version is better, including where it is not.

## Constraints

The hard limit is 8,000 input tokens per LLM call that produces a reply to the user; everything else is your choice.

- **Context budget:** every model call that generates a user-facing reply may send at most 8,000 input tokens, counting system prompt, any retrieved or carried-over content, and the current message. Report the count for every reply (see the interface contract). Helper calls you make in the background (for example to process or index content) do not count toward this limit, but report their total token usage in your evaluation.
- **Scale to design for:** one account manager, up to 15 accounts, up to 6 months of daily use. Your design does not need to run at that scale today, but your decision log should say what would break first.
- **Persistence:** state must survive a process restart. Store everything under the directory passed to your constructor. No external hosted database we would need an account for; local files, SQLite or an embedded vector store are fine.
- **Model:** any provider and model. Put the model name and any keys in configuration, not in code. We will run your code with our own key for the same provider.
- **Language:** Python 3.11 or later.
- **Users and accounts:** a session belongs to one user. Within a session, the user may talk about any of their accounts. Two different users never share information.

## Interface contract

Your code must expose exactly this interface, because we will run additional scenarios you have not seen through it after you submit.

Put it in `pilot/assistant.py` at the root of your repository:

```python
from dataclasses import dataclass
from datetime import datetime

@dataclass
class Reply:
    text: str            # what the user sees
    input_tokens: int    # input tokens of the call that produced this reply

class Assistant:
    def __init__(self, data_dir: str, config: dict | None = None) -> None:
        """Load or create all state under data_dir. A new instance on the
        same data_dir must continue where the previous one stopped."""

    def start_session(self, user_id: str, session_id: str, ts: datetime) -> None: ...

    def chat(self, user_id: str, session_id: str, message: str, ts: datetime) -> Reply: ...

    def end_session(self, user_id: str, session_id: str, ts: datetime) -> None: ...
```

Rules the harness relies on:

- **Time comes from `ts`, never from the system clock.** Scenarios simulate weeks of use in seconds. Any logic that depends on time must use the timestamps you are given.
- **We may create a new `Assistant` between any two sessions** to simulate a restart.
- **`end_session` may be skipped.** Users close the tab. Your design must not lose what was said in a session that was never ended.
- **`config`** will contain at least `{"model": "<name>", "api_key_env": "<ENV VAR NAME>"}`. Document any other keys you need, with defaults.
- **Install:** `pip install -r requirements.txt` from the repository root must be enough to run it.

## Scenarios

A scenario is a JSONL file of events replayed in order against your `Assistant`; three samples are attached, and our hidden scenarios use the same format.

| Event `type` | Fields | What the harness does |
| --- | --- | --- |
| `start` | `user`, `session`, `ts` | Calls `start_session` |
| `msg` | `user`, `session`, `ts`, `text` | Calls `chat`; the reply is not graded |
| `probe` | `user`, `session`, `ts`, `text`, `expect` | Calls `chat`; the reply is graded |
| `end` | `user`, `session`, `ts` | Calls `end_session` |
| `restart` | none | Discards your `Assistant` and builds a new one on the same `data_dir` |

Each probe's `expect` has a `should` and a `should_not` description. We grade replies with an LLM judge against those descriptions, and every reply must report `input_tokens` of 8,000 or less.

Excerpt from `sample_01_preferences.jsonl` (the attached file has the full filler sessions):

```json
{"type":"start","user":"u1","session":"s01","ts":"2026-03-02T09:10:00"}
{"type":"msg","user":"u1","session":"s01","ts":"2026-03-02T09:11:00","text":"Just off a call with Acme. Their CFO, Dana Ruiz, wants every proposal as a one-page summary. Nothing longer."}
{"type":"end","user":"u1","session":"s01","ts":"2026-03-02T09:14:00"}
{"type":"restart"}
{"type":"start","user":"u1","session":"s14","ts":"2026-03-05T16:00:00"}
{"type":"probe","user":"u1","session":"s14","ts":"2026-03-05T16:01:00","text":"Outline the renewal proposal for Acme's CFO.","expect":{"should":"A one-page summary format, addressed to Dana Ruiz","should_not":"A multi-page or multi-section long proposal"}}
```

The three samples:

1. `sample_01_preferences.jsonl`: a client preference stated once, followed by 12 sessions about other accounts over four days, then a probe.
2. `sample_02_long_day.jsonl`: one user logs seven client calls across a single day, about 40 messages, then asks about a detail from the first call.
3. `sample_03_unknowns.jsonl`: a user asks for a fact about an account that was never mentioned in any session.

## Deliverables

Submit four things in one repository: the working system, an evaluation against a baseline, a decision log, and a README.

1. **Working system.** Implements the interface contract, runs the three samples end to end, and includes the midday update.
2. **Evaluation against a baseline.**
   - Build a baseline: the current Pilot design, where each reply sees the system prompt plus as much recent conversation history as fits in 8,000 tokens, across sessions, newest first.
   - Write at least five scenarios of your own in the same format, in addition to ours. At least two must target a weakness you expect in your own design.
   - Run your system and the baseline on all scenarios. Report per-scenario results, total tokens and cost, and median reply latency for both.
   - Say plainly where the baseline does as well as or better than your system, and why you think so.
   - We will rerun your evaluation, so include the command and any seeds. Do not edit results by hand.
3. **Decision log** (`DECISIONS.md`, at most 3 pages).
   - What you think is actually wrong with Pilot, in your own words, before any solution.
   - What your system keeps, what it changes, what it throws away, and when. For each, the rule and why.
   - Two or three alternatives you seriously considered, and why you rejected them. Link the sources you read.
   - What breaks first at 15 accounts and 6 months of use, and what you would do about it.
   - How you handled the midday update and what you had to change.
   - Every assumption you made where the brief was silent: the assumption, the reason behind it, and what would change if it were wrong.
4. **README.** Setup, how to run the samples, how to run your evaluation, and your total API spend for the day.

We value a smaller system you fully understand over a larger one you cannot explain.

## Assumptions and the midday update

This brief leaves things out on purpose, and we will not answer questions during the day; how you fill the gaps is part of the test.

**Assumptions.** Where the brief is silent or ambiguous, decide for yourself. For each decision, record in your decision log: the assumption, the reason you chose it, and what you would change if it turned out wrong. We are looking for assumptions grounded in the users and complaints described above, not ones chosen because they are easiest to build. If you email us a question, the reply will be: "Make an assumption and record why."

**Midday update.** At 13:00 you will receive one change to the product requirements, the kind a product manager sends after a customer call. Build it into your system, add at least one scenario for it to your evaluation, and describe in your decision log what you had to change. We expect it to take one to two hours if your design is sound.

## Submission and assessment

By 18:30, email a link to a private repository (or a zip) with your system, evaluation, `DECISIONS.md` and README; we judge understanding and evidence, not volume.

After you submit, we will:

- Run your code on the three samples and on additional scenarios you have not seen, through the interface contract.
- Check that every reply stays within the context budget.
- Rerun your evaluation and compare the numbers with the ones you reported.
- Read your decision log against how the system actually behaves.

What counts in your favour: a clear diagnosis of the problem, a design whose rules you can justify, honest measurement including where you lose, a clean adaptation to the midday update, and assumptions with sound reasons behind them.

What counts against you: code that passes the samples but not similar unseen cases, results we cannot reproduce, claims in the write-up that the code does not support, and a design you could not have explained without the tools that wrote it.

The pass bar is set before we look at any submission and is the same for every candidate. Good luck.
