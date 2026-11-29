"""Offline evidence-flow check; not a provider token count or answer evaluation."""
import json
from datetime import timedelta
from pathlib import Path
from test_assistant_integration import env, generation_context, T


def test_revised_history_reaches_retrieval_context(env):
    events = [json.loads(line) for line in Path('scenarios/compact_pressure/03_development_revised.jsonl').read_text().splitlines()]
    prior = [event['text'] for event in events if event['type'] == 'msg']
    question = next(event['text'] for event in events if event['type'] == 'probe')
    make, provider, _ = env
    assistant = make(); assistant.start_session('u', 's', T)
    for i, text in enumerate(prior):
        assistant._store.add_message('u', 's', 'user', text, T + timedelta(seconds=i), processing_status='processed')
    provider.add([], intent='question', topics=['executive', 'briefing'])
    reply = assistant.chat('u', 's', question, T + timedelta(days=1))
    evidence = json.dumps(generation_context(provider)['evidence'])
    assert assistant._last_full_history is None
    assert 'Ardent contact Mira now prefers an executive briefing summary with two pages.' in evidence
    assert reply.input_tokens <= 8000
