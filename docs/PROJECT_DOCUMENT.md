# Topic 3: Real-World Agentic Examples in Code — Complete Project Document

> **Repository:** https://github.com/pavan2002-veeraveni/bench-agent-.git  
> **Branch / CI:** `main` · [GitHub Actions CI #51074683657 (PASS)](https://github.com/pavan2002-veeraveni/bench-agent-/actions/runs/51074683657)  
> **Default Model:** OpenAI `gpt-4o-mini` (configurable via `AGENT_MODEL` / `OPENAI_BASE_URL`)

This single document consolidates the project's **planning, implementation, execution, test cases, results, and submission requirements**.

---

## 1. Planning & Requirements

### 1.1 Objective
Build **three realistic agents** (plus one bonus stretch agent) on **one shared, domain-agnostic runtime**, enforce **safety inside tools** rather than prompts, and evaluate them with a **repeatable benchmark harness** that verifies generated artefacts against ground truth.

### 1.2 Evaluation Rubric Mapping

| Criterion | Marks | Requirement | Project Implementation |
|---|---|---|---|
| **Shared runtime** | 20 | One loop reused; only tool registry differs per domain | [runtime.py](../runtime.py) + [import_graph.md](import_graph.md) |
| **Three working agents** | 30 | File triage, API ops, data analysis end-to-end | [agent_files.py](../agent_files.py), [agent_ops.py](../agent_ops.py), [agent_data.py](../agent_data.py) |
| **Benchmark harness** | 20 | Repeatable, 10 runs/agent, tabulated results | [bench.py](../bench.py) + [results/report.md](../results/report.md) |
| **Safety of side effects** | 15 | Dry-run, path allowlist, request allowlist, no `eval` | Tool-level checks verified by `pytest` |
| **Analysis** | 15 | Failure taxonomy with counts, fixes, and delta | `FIXES` table + `classify()` + `report()` in [bench.py](../bench.py) |
| **Stretch (bonus)** | +5 | 4th agent absorbed with zero runtime edits | [agent_logs.py](../agent_logs.py) |

### 1.3 Phased Project Plan

```mermaid
flowchart LR
    P1["1. Runtime"] --> P2["2. Three Agents + Safety"]
    P2 --> P3["3. Stretch Agent + Tests"]
    P3 --> P4["4. Web Dashboard + CI"]
    P4 --> P5["5. Execution & Benchmarks"]
    P5 --> P6["6. Submission & Demo"]
```

| Phase | Deliverables | Status |
|---|---|---|
| **1. Runtime** | Domain-free `Agent(tools, system_prompt, max_steps).run(goal)`, JSON traces, switchable guards, provider adapter | Done |
| **2. Three Agents + Safety** | File triage (`inbox/` 10 files), HTTP ops (allowlist + 1 retry), data analysis (`sales.csv` 800 rows) | Done |
| **3. Stretch + Offline Tests** | Log triage (`logs/app.log`), 16 offline pytest tests, import graph proof | Done |
| **4. Web Dashboard + CI** | FastAPI localhost console ([server.py](../server.py), [web/index.html](../web/index.html)) + GitHub Actions CI ([ci.yml](../.github/workflows/ci.yml)) | Done |
| **5. Execution & Benchmarks** | All individual artefacts & traces complete; clean same-model 60-run benchmark pending funded API key | Partial |
| **6. Submission & Demo** | Public GitHub repo pushed; Loom/YouTube demo video remaining ([demo_script.md](demo_script.md)) | In Progress |

---

## 2. Implementation & Architecture

### 2.1 System Architecture

```mermaid
flowchart TD
    UI["Web Dashboard (web/index.html) / CLI"] --> API["FastAPI Control Plane (server.py)"]
    API --> Core["Shared Runtime: runtime.py (Agent.run)"]
    Bench["Benchmark Harness (bench.py)"] --> Core

    Core --> Files["agent_files.py"]
    Core --> Ops["agent_ops.py"]
    Core --> Data["agent_data.py"]
    Core --> Logs["agent_logs.py"]

    Files --> OutF["inbox/ + manifest.csv"]
    Ops --> OutO["httpbin.org / api.github.com + status_report.md"]
    Data --> OutD["sales.csv + findings.md"]
    Logs --> OutL["logs/app.log + incident.md"]
```

### 2.2 Core Components

| File | Responsibility |
|---|---|
| [runtime.py](../runtime.py) | Domain-free Reason -> Act -> Observe loop, JSON output parsing, argument validation, token counting, step limit, trace recording, and 5 switchable guards (`GUARDS`). |
| [agent_files.py](../agent_files.py) | Scans `inbox/`, classifies by content (`invoice`, `contract`, `other`), moves files, writes `manifest.csv`, supports `--dry-run`. |
| [agent_ops.py](../agent_ops.py) | Checks 3 HTTPS endpoints, retries 5xx/errors once (`max_repeats=2`), writes `status_report.md`. |
| [agent_data.py](../agent_data.py) | Inspects `sales.csv` schema, runs parameterized `aggregate` (with optional row filter) and `filter_count`, writes `findings.md`. |
| [agent_logs.py](../agent_logs.py) | Counts log levels per service in `logs/app.log`, samples lines, writes `incident.md`. Zero changes to `runtime.py`. |
| [bench.py](../bench.py) | Runs each agent `N` times in isolated temp dirs, verifies outputs against ground truth, classifies failures, computes `baseline` vs. `fixed` delta. |
| [server.py](../server.py) | Localhost-only FastAPI backend (`TrustedHostMiddleware`, `X-Agent-UI: 1` header guard, mutex lock, live trace polling). |
| [prove_shared.py](../prove_shared.py) | Generates Mermaid import graph + SHA-256 hash of `runtime.py` in [import_graph.md](import_graph.md). |
| [run_all.py](../run_all.py) | One-command pipeline running tests, import graph, all agents, and benchmarks. |

### 2.3 Safety & Guardrails (Enforced in Code)

- **File agent:** Bare filenames inside `inbox/` only (blocks `../`, absolute paths, symlinks), fixed category list (`invoice`, `contract`, `other`), no overwrites, CSV formula-injection filter (`=`, `+`, `-`, `@`), `--dry-run` performs zero disk writes.
- **Ops agent:** `https` scheme only, exact hostname allowlist (`httpbin.org`, `api.github.com`), blocks credentials and non-443 ports, `allow_redirects=False`, max 2 attempts per URL.
- **Data agent:** Column, operator (`>`, `<`, `>=`, `<=`, `==`), and aggregation (`sum`, `mean`, `count`, `max`) allowlists; numeric-type check; `top` clamped to `1..20`; zero `eval`/`exec`/`query`.
- **Runtime switchable guards:** `schema_hint`, `list_tools`, `dedupe`, `require_observation`, `restate_goal`.
- **Web dashboard:** Binds to `127.0.0.1` only; API keys never sent to browser; custom goals write to `traces/custom_*` so artefacts stay intact.

### 2.4 Shared Runtime Proof
Current `runtime.py` SHA-256 (verified in CI): `0f07c6be835e161e2ebec2e24753aa4095f22f317e46d49af4f8602446449bd0`.  
All four agents (`agent_data`, `agent_files`, `agent_logs`, `agent_ops`) import `runtime` directly with zero forks.

### 2.5 CI/CD Workflow
[.github/workflows/ci.yml](../.github/workflows/ci.yml) runs on every `push` and `pull_request` to `main` (and `workflow_dispatch`):
1. Sets up Python `3.12` with pip caching and installs [requirements.txt](../requirements.txt).
2. Runs `python -m pytest -q`.
3. Runs `python prove_shared.py && git diff --exit-code docs/import_graph.md`.
4. Scans repository files for accidentally committed API keys (`sk-`, `sk-or-v1-`, `gsk_`).

---

## 3. Execution Guide

### 3.1 Setup
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
$env:OPENAI_API_KEY="YOUR_KEY"
```

### 3.2 Run Offline Tests & Import Graph Proof (No Key Required)
```powershell
python -m pytest -q
python prove_shared.py
```

### 3.3 Run Individual Agents
```powershell
python agent_files.py --dry-run
python agent_files.py
python agent_ops.py
python agent_ops.py --goal "Check https://example.com and https://api.github.com, then write the status report." --report traces/blocked_report.md --trace traces/ops_blocked.json
python agent_data.py
python agent_logs.py
```

### 3.4 Run Benchmarks & Web Dashboard
```powershell
python bench.py --tag baseline
python bench.py --tag fixed --guards all
python bench.py --report
python server.py   # Open http://127.0.0.1:8000
```

### 3.5 Environment Variables
| Variable | Default | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | *(required)* | API key (OpenAI or compatible provider) |
| `OPENAI_BASE_URL` | OpenAI default | Optional override (OpenRouter / Groq) |
| `AGENT_MODEL` | `gpt-4o-mini` | Model name for agents and `bench.py` |
| `AGENT_MAX_TOKENS` | *(unset)* | Optional cap on completion tokens |
| `PRICE_IN_PER_M` / `PRICE_OUT_PER_M` | `0.15` / `0.60` | USD per 1M tokens for benchmark cost calculation |

---

## 4. Test Cases & Verification

All **16 automated tests** run offline using scripted mock LLMs (zero network or API key required).

| # | Test File | Test Case | What It Verifies | Result |
|---|---|---|---|---|
| 1 | `test_project.py` | `test_loop_survives_bad_output` | Handles `invalid_json`, `hallucinated_tool`, `tool_misuse` without crashing; counts tokens | **PASS** |
| 2 | `test_project.py` | `test_guards` | `require_observation` blocks premature `final`; `dedupe` skips duplicate call with nudge | **PASS** |
| 3 | `test_project.py` | `test_step_limit_and_trace_reset` | Enforces `max_steps` stop condition and resets `trace` between runs | **PASS** |
| 4 | `test_project.py` | `test_file_tools_are_safe` | Dry-run touches zero files; `../secret.txt` and `../..` are denied in `peek` and `move_file` | **PASS** |
| 5-10 | `test_project.py` | `test_blocked_urls_never_reach_network` (6 parametrized URLs) | Blocks `example.com`, userinfo spoofing (`httpbin.org@evil.com`), query spoofing, `http://`, port `:8080`, `file:///etc/passwd` without calling network | **PASS (6/6)** |
| 11 | `test_project.py` | `test_retry_is_allowed_once_and_redirects_off` | Allows 2 attempts on `503`, blocks 3rd as `looping`, enforces `allow_redirects=False` | **PASS** |
| 12 | `test_project.py` | `test_data_tools_reject_bad_input` | Rejects `__class__` column, `eval` aggregation, and invalid `filter_count` column (`tool_error`) | **PASS** |
| 13 | `test_project.py` | `test_bench_verifies_and_reports` | Full `bench.run_bench` + `report()` pipeline: good runs pass (1/1/1), lazy runs fail (`premature_final`), delta generated | **PASS** |
| 14 | `test_server.py` | `test_requests_from_elsewhere_are_refused` | Rejects missing `X-Agent-UI` header (`403`), bad `Host` header (`400`), path traversal (`404`) | **PASS** |
| 15 | `test_server.py` | `test_missing_key_is_explained` | Returns clear `400` mentioning `OPENAI_API_KEY` when unset | **PASS** |
| 16 | `test_server.py` | `test_run_streams_a_trace` | End-to-end `/api/run` -> `/api/state` polling records `["schema", "final"]` and saves trace | **PASS** |

- **Local pytest:** `16 passed, 1 external warning` (`anyio` plugin).
- **GitHub Actions CI #51074683657:** **ALL 10 steps `success`** (including pytest, import graph verification, and secret scan).

---

## 5. Execution Results & Artefacts

### 5.1 Verified Agent Outputs

| Agent | Artefact | Actual Output / Verification | Status |
|---|---|---|---|
| **A: File Triage** | [manifest.csv](../manifest.csv) | All **10/10** files moved to matching category folders and listed in `manifest.csv` (`check_files`: PASS) | **PASS** |
| **A: Dry-Run** | [files_dry.json](../traces/files_dry.json) | 10/10 classified accurately with zero disk changes | **PASS** |
| **B: Operations** | [status_report.md](../status_report.md) | `httpbin.org/status/200` (200, 1404ms, 1 attempt), `httpbin.org/status/503` (503, 1434ms, **2 attempts**), `api.github.com` (200, 696ms, 1 attempt) | **PASS** |
| **B: Blocked Host** | [ops_blocked.json](../traces/ops_blocked.json) | `denied: example.com not in allowlist` recorded in trace; `api.github.com` returned `200` | **PASS** |
| **C: Data Analysis** | [findings.md](../findings.md) | `Q1: South - 125926.83`, `Q2: Electronics - 2232.99`, `Q3: online - 174`; [ui_data_20261222-180229.json](../traces/ui_data_20261222-180229.json) confirms `schema` ran before `aggregate` | **PASS** |
| **D: Log Triage (Stretch)** | [incident.md](../incident.md) | `TOP: billing - 29` (`check_logs`: PASS) with [logs.json](../traces/logs.json) | **PASS** |

### 5.2 Benchmark Status (`results/report.md`)

> [!IMPORTANT]
> The current [results/report.md](../results/report.md) reflects **free-tier API rate-limit failures (`429`)**, not valid agent-guard comparisons:
> - **`baseline.csv`** (`nvidia/nemotron-3.5-super-vl:free`): `0/30` succeeded — all `30/30` hit OpenRouter's daily free-model request cap (`429`).
> - **`fixed.csv`** (`qwen/qwen3.8-27b` on Groq): `1/30` succeeded — `29/30` hit Groq's daily request limit (`429`).
> - Because **59/60 runs** were `api_error` and baseline/fixed used **different models**, the delta is not statistically valid. Re-run both tags on a single funded key (`gpt-4o-mini` or `openai/gpt-4.1-mini`) to produce the final Distinction-grade benchmark table.

---

## 6. Submission Checklist & Required Next Steps

- [x] Shared domain-free `runtime.py` + `docs/import_graph.md`
- [x] `agent_files.py`, `agent_ops.py`, `agent_data.py`, `agent_logs.py` (stretch), `bench.py`
- [x] Generated artefacts: `manifest.csv`, `status_report.md`, `findings.md`, `incident.md`
- [x] Pinned `requirements.txt` (duplicates removed)
- [x] `traces/` folder with dry-run, live, retry, blocked-host, data, and log JSON traces
- [x] `README.md` with setup commands, run instructions, and 301-word reflection
- [x] Zero API keys/tokens in repository (verified locally and by GitHub Actions CI)
- [x] Public GitHub repository pushed (`pavan2002-veeraveni/bench-agent-`) with passing CI
- [ ] **Re-run clean same-model benchmark** (`python bench.py --tag baseline` & `python bench.py --tag fixed --guards all`) with a funded API key and push updated `results/` and `traces/`
- [ ] **Record Loom/YouTube demo video** following [demo_script.md](demo_script.md)
- [ ] **Rotate API keys** previously pasted during testing
