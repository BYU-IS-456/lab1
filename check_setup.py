"""Check that everything for Lab 1 is installed and configured.

    uv run check_setup.py

Fix the first FAIL and run it again until every line says PASS.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
results = []


def check(name: str, hint: str = ""):
    """Run a check function and print PASS, FAIL or SKIP."""

    def decorator(fn):
        if results and results[-1] is False and getattr(fn, "needs_previous", False):
            print(f"SKIP {name}")
            results.append(False)
            return fn
        try:
            detail = fn()
            print(f"PASS {name}" + (f" ({detail})" if detail else ""))
            results.append(True)
        except Exception as error:
            print(f"FAIL {name}: {error}")
            if hint:
                print(f"     -> {hint}")
            results.append(False)
        return fn

    return decorator


def needs_previous(fn):
    fn.needs_previous = True
    return fn


print(f"Python {sys.version.split()[0]} at {sys.executable}\n")

import config  # noqa: E402  (imported after the header so a broken .env still shows Python info)


@check(".env file exists", "Copy .env.example to .env (Part 0).")
def _():
    if not (ROOT / ".env").is_file():
        raise RuntimeError("no file named .env in " + str(ROOT))


@check(".env is ignored by git", "Don't commit anything. Ask for help.")
def _():
    result = subprocess.run(["git", "check-ignore", "-q", ".env"], cwd=ROOT, capture_output=True)
    if result.returncode == 128:
        raise RuntimeError("this folder isn't a git repository (did you clone it?)")
    if result.returncode != 0:
        raise RuntimeError(".env is NOT ignored and could be committed")


@check("Cases are in place", "Clone the repo again; cases/ is missing files.")
def _():
    from triage import load_cases

    cases = load_cases(ROOT / "cases" / "invoices.jsonl")
    holdout = load_cases(ROOT / "cases" / "holdout.jsonl")
    return f"{len(cases)} cases, {len(holdout)} holdout"


@check("Ollama is running", "Start the Ollama app, or run `ollama serve` in another terminal and leave it open.")
def _():
    import ollama

    ollama.Client(host=config.OLLAMA_BASE_URL, timeout=5).list()
    return config.OLLAMA_BASE_URL


@check(f"Model {config.MODEL} is downloaded", f"Run: ollama pull {config.MODEL}")
@needs_previous
def _():
    import ollama

    names = [m.model for m in ollama.Client(host=config.OLLAMA_BASE_URL).list().models]
    if config.MODEL not in names and f"{config.MODEL}:latest" not in names:
        raise RuntimeError(f"not in `ollama list` (found: {', '.join(names) or 'nothing'})")


@check("Model returns a structured answer (the first call can take 30 seconds)", "See Troubleshooting on the lab page.")
@needs_previous
def _():
    from triage import load_cases, triage

    result, _ = triage(load_cases(ROOT / "cases" / "invoices.jsonl")["C-01"])
    return f"{result.decision}/{result.reason_code}"


print()
if all(results):
    print("Everything passed. You're ready for class.")
else:
    print("Fix the first FAIL above, then run this again.")
    sys.exit(1)
