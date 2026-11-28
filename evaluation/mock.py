"""Explicitly non-evaluative provider for offline plumbing checks."""
import json
from types import SimpleNamespace as NS
from unittest.mock import patch

from pilot.llm.client import ResponsesClient


class MockProvider:
    def __init__(self):
        self.responses = NS(input_tokens=NS(count=self.count), create=self.create)

    def count(self, **kwargs):
        return NS(input_tokens=100)

    def create(self, **kwargs):
        if 'text' in kwargs:
            name = kwargs['text']['format']['name']
            if name == 'ExtractionResponse':
                text = json.dumps({'analysis': None, 'memories': []})
            elif name == 'Verdict':
                text = json.dumps({'required_satisfied': None, 'prohibited_occurred': None, 'unsupported_claims': None, 'justification': 'Mock provider: not assessed.'})
            else:
                raise ValueError('Unexpected mock schema')
        else:
            text = 'MOCK RESPONSE — not an evaluated answer.'
        return NS(usage=NS(input_tokens=100, output_tokens=10, input_tokens_details=NS(cached_tokens=0)), status='completed', output=[], output_text=text)


def client_factory(path, config):
    return ResponsesClient(str(path), config, client=MockProvider(), sleep=lambda _: None)


def mock_assistants():
    from contextlib import ExitStack
    stack = ExitStack()
    stack.enter_context(patch('pilot.assistant.ResponsesClient', client_factory))
    stack.enter_context(patch('baseline.assistant.ResponsesClient', client_factory))
    return stack
