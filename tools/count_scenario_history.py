"""Opt-in OpenAI input-token counts only; performs no generation or extraction."""
import argparse
from datetime import datetime, timezone
import json
from types import SimpleNamespace
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from baseline.assistant import INSTRUCTIONS as BASELINE_INSTRUCTIONS
from pilot.context.history import INSTRUCTIONS as PILOT_INSTRUCTIONS, full_history_content


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('scenario')
    parser.add_argument('--model', required=True)
    parser.add_argument('--verify-free-counts', action='store_true', required=True,
                        help='Explicitly opt into OpenAI input-token counting requests')
    args = parser.parse_args()
    events = [json.loads(line) for line in Path(args.scenario).read_text().splitlines() if line.strip()]
    probe_index = next(i for i, e in enumerate(events) if e['type'] == 'probe')
    probe = events[probe_index]
    prior = [e for e in events[:probe_index] if e['type'] == 'msg' and e['user'] == probe['user']]
    def stamp(value):
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
        return (parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).isoformat(timespec='microseconds')
    baseline = [{'role':'user', 'content':json.dumps({'timestamp':stamp(e['ts']), 'content':e['text']}, ensure_ascii=False, separators=(',', ':'))} for e in prior]
    baseline.append({'role':'user', 'content':probe['text']})
    history = [SimpleNamespace(message_id=i+1, role='user', timestamp=datetime.fromisoformat(stamp(e['ts'])), content=e['text']) for i,e in enumerate(prior)]
    pilot = [{'role':'user','content':full_history_content(probe['text'], list(reversed(history)))}]
    load_dotenv(override=False)
    client = OpenAI(max_retries=0)
    counts = {}
    for name, instructions, inputs in [('baseline_user_only', BASELINE_INSTRUCTIONS, baseline), ('pilot_user_only', PILOT_INSTRUCTIONS, pilot)]:
        counts[name] = client.responses.input_tokens.count(model=args.model, instructions=instructions, input=inputs, truncation='disabled').input_tokens
    print(json.dumps({'scenario':str(args.scenario), 'model':args.model, 'counts':counts,
                      'note':'User turns only; live assistant replies are not yet known. No generation was called.'}, indent=2))


if __name__ == '__main__':
    main()
