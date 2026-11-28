"""Conservative per-provider-attempt reservations for an evaluation run."""
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
from pathlib import Path


class BudgetError(Exception):
    pass


def amount(value):
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise BudgetError("A finite non-negative amount is required") from exc
    if not result.is_finite() or result < 0:
        raise BudgetError("A finite non-negative amount is required")
    return result


def _key(params):
    payload = {k: v for k, v in params.items() if k not in ("store", "max_output_tokens")}
    return sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


class SpendingGuard:
    """Hold worst-case reservations even after failure or timeout; never refund."""
    def __init__(self, path, maximum, count_request_max, input_margin, max_input_tokens, purpose_limits=None):
        self.path = Path(path)
        self.maximum = amount(maximum)
        self.count_request_max = amount(count_request_max)
        if type(input_margin) is not int or input_margin < 1 or type(max_input_tokens) is not int or max_input_tokens < 1:
            raise BudgetError("Positive input margin and max input tokens required")
        self.margin, self.max_input = input_margin, max_input_tokens
        self.purpose_limits = dict(purpose_limits or {})
        if any(type(v) is not int or v < 1 or v > self.max_input for v in self.purpose_limits.values()):
            raise BudgetError("Purpose input bounds must be positive and within the global limit")
        self.reserved = Decimal(0)
        self.counts = {}
        self.reservations = []
        self.stopped = False
        self._save()

    def _save(self):
        temp = self.path.with_suffix('.tmp')
        temp.write_text(json.dumps({"maximum": str(self.maximum), "reserved": str(self.reserved), "reservations": self.reservations, "stopped": self.stopped}, indent=2))
        temp.replace(self.path)

    def before(self, config, purpose, params):
        if self.stopped:
            raise BudgetError("Budget guard is stopped")
        if config.pricing is None:
            raise BudgetError("Unknown model pricing")
        if purpose == "token_counting":
            cost = self.count_request_max
            max_tokens = None
        else:
            count = self.counts.get(_key(params))
            output = params.get("max_output_tokens")
            if count is None or type(output) is not int or output < 1:
                raise BudgetError("No matching provider count or output bound")
            max_tokens = count + self.margin
            if max_tokens > self.purpose_limits.get(purpose, self.max_input):
                raise BudgetError("Request exceeds configured purpose input bound")
            cost = (max_tokens * max(config.pricing.input, config.pricing.cached_input) + output * config.pricing.output) / Decimal(1000000)
        if self.reserved + cost > self.maximum:
            raise BudgetError("Evaluation budget exhausted before provider request")
        self.reserved += cost
        self.reservations.append({"purpose": purpose, "maximum": str(cost), "input_bound": max_tokens})
        self._save()

    def after(self, config, purpose, params, response):
        if purpose == "token_counting":
            count = getattr(response, "input_tokens", None)
            if type(count) is not int or count < 0 or count + self.margin > self.max_input:
                self.stopped = True; self._save()
                raise BudgetError("Unknown or excessive provider input count")
            self.counts[_key(params)] = count
        else:
            usage = getattr(response, "usage", None)
            inp, out = getattr(usage, "input_tokens", None), getattr(usage, "output_tokens", None)
            if type(inp) is not int or type(out) is not int or inp < 0 or out < 0 or inp > self.reservations[-1]["input_bound"] or out > params["max_output_tokens"]:
                self.stopped = True; self._save()
                raise BudgetError("Unknown usage or provider usage exceeded the reserved bound")
