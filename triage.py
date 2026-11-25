"""Ask the model to triage one invoice case and return a decision your code can check.

    uv run triage.py C-01 C-07 C-19
    uv run triage.py C-07 --facts      # add values computed in Python
    uv run triage.py C-07 --think      # let the model think first

The whole model call is triage() below. score.py calls it once per test case.
"""

import argparse
import json
from pathlib import Path
from typing import Literal

import ollama
from pydantic import BaseModel

import config

ROOT = Path(__file__).parent
SYSTEM_PROMPT = (ROOT / "prompt.md").read_text()


class Triage(BaseModel):
    """The shape of the answer we require from the model."""

    decision: Literal["pay", "hold", "escalate"]
    reason_code: Literal[
        "ok", "no_po", "not_received", "over_tolerance", "duplicate", "vendor_pending", "vendor_inactive", "bank_change"
    ]
    explanation: str


def add_facts(case: dict) -> dict:
    """Return a copy of the case with a few values worked out in Python, so the model doesn't have to do the math."""
    invoice, po = case["invoice"], case["po"]
    facts = {"po_required": invoice["amount"] > 2500 and not case["recurring_contract_charge"]}
    if po is not None:
        facts["amount_over_po"] = round(max(invoice["amount"] - po["amount"], 0), 2)
        facts["allowed_variance"] = round(min(0.05 * po["amount"], 500), 2)
        facts["over_allowed_variance"] = facts["amount_over_po"] > facts["allowed_variance"]
    return {**case, "computed_facts": facts}


def triage(case: dict, facts: bool = False, think: bool = False):
    """Send one case to the model. Returns (Triage, response); raises ValidationError if the reply doesn't fit."""
    if facts:
        case = add_facts(case)
    client = ollama.Client(host=config.OLLAMA_BASE_URL)
    response = client.chat(
        model=config.MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},  # prompt.md: the same for every case
            {"role": "user", "content": json.dumps(case, indent=2)},  # one invoice case: different every time
        ],
        format=Triage.model_json_schema(),  # the reply must be JSON in exactly this shape
        options={"temperature": config.TEMPERATURE, "num_ctx": config.NUM_CTX},
        think=think,
    )
    result = Triage.model_validate_json(response.message.content)  # check it really does match
    return result, response


def load_cases(path: Path) -> dict:
    """Read a .jsonl file (one JSON object per line) into a dict keyed by case id."""
    cases = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    return {case["id"]: case for case in cases}


def main() -> None:
    parser = argparse.ArgumentParser(description="Triage one or more invoice cases and print the model's answer.")
    parser.add_argument("ids", nargs="+", help="case ids, e.g. C-01 C-07")
    parser.add_argument("--facts", action="store_true", help="add values computed in Python to each case")
    parser.add_argument("--think", action="store_true", help="let the model think before it answers (slower)")
    args = parser.parse_args()

    cases = load_cases(ROOT / "cases" / "invoices.jsonl")
    for case_id in args.ids:
        if case_id not in cases:
            print(f"{case_id}: no such case in cases/invoices.jsonl")
            continue
        result, response = triage(cases[case_id], facts=args.facts, think=args.think)
        print(f"\n--- {case_id} ({response.prompt_eval_count} tokens in, {response.eval_count} out) ---")
        print(f"decision:    {result.decision}")
        print(f"reason_code: {result.reason_code}")
        print(f"explanation: {result.explanation}")


if __name__ == "__main__":
    main()
