# Topic 3: Real-World Agentic Examples in Code

One runtime (`runtime.py`), several tool registries.

| File | Purpose |
|---|---|
| `runtime.py` | Domain-free agent loop, tracing, switchable fixes |
| `agent_files.py` | A: triage `inbox/`, write `manifest.csv`, `--dry-run` |
| `agent_ops.py` | B: check endpoints, retry once, write `status_report.md` |
| `agent_data.py` | C: answer three questions, write `findings.md` |
| `agent_logs.py` | Stretch: log triage, no runtime changes |
| `bench.py` | Ten runs per agent, verification, taxonomy, delta |
| `server.py`, `web/` | Local dashboard (FastAPI + one HTML page) |
| `run_all.py` | Produces all evidence in one command |

## Setup (Python 3.11+)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export OPENAI_API_KEY=...        # PowerShell: $env:OPENAI_API_KEY="..."
python -m pytest -q              # offline, needs no key
```

The default model is `gpt-4o-mini` via OpenAI (note: OpenAI retires `gpt-4o-mini` on 14 January 2027).
Override it with `AGENT_MODEL`. For an OpenAI-compatible provider also set `OPENAI_BASE_URL`,
and set `PRICE_IN_PER_M` / `PRICE_OUT_PER_M` so the cost column is right.

## Run everything

```bash
python run_all.py
```

This creates the dry-run and live traces, the retry and blocked-host traces, the three artefacts,
60 benchmark runs (30 baseline, 30 with fixes) and `results/report.md`.

## Web dashboard

```bash
python server.py          # then open http://127.0.0.1:8000
```

Run any agent, watch each step as it happens, toggle dry-run and the fixes, reset the inbox,
see refused calls and failures, view the output files and saved traces, and run the benchmarks.
The file agent starts in dry-run. It needs `OPENAI_API_KEY` in the same terminal.
The server listens on localhost only and the key never reaches the browser. It has no login,
so do not expose it to a network.

## Run one task at a time

Task 2 moves files. To reset, delete `inbox/` and copy `fixtures/inbox/` in its place.

```bash
python prove_shared.py                                   # Task 1 -> docs/import_graph.md
python agent_files.py --dry-run                          # Task 2
python agent_files.py
python agent_ops.py                                      # Task 3
python agent_ops.py --goal "Check https://example.com and write the status report." \
  --report traces/blocked_report.md --trace traces/ops_blocked.json
python agent_data.py                                     # Task 4
python bench.py --tag baseline                           # Task 5
python bench.py --tag fixed --guards all
python bench.py --report
python agent_logs.py                                     # Stretch
```

## Safety, enforced in tools

- **Files:** bare names directly inside the inbox only, no symlinks, fixed category list,
  no overwriting. Dry-run writes nothing in the inbox or the manifest.
- **HTTP:** HTTPS only, exact hostname allowlist, no credentials or odd ports, no redirects,
  at most two attempts per URL.
- **Data:** column, operator and aggregation allowlists; no `eval`.

## Changes from the starter code

- `filter_count` indexed a column before checking it existed.
- `move_file` accepted `../` in both arguments, and `list_files` accepted any folder.
- `requests.get` followed redirects, which could bypass the allowlist.
- `aggregate` could not filter, and never told the model about `how` or `top`.
- A naive "same call twice is a loop" rule would block the required retry, so each tool
  declares its own `max_repeats`.
- `role` is renamed `system_prompt`, as Task 1 specifies.

## Data

`sales.csv` (800 rows), the inbox documents and `logs/app.log` are synthetic;
`python make_data.py` regenerates them.

## Reflection

The central decision was to keep the runtime ignorant of every domain. It handles only the
conversation, tool dispatch, stop conditions, token counting and traces. A domain supplies a
prompt and a registry, so adding the log agent required no runtime change. The one domain
difference that reached the loop, legitimate retries, became a registry setting (`max_repeats`)
rather than a special case.

Safety sits inside tools because a prompt is a request, while a check in code is a limit. The
model may ask for any path or URL; the tool decides. This also makes safety testable without a
model, which the offline tests do.

The three domains stress different abilities. File triage is long: many dependent calls, so the
risks are running out of steps or forgetting the manifest. Operations is short but needs a
conditional decision about retrying, and depends on services outside my control. Data analysis
needs the model to translate a question into the right filter and grouping, where a plausible
but wrong answer is the main danger.

For that reason success is judged from artefacts against ground truth, not from the agent saying
it finished. Fixes are optional switches, so baseline and fixed runs use identical code and
differ only in the guard list. Their measured effect is in `results/report.md`. Ten runs per
agent is a small sample, so a difference of one or two runs should not be read as improvement.
Every run also saves a structured trace, so any number in the table can be checked against
what the model actually did, step by step.

Limitations: classification sees only the first 400 characters, verification of free-text
reports is pattern-based, and the data tool allows one filter per query. Next I would add
multiple filters, schema validation of argument types, and a larger, harder inbox.
