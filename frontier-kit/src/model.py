"""The single seam where a real coding agent gets plugged in.

Both agents call `complete()`. Swap the body for your real agent/model call
once the problem statement tells you what is permitted. Keeping ONE seam means
baseline and advanced are guaranteed to use the same underlying model, so the
measured delta is attributable to the agent architecture rather than to a model
swap. Judges look for exactly this kind of controlled comparison.

The default implementation is a deterministic offline stub so the harness is
runnable and testable before any credentials exist.

Note: the FAQs confirm participants supply their own agent setup -- no keys or
credits are provided -- so token cost is yours and must be reported in the
reproduction guide.
"""
from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass

# Fill in the real per-token rates for whatever you use, so reported cost is
# not a guess. Reproduction guide requires "approximate runtime and cost".
RATE_USD_PER_1K_INPUT = float(os.getenv("RATE_IN", "0.0"))
RATE_USD_PER_1K_OUTPUT = float(os.getenv("RATE_OUT", "0.0"))


@dataclass
class Completion:
    text: str
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0

    @property
    def tokens(self) -> int:
        return self.input_tokens + self.output_tokens


class ModelUnavailable(RuntimeError):
    pass


def estimate_cost(input_tokens: int, output_tokens: int) -> float:
    return (
        input_tokens / 1000 * RATE_USD_PER_1K_INPUT
        + output_tokens / 1000 * RATE_USD_PER_1K_OUTPUT
    )


def _stub_complete(prompt: str, seed: int) -> Completion:
    """Deterministic pseudo-response. Replace with a real call.

    Simulates the empirically common failure shape: an agent that handles the
    stated happy path and is confidently wrong on edge cases.
    """
    digest = hashlib.sha256(f"{seed}:{prompt}".encode()).hexdigest()
    bucket = int(digest[:8], 16) % 100
    if "edge" in prompt.lower() or "failure" in prompt.lower():
        text = "PARTIAL" if bucket < 55 else "OK"
    else:
        text = "OK" if bucket < 88 else "PARTIAL"
    # Rough token proxy so the accounting path is exercised end to end.
    in_tok = max(1, len(prompt) // 4)
    out_tok = max(1, len(text) // 4)
    return Completion(text, in_tok, out_tok, estimate_cost(in_tok, out_tok))


def complete(prompt: str, *, seed: int = 1729, temperature: float = 0.0) -> Completion:
    """Return a model completion for `prompt`.

    TODO(problem-statement): replace with the permitted agent/model call.
    Keep the signature and return type stable so nothing downstream changes.
    """
    if os.getenv("AGENT_API_KEY"):
        raise ModelUnavailable(
            "AGENT_API_KEY is set but no real client is wired up yet. "
            "Implement the real call in src/model.py:complete()."
        )
    return _stub_complete(prompt, seed)
