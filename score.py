"""Run every case in a test set through the model and score the results.

    uv run score.py --check                      # check tests/my_tests.csv, no model calls
    uv run score.py --verify                     # after 2b: compare your labels with the instructor's
    uv run score.py --note "baseline"            # score your test set and log the run
    uv run score.py --facts --note "..."         # add values computed in Python to each case
    uv run score.py --think --note "..."         # let the model think first (slower)
    uv run score.py --holdout --note "holdout"   # score the 20 cases you haven't seen
    uv run score.py --export chatgpt_prompt.txt  # write your prompt and cases as one message
    uv run score.py --answers chatgpt_answers.json --note "ChatGPT"

Every scoring run adds a row to runs.csv.
"""

import argparse
import csv
import hashlib
import json
import sys
import time
from datetime import datetime
from pathlib import Path

from pydantic import ValidationError

import config
from triage import ROOT, SYSTEM_PROMPT, Triage, add_facts, load_cases, triage

TESTS = ROOT / "tests" / "my_tests.csv"
RUNS = ROOT / "runs.csv"
REQUIRED = [f"C-{n:02d}" for n in range(1, 21)]  # the test set: the first 20 cases
DECISION_FOR = {  # each reason code belongs to exactly one decision
    "ok": "pay",
    "no_po": "hold",
    "not_received": "hold",
    "over_tolerance": "hold",
    "duplicate": "hold",
    "vendor_pending": "hold",
    "vendor_inactive": "escalate",
    "bank_change": "escalate",
}


def load_my_tests() -> list[dict]:
    """Read tests/my_tests.csv into [{'case': ..., 'decision': ..., 'reason_code': ...}], or stop with the problems."""
    cases = load_cases(ROOT / "cases" / "invoices.jsonl")
    problems, tests, seen = [], [], set()
    with open(TESTS, newline="") as f:
        rows = list(csv.DictReader(f))
    for line, row in enumerate(rows, start=2):
        if not any((value or "").strip() for value in row.values()):
            continue  # a blank line
        case_id = (row.get("id") or "").strip()
        decision = (row.get("expected_decision") or "").strip()
        reason = (row.get("expected_reason") or "").strip()
        if case_id in cases and not decision and not reason:
            continue  # not labelled yet; reported below
        if case_id not in cases:
            problems.append(f"line {line}: case id {case_id!r} doesn't exist (ids look like C-07)")
        elif case_id in seen:
            problems.append(f"line {line}: {case_id} is listed twice")
        elif reason not in DECISION_FOR:
            problems.append(f"line {line}: {reason!r} isn't a reason code (use one of: {', '.join(DECISION_FOR)})")
        elif decision != DECISION_FOR[reason]:
            problems.append(f"line {line}: reason {reason} goes with decision {DECISION_FOR[reason]}, not {decision!r}")
        else:
            tests.append({"case": cases[case_id], "decision": decision, "reason_code": reason})
        seen.add(case_id)

    unlabelled = [case_id for case_id in REQUIRED if case_id not in seen]
    if unlabelled:
        problems.append("not labelled yet: " + ", ".join(unlabelled))
    missing = [reason for reason in DECISION_FOR if reason not in {test["reason_code"] for test in tests}]
    if missing and not problems:  # only meaningful once every case has a valid label
        problems.append("each reason code fits at least one of these cases, but you never used: " + ", ".join(missing))

    if problems:
        print(f"Problems in {TESTS.relative_to(ROOT)}:")
        for problem in problems:
            print("  - " + problem)
        sys.exit(1)
    return tests


def digest(case_id: str, field: str, value: str) -> str:
    return hashlib.sha256(f"is456-lab1|{case_id}|{field}|{value}".encode()).hexdigest()[:16]


def verify(tests: list[dict]) -> None:
    """Say which labels differ from the instructor's, without saying what the instructor's are."""
    check = json.loads((ROOT / "cases" / "label_check.json").read_text())
    differ = []
    for test in tests:
        case_id = test["case"]["id"]
        decision_digest, reason_digest = check[case_id]
        if digest(case_id, "decision", test["decision"]) != decision_digest:
            differ.append(f"{case_id}  different decision")
        elif digest(case_id, "reason", test["reason_code"]) != reason_digest:
            differ.append(f"{case_id}  same decision, different reason")
    print(f"Your labels match the instructor's on {len(tests) - len(differ)} of {len(tests)} cases.")
    if differ:
        print("\n".join("  " + line for line in differ))
        print("\nReread the policy for each one. The instructor's answers aren't shown: deciding is the exercise.")


def load_holdout() -> list[dict]:
    tests = []
    for case in load_cases(ROOT / "cases" / "holdout.jsonl").values():
        expected = case.pop("expected")  # the model must never see the answer
        tests.append({"case": case, **expected})
    return tests


def export(tests: list[dict], path: Path, facts: bool) -> None:
    """Write the system prompt and every case as one message to paste into a chat app."""
    cases = [add_facts(test["case"]) if facts else test["case"] for test in tests]
    text = (
        SYSTEM_PROMPT.strip()
        + "\n\nBelow are "
        + str(len(cases))
        + " invoice cases as a JSON list. Triage each one separately.\n"
        + "Reply with ONLY a JSON list, one object per case, in the same order, and nothing else. Each object has:\n"
        + '  "id": the case id\n'
        + '  "decision": one of "pay", "hold", "escalate"\n'
        + '  "reason_code": one of ' + ", ".join(f'"{reason}"' for reason in DECISION_FOR) + "\n"
        + '  "explanation": one sentence\n\n'
        + json.dumps(cases, indent=1)
        + "\n"
    )
    path.write_text(text)
    print(f"Wrote {path} ({len(cases)} cases, {len(text):,} characters). Paste its contents into a new chat.")


def load_answers(path: Path) -> dict:
    """Read answers pasted from a chat app: a JSON list of {id, decision, reason_code, explanation}."""
    text = path.read_text().strip()
    if text.startswith("```"):  # forgive a pasted code fence
        text = "\n".join(line for line in text.splitlines() if not line.startswith("```"))
    try:
        answers = json.loads(text)
    except json.JSONDecodeError as error:
        sys.exit(f"{path} isn't valid JSON ({error}). It must contain only the JSON list.")
    return {answer.get("id"): answer for answer in answers}


def main() -> None:
    parser = argparse.ArgumentParser(description="Score the model on a test set.")
    parser.add_argument("--check", action="store_true", help="check tests/my_tests.csv and stop")
    parser.add_argument("--verify", action="store_true", help="after 2b: say which of your labels differ from the instructor's")
    parser.add_argument("--note", default="", help="what you changed, recorded in runs.csv")
    parser.add_argument("--facts", action="store_true", help="add values computed in Python to each case")
    parser.add_argument("--think", action="store_true", help="let the model think before it answers (slower)")
    parser.add_argument("--holdout", action="store_true", help="score cases/holdout.jsonl instead of your test set")
    parser.add_argument("--export", metavar="FILE", type=Path, help="write the prompt and cases to FILE and stop")
    parser.add_argument("--answers", metavar="FILE", type=Path, help="score answers pasted from a chat app")
    args = parser.parse_args()
    if args.verify and args.holdout:
        parser.error("--verify checks your test set; the holdout cases already carry their answers")

    tests = load_holdout() if args.holdout else load_my_tests()
    if args.verify:
        verify(tests)
        return
    if args.check:
        print(f"{TESTS.relative_to(ROOT)} looks good: {len(tests)} cases, every reason code covered.")
        return
    if args.export:
        export(tests, args.export, args.facts)
        return

    pasted = load_answers(args.answers) if args.answers else None
    decisions_right = both_right = tokens_in = tokens_out = 0
    start = time.perf_counter()
    for test in tests:
        case_id = test["case"]["id"]
        expected = f"{test['decision']}/{test['reason_code']}"
        try:
            if pasted is not None:
                if case_id not in pasted:
                    raise KeyError("no answer for this case")
                result = Triage.model_validate(pasted[case_id])
            else:
                result, response = triage(test["case"], facts=args.facts, think=args.think)
                tokens_in += response.prompt_eval_count or 0
                tokens_out += response.eval_count or 0
            got = f"{result.decision}/{result.reason_code}"
            decision_ok = result.decision == test["decision"]
            both_ok = decision_ok and result.reason_code == test["reason_code"]
        except (ValidationError, KeyError) as error:
            got = "NO ANSWER" if isinstance(error, KeyError) else "INVALID REPLY"
            decision_ok = both_ok = False
        decisions_right += decision_ok
        both_right += both_ok
        mark = "ok" if both_ok else ("MISS (reason)" if decision_ok else "MISS")
        print(f"{case_id}  expected {expected:<26} got {got:<26} {mark}", flush=True)
    seconds = round(time.perf_counter() - start)

    n = len(tests)
    summary = f"decision {decisions_right}/{n} ({decisions_right / n:.0%})   decision+reason {both_right}/{n} ({both_right / n:.0%})"
    if pasted is None:
        summary += f"   {seconds} s   {tokens_in:,} tokens in   {tokens_out:,} out"
    print("\n" + summary)

    model = f"pasted:{args.answers.name}" if args.answers else config.MODEL
    options = " ".join(
        flag for flag, on in (("facts", args.facts), ("think", args.think), (f"temp={config.TEMPERATURE:g}", pasted is None)) if on
    )
    new_file = not RUNS.exists() or RUNS.stat().st_size == 0
    with open(RUNS, "a", newline="") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["when", "note", "model", "test_set", "cases", "decision_right", "both_right", "seconds", "tokens_in", "tokens_out", "options"])
        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M"), args.note, model, "holdout" if args.holdout else "mine", n,
            decisions_right, both_right, "" if pasted else seconds, "" if pasted else tokens_in, "" if pasted else tokens_out, options,
        ])
    print(f"Logged to {RUNS.name}.")


if __name__ == "__main__":
    main()
