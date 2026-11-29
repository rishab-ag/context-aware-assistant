"""Dry-run by default; live calls require explicit opt-in and bounded prices."""
import argparse
from contextlib import nullcontext
from decimal import Decimal
import json
from pathlib import Path
from dotenv import load_dotenv

from pilot.llm.client import LLMConfig, Pricing, ResponsesClient
from evaluation.budget import BudgetError, SpendingGuard, amount
from evaluation.estimate import estimate
from evaluation.judge import Judge, JUDGE_RUBRIC_VERSION
from evaluation.compatibility import baseline_fingerprint
from evaluation.mock import client_factory, mock_assistants
from evaluation.report import generate
from evaluation.runner import run
from evaluation.scenarios import load_scenario
from pilot.version import IMPLEMENTATION_VERSION, source_fingerprint


def main(argv=None):
    p = argparse.ArgumentParser(description='Pilot scenario evaluation (dry-run by default)')
    sub = p.add_subparsers(dest='command', required=True)
    validate = sub.add_parser('validate'); validate.add_argument('scenarios', nargs='+')
    report = sub.add_parser('report'); report.add_argument('results')
    execute = sub.add_parser('run')
    execute.add_argument('scenarios', nargs='+')
    execute.add_argument('--system', choices=('baseline','proposed','both'), default='both')
    execute.add_argument('--mode', choices=('dry-run','mock','live'), default='dry-run')
    execute.add_argument('--approve-paid', action='store_true', help='Explicit authorization for this paid run')
    execute.add_argument('--output', help='New output directory for mock or live results')
    execute.add_argument('--synthetic-diagnostics', action='store_true', help='Save sensitive evidence diagnostics for synthetic scenarios only')
    execute.add_argument('--model', default='mock-model'); execute.add_argument('--api-key-env', default='OPENAI_API_KEY')
    execute.add_argument('--input-price'); execute.add_argument('--cached-input-price'); execute.add_argument('--output-price')
    execute.add_argument('--count-request-max', default='0', help='OpenAI Responses input-token counting charge bound (USD per request; defaults to 0)')
    execute.add_argument('--budget', help='Maximum reserved spend in configured currency')
    execute.add_argument('--max-input', type=int, default=100000)
    execute.add_argument('--input-margin', type=int, default=1024)
    execute.add_argument('--generation-input-limit', type=int)
    execute.add_argument('--extraction-input-limit', type=int)
    execute.add_argument('--judge-input-limit', type=int)
    execute.add_argument('--max-output', type=int, default=1024)
    execute.add_argument('--helper-max-output', type=int, default=512)
    execute.add_argument('--max-retries', type=int, default=0)
    args = p.parse_args(argv)
    if args.command == 'report':
        generate(args.results); return 0
    scenarios = [load_scenario(path) for path in args.scenarios]
    if len({s['name'] for s in scenarios}) != len(scenarios):
        p.error('Scenario filenames must be unique')
    if args.command == 'validate':
        print(json.dumps([{'name': s['name'], 'sha256': s['sha256'], 'events': len(s['events'])} for s in scenarios], indent=2)); return 0
    systems = ['baseline', 'proposed'] if args.system == 'both' else [args.system]
    purpose_limits = {k: v for k, v in {'generation': args.generation_input_limit, 'extraction': args.extraction_input_limit, 'evaluation': args.judge_input_limit}.items() if v is not None}
    values = [args.input_price, args.cached_input_price, args.output_price, args.count_request_max]
    cost = None
    if all(v is not None for v in values):
        Pricing(args.input_price, args.cached_input_price, args.output_price)
        cost = estimate(scenarios, systems, input_rate=args.input_price, output_rate=args.output_price,
                        count_cost=args.count_request_max, cached_input_rate=args.cached_input_price, max_input=args.max_input, max_output=args.max_output, max_retries=args.max_retries, purpose_limits=purpose_limits, helper_max_output=args.helper_max_output)
    elif any(v is not None for v in values[:3]):
        p.error('All input, cached-input, output and count-request prices are required together')
    if args.mode == 'dry-run':
        print(json.dumps({'mode': 'dry-run', 'systems': systems, 'scenarios': [s['name'] for s in scenarios], 'estimate': cost or 'unknown: pricing bounds not provided'}, indent=2)); return 0
    if not args.output: p.error('--output must name a new directory')
    if args.mode == 'live':
        if not args.approve_paid: p.error('Live execution requires explicit --approve-paid')
        if cost is None or args.budget is None: p.error('Live execution requires budget and all price bounds')
        if amount(args.budget) > Decimal('5'):
            p.error('The evaluation budget cannot exceed the $5 project ceiling')
        if Decimal(cost['estimated_maximum']) > amount(args.budget): p.error('Estimated maximum exceeds the budget; reduce scope or explicitly revise the budget')
    elif args.approve_paid:
        p.error('--approve-paid is only for live mode')
    if args.mode == 'live':
        load_dotenv(override=False)
    pricing = Pricing(args.input_price, args.cached_input_price, args.output_price) if cost else None
    llm_config = LLMConfig(args.model, args.api_key_env, max_output_tokens=args.max_output, helper_max_output_tokens=args.helper_max_output, max_retries=args.max_retries, pricing=pricing)
    config = {'synthetic_diagnostics': args.synthetic_diagnostics, 'model': args.model, 'api_key_env': args.api_key_env, 'max_output_tokens': args.max_output, 'helper_max_output_tokens': args.helper_max_output, 'max_retries': args.max_retries, 'purpose_input_limits': purpose_limits, 'pricing': pricing}
    manifest = {'baseline_compatibility': baseline_fingerprint(), 'judge_rubric_version': JUDGE_RUBRIC_VERSION, 'synthetic_diagnostics': args.synthetic_diagnostics, 'implementation_version': IMPLEMENTATION_VERSION, 'source_sha256': source_fingerprint(), 'mode': args.mode, 'systems': systems, 'model': args.model, 'api_key_env': args.api_key_env,
                'max_output_tokens': args.max_output, 'helper_max_output_tokens': args.helper_max_output, 'reasoning_effort': 'provider_default', 'max_input_tokens': args.max_input, 'input_margin': args.input_margin,
                'max_retries': args.max_retries, 'purpose_input_limits': purpose_limits, 'pricing': {'input': args.input_price, 'cached_input': args.cached_input_price, 'output': args.output_price, 'count_request_max': args.count_request_max},
                'budget': args.budget, 'estimate': cost, 'seed': None, 'scenarios': [{'name': s['name'], 'sha256': s['sha256']} for s in scenarios]}
    judge = lambda path: Judge(client_factory(path, llm_config) if args.mode == 'mock' else ResponsesClient(str(path), llm_config))
    guard = (lambda path: SpendingGuard(path, args.budget, args.count_request_max, args.input_margin, args.max_input, purpose_limits)) if args.mode == 'live' else None
    with mock_assistants() if args.mode == 'mock' else nullcontext():
        result = run(scenarios, systems, args.output, config, judge, mode=args.mode, guard=guard, manifest=manifest, approved=args.approve_paid)
    generate(Path(args.output) / 'results.json')
    print(json.dumps({'mode': args.mode, 'status': result['status'], 'output': args.output, 'estimate': cost, 'failure': result.get('failure')}, indent=2))
    return 0 if result['status'] == 'complete' else 2


if __name__ == '__main__':
    raise SystemExit(main())
