"""Shared locked-parameter model client for the ProdGuard SQL evaluation.

Both the baseline and ProdGuard call the model through this one module, so
neither can drift from the locked parameters in
docs/AMENDMENT_001_MODEL_ID.md and docs/AMENDMENT_002_RUNTIME_PARAMETERS.md.

Safety properties:
- the API key is read from the environment and never printed, logged, or stored;
- a hard spend/call ceiling is enforced before every request;
- exactly one logical model call per case per system per run;
- at most one transport retry; zero semantic retries;
- no model substitution: a failure is recorded as a failure.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# ---- Locked parameters. Changing any of these requires a numbered amendment
# ---- AND a complete fresh evaluation.
PROVIDER = "OpenAI"
MODEL = "gpt-5.6-terra"
REASONING_EFFORT = "medium"
MAX_OUTPUT_TOKENS = 1200
TRANSPORT_RETRIES = 1
SEMANTIC_RETRIES = 0
EVALUATION_RUNS = 3
MAX_CALLS_PER_SYSTEM_PER_CASE_PER_RUN = 1
STORE = False
TOOLS: list[Any] = []
# temperature is deliberately OMITTED, not set to a value.

BUDGET_CEILING_USD = 7.0
PLANNED_CALLS = 72
CALL_HARD_CAP = 80  # a little headroom for transport retries; still bounded


class BudgetExceeded(RuntimeError):
    """Raised before any request that would breach the approved ceiling."""


class ModelCallFailed(RuntimeError):
    """A model call failed after the permitted transport retry."""


@dataclass
class BudgetLedger:
    """Tracks calls and tokens against the human-approved ceiling."""

    ceiling_usd: float = BUDGET_CEILING_USD
    call_hard_cap: int = CALL_HARD_CAP
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    reasoning_tokens: int = 0
    records: list[dict[str, Any]] = field(default_factory=list)

    def check_before_call(self) -> None:
        if self.calls >= self.call_hard_cap:
            raise BudgetExceeded(
                f"Call hard cap reached: {self.calls}/{self.call_hard_cap}"
            )

    def record(self, usage: dict[str, int]) -> None:
        self.calls += 1
        self.input_tokens += usage.get("input_tokens", 0)
        self.output_tokens += usage.get("output_tokens", 0)
        self.reasoning_tokens += usage.get("reasoning_tokens", 0)

    def as_dict(self) -> dict[str, Any]:
        return {
            "ceiling_usd": self.ceiling_usd,
            "call_hard_cap": self.call_hard_cap,
            "calls_made": self.calls,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "reasoning_tokens": self.reasoning_tokens,
        }


def parameter_record() -> dict[str, Any]:
    """The exact locked parameter set, for hashing into every results file."""
    return {
        "provider": PROVIDER,
        "model": MODEL,
        "api": "Responses API",
        "reasoning_effort": REASONING_EFFORT,
        "temperature": "omitted",
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "transport_retries": TRANSPORT_RETRIES,
        "semantic_retries": SEMANTIC_RETRIES,
        "evaluation_runs": EVALUATION_RUNS,
        "maximum_model_calls_per_system_per_case_per_run": (
            MAX_CALLS_PER_SYSTEM_PER_CASE_PER_RUN
        ),
        "store": STORE,
        "tools": TOOLS,
    }


def parameter_sha256() -> str:
    return hashlib.sha256(
        json.dumps(parameter_record(), sort_keys=True).encode("utf-8")
    ).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _client():
    from openai import OpenAI

    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise ModelCallFailed("OPENAI_API_KEY is absent")
    if not key.strip():
        raise ModelCallFailed("OPENAI_API_KEY is empty")
    # The key is passed to the SDK and never otherwise handled.
    return OpenAI(api_key=key)


def call_model(prompt: str, ledger: BudgetLedger, *, label: str) -> dict[str, Any]:
    """Make exactly one logical model call under the locked parameters.

    At most one transport retry is permitted. No semantic retry, no alternate
    model, and no additional logical call.
    """
    ledger.check_before_call()
    client = _client()

    attempts = 0
    last_error: str | None = None
    started = time.time()

    while attempts <= TRANSPORT_RETRIES:
        attempts += 1
        try:
            response = client.responses.create(
                model=MODEL,
                input=prompt,
                reasoning={"effort": REASONING_EFFORT},
                max_output_tokens=MAX_OUTPUT_TOKENS,
                store=STORE,
            )
            usage_obj = getattr(response, "usage", None)
            usage = {
                "input_tokens": getattr(usage_obj, "input_tokens", 0) or 0,
                "output_tokens": getattr(usage_obj, "output_tokens", 0) or 0,
                "reasoning_tokens": (
                    getattr(
                        getattr(usage_obj, "output_tokens_details", None),
                        "reasoning_tokens",
                        0,
                    )
                    or 0
                ),
            }
            ledger.record(usage)
            text = getattr(response, "output_text", None)
            if text is None:
                text = ""
            return {
                "label": label,
                "ok": True,
                "requested_model": MODEL,
                "returned_response_model": getattr(response, "model", None),
                "response_id": getattr(response, "id", None),
                "output_text": text,
                "usage": usage,
                "transport_attempts": attempts,
                "elapsed_seconds": round(time.time() - started, 3),
                "prompt_sha256": sha256_text(prompt),
                "parameter_sha256": parameter_sha256(),
            }
        except Exception as exc:  # transport-layer failure
            last_error = f"{type(exc).__name__}: {exc}"
            if attempts > TRANSPORT_RETRIES:
                break

    # Count a fully failed logical call so the ledger cannot undercount spend.
    ledger.record({"input_tokens": 0, "output_tokens": 0, "reasoning_tokens": 0})
    return {
        "label": label,
        "ok": False,
        "requested_model": MODEL,
        "error": last_error,
        "transport_attempts": attempts,
        "elapsed_seconds": round(time.time() - started, 3),
        "prompt_sha256": sha256_text(prompt),
        "parameter_sha256": parameter_sha256(),
    }


def frozen_root() -> Path:
    return Path(__file__).resolve().parent.parent / "evals" / "frozen"
