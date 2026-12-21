# IS 456 Lab 1: Score, don't vibe

Starter code for Lab 1. The instructions are at **<https://www.is456.com/labs/lab1.html>**.

The short version, after Lab 0 works on your laptop:

```bash
uv sync
cp .env.example .env
uv run check_setup.py
```

| File | What it is |
|---|---|
| `config.py` | Reads the settings in `.env` |
| `check_setup.py` | Checks your setup |
| `cases/invoices.jsonl` | 40 invoice cases with no answers. You label the first 20, `C-01` to `C-20` |
| `cases/label_check.json` | The instructor's labels for `C-01` to `C-20`, hashed, for `score.py --verify` |
| `cases/holdout.jsonl` | 20 more cases with answers. Don't open it until Part 4 |
| `data/policy.md` | Summit Ridge Outfitters' purchasing policy |
| `prompt.md` | The system prompt. You improve it in Part 4 |
| `triage.py` | Sends one case to the model and gets a structured decision back |
| `score.py` | Runs your test set through the model and scores the results |
| `tests/my_tests.csv` | Your test set, with the case IDs filled in. You add the answers in Part 2 |
| `runs.csv` | One row per scoring run, added by `score.py` |
| `observations.md` | Your answers |

Submit by committing and pushing `observations.md`, `tests/my_tests.csv`, `prompt.md` and `runs.csv`. Your last push before the deadline is your submission.
