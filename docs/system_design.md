# System Architecture, System Design & Implementation Plan

> **Project:** Topic 3 — Real-World Agentic Examples in Code (`agentic-topic3`)  
> **Core Principle:** *One domain-agnostic runtime (`runtime.py`), multiple tool registries, safety enforced in tool code rather than prompts, and repeatable artefact-based benchmarking.*

---

## 1. Executive Summary & Design Goals

This project demonstrates **agent transferability**: running four distinct real-world workflows on a single **Reason → Act → Observe** loop without forking or adding domain logic to the runtime.

| Goal | Architectural Decision |
|---|---|
| **Zero runtime forking** | All domain behavior lives exclusively in tool registries and system prompts (`agent_*.py`). |
| **Safe real-world side effects** | Every guardrail (path allowlist, symlink block, dry-run, HTTPS/host allowlist, no redirects, no `eval`) is enforced inside Python tool functions — never only in the prompt. |
| **Reproducible evaluation** | Success is verified from generated **artefacts against ground truth**, not from the model's self-reported completion. |
| **Measurable failure fixes** | All five guardrails in `runtime.py` are opt-in flags (`GUARDS`), allowing identical code to be benchmarked in `baseline` vs. `fixed` modes. |
| **Provider portability** | Uses the OpenAI Python SDK with `OPENAI_BASE_URL`, `AGENT_MODEL`, and `AGENT_MAX_TOKENS` env vars (works with OpenAI, OpenRouter, Groq, or any compatible endpoint). |

---

## 2. High-Level System Architecture

```mermaid
flowchart TD
    subgraph UI["Presentation Layer"]
        Browser["Web Dashboard (web/index.html)"]
        CLI["CLI Entrypoints (agent_*.py, bench.py, run_all.py)"]
    end

    subgraph API["Local Control Plane (server.py)"]
        FastAPI["FastAPI + TrustedHostMiddleware"]
        Lock["Single-run Mutex (threading.Lock)"]
        HeaderCheck["X-Agent-UI Custom Header Guard"]
    end

    subgraph Core["Shared Agent Runtime (runtime.py)"]
        Agent["Agent.run(goal)"]
        Guards["Switchable Guards (schema_hint, list_tools, dedupe, require_observation, restate_goal)"]
        LLM["OpenAI-Compatible LLM Adapter"]
        Trace["Structured JSON Trace Recorder"]
    end

    subgraph Domains["Domain Tool Registries"]
        Files["agent_files.py (File Triage)"]
        Ops["agent_ops.py (Operations / API)"]
        Data["agent_data.py (Data Analysis)"]
        Logs["agent_logs.py (Stretch: Log Triage)"]
    end

    subgraph Eval["Evaluation & Verification"]
        Bench["bench.py (10 runs x N agents)"]
        Verifiers["Ground-Truth Verifiers"]
        Report["results/report.md + CSVs"]
    end

    subgraph Env["External Environment & Artefacts"]
        Inbox["inbox/ + manifest.csv"]
        HTTP["httpbin.org / api.github.com + status_report.md"]
        CSV["sales.csv (800 rows) + findings.md"]
        LogFile["logs/app.log + incident.md"]
        Provider["LLM Provider API"]
    end

    Browser --> HeaderCheck --> FastAPI --> Lock --> Agent
    CLI --> Agent
    CLI --> Bench
    FastAPI --> Bench

    Agent --> Guards
    Agent --> Trace
    Agent --> LLM --> Provider

    Agent --> Files --> Inbox
    Agent --> Ops --> HTTP
    Agent --> Data --> CSV
    Agent --> Logs --> LogFile

    Bench --> Agent
    Bench --> Verifiers --> Report
```

### Layer Responsibilities

| Layer | Files | Responsibility |
|---|---|---|
| **Runtime** | [runtime.py](../runtime.py) | System prompt assembly, JSON protocol parsing, tool dispatch, loop/repeat detection, token accounting, step limit, trace capture. |
| **Domains** | [agent_files.py](../agent_files.py), [agent_ops.py](../agent_ops.py), [agent_data.py](../agent_data.py), [agent_logs.py](../agent_logs.py) | Define `PROMPT`, `GOAL`, and `make_tools(...)` returning a validated tool registry dictionary. |
| **Evaluation** | [bench.py](../bench.py), [run_all.py](../run_all.py), [prove_shared.py](../prove_shared.py) | Isolated temp-dir execution, artefact verification, failure taxonomy classification, baseline vs. fixed delta calculation, import-graph & SHA-256 proof. |
| **Web Console** | [server.py](../server.py), [web/index.html](../web/index.html) | Localhost-only control plane for live step streaming, guard/dry-run toggles, inbox reset, output viewing, and benchmark execution. |
| **Offline Tests** | [tests/test_project.py](../tests/test_project.py), [tests/test_server.py](../tests/test_server.py) | Deterministic guardrail, runtime, benchmark, and API security tests using scripted mock LLMs (zero network/API key required). |

---

## 3. Core Runtime Design (`runtime.py`)

### 3.1 Tool Registry Contract

Every domain passes a dictionary conforming to this schema:

```python
{
    "tool_name": {
        "fn": callable,          # Python function implementing the side effect/query
        "args": ["arg1"],        # Required parameter names
        "optional": ["arg2"],    # Optional parameter names (rendered with '?')
        "desc": "What it does",  # Shown in system prompt
        "example": {"arg1": 1},  # Returned by schema_hint guard on bad args
        "max_repeats": 1,        # Allowed consecutive identical calls (e.g. 2 for http_get retry)
    }
}
```

> **Key Design Choice:** Rather than hardcoding an HTTP retry special case into `runtime.py`, `max_repeats` is a declarative property on each tool. `http_get` sets `max_repeats: 2`, keeping the loop completely domain-blind.

### 3.2 Agent Loop Sequence

```mermaid
sequenceDiagram
    participant Caller as CLI / server.py / bench.py
    participant Agent as Agent.run(goal)
    participant LLM as LLM Provider (JSON mode)
    participant Tool as Tool Registry

    Caller->>Agent: run(goal)
    Agent->>Agent: Build system prompt + tool signatures
    loop step = 1 .. max_steps
        Agent->>LLM: chat.completions.create(messages, response_format=json_object)
        alt API error
            Agent-->>Caller: {ok: False, stop: "api_error", trace}
        end
        LLM-->>Agent: JSON {thought, action, args, answer}
        alt invalid JSON
            Agent->>Agent: Record failure="invalid_json", feed error back
        else action == "final"
            alt observed == 0 and require_observation enabled
                Agent->>Agent: Reject final, record failure="premature_final"
            else valid final
                Agent-->>Caller: {ok: True, stop: "final", answer, trace}
            end
        else tool action
            Agent->>Agent: Check consecutive repeats vs tool.max_repeats
            alt looping and dedupe enabled
                Agent->>Agent: Skip call, return nudge observation
            else execute
                Agent->>Tool: _act(action, args) (validates tool & args)
                Tool-->>Agent: observation (+ optional failure signal)
            end
            Agent->>Agent: Append trace entry (+ optional goal reminder)
        end
    end
    Agent-->>Caller: {ok: False, stop: "step_limit", trace}
```

### 3.3 Switchable Guardrails (`GUARDS`)

| Guard Flag | Failure Class Targeted | Behavior When Enabled |
|---|---|---|
| `schema_hint` | `tool_misuse`, `tool_error` | Returns tool signature and JSON `example` arguments when required/allowed keys fail validation. |
| `list_tools` | `hallucinated_tool` | Lists all valid tool names when the model invokes an unknown action. |
| `dedupe` | `looping`, `step_limit` | Skips consecutive identical `(action, args)` calls exceeding `max_repeats` and nudges the model to move on. |
| `require_observation` | `premature_final` | Rejects `"action": "final"` if zero tool observations have occurred yet. |
| `restate_goal` | `goal_drift`, `wrong_result` | Appends `Goal reminder: <goal>` to every observation message. |

---

## 4. Domain Agent Designs

| Agent | Max Steps | Tools | Side Effects | Ground-Truth Verification |
|---|---|---|---|---|
| **A: File Triage** ([agent_files.py](../agent_files.py)) | 40 | `list_files`, `peek`, `move_file`, `write_manifest` | Moves files into `invoice/`, `contract/`, `other/` and writes `manifest.csv` (suppressed in `--dry-run`) | All 10 files moved and listed in `manifest.csv` with exact category match (`LABELS`). |
| **B: Operations / API** ([agent_ops.py](../agent_ops.py)) | 10 | `http_get` (`max_repeats=2`), `write_report` | HTTP GETs + writes `status_report.md` | Every URL checked, failed (`>=500` or error) retried once, status & latency recorded in report. |
| **C: Data Analysis** ([agent_data.py](../agent_data.py)) | 10 | `schema`, `aggregate`, `filter_count`, `write_findings` | Read-only pandas queries + writes `findings.md` | `schema` called before first `aggregate`; Q1, Q2, Q3 names and values match pandas ground truth within tolerance. |
| **D: Log Triage (Stretch)** ([agent_logs.py](../agent_logs.py)) | 10 | `count_by_service`, `sample`, `write_note` | Read-only log parsing + writes `incident.md` | Contains `TOP: billing - 29` matching `logs/app.log` error counts. |

---

## 5. Security & Safety Design (Defense in Depth)

Safety is split across three boundaries so a prompt injection or model hallucination cannot cause unintended side effects:

### 5.1 Tool-Level Guardrails
- **File Triage (`agent_files.py`):**
  - `safe_file(name)` rejects path traversal (`../`), subdirectories, absolute paths, and symlinks (`pathlib.Path(name).name == name` and `p.resolve().parent == root`).
  - Fixed category allowlist: `("invoice", "contract", "other")`.
  - Refuses overwriting existing destinations or symlinked category folders.
  - CSV formula-injection guard: rejects filenames starting with `=`, `+`, `-`, or `@`.
  - `--dry-run` records intended actions in memory without mutating disk or writing `manifest.csv`.
- **Operations (`agent_ops.py`):**
  - Scheme restricted strictly to `https`.
  - Exact hostname allowlist (`httpbin.org`, `api.github.com`); no credentials or non-443 ports allowed.
  - `allow_redirects=False` prevents open-redirect allowlist bypass.
  - Hard per-URL retry budget (`MAX_ATTEMPTS = 2`).
- **Data Analysis (`agent_data.py`):**
  - No `eval`, `exec`, `pd.eval`, or `df.query`.
  - Strict column existence check, numeric type check for `sum`/`mean`/`max`, operator allowlist (`>`, `<`, `>=`, `<=`, `==`), and aggregation allowlist (`sum`, `mean`, `count`, `max`).
  - Output `top` clamped to `[1, 20]`.

### 5.2 Web Server Security (`server.py`)
- Binds exclusively to `127.0.0.1` (localhost only).
- `TrustedHostMiddleware` allows only `127.0.0.1`, `localhost`, and `testserver` (blocks DNS rebinding).
- Mutating `POST` routes require custom header `X-Agent-UI: 1` (blocks cross-site form submissions without CORS preflight).
- API keys stay exclusively in server process memory/environment — never sent to the browser or written to traces.
- Custom goals write to `traces/custom_<output>` so submitted artefacts are never overwritten.
- Single `threading.Lock()` prevents concurrent runs from clobbering shared files.

---

## 6. Benchmark & Evaluation Architecture (`bench.py`)

```mermaid
flowchart LR
    Config["bench.py --tag baseline|fixed --runs 10"] --> TempDir["Isolated TemporaryDirectory per run"]
    TempDir --> CopyFixture["Fresh fixtures/inbox copy (for files)"]
    CopyFixture --> RunAgent["Agent.run(goal)"]
    RunAgent --> TraceOut["traces/<tag>/<agent>_<NN>.json"]
    RunAgent --> Verify["Ground-Truth Verifier"]
    Verify --> Classify["classify(): Primary Failure Class + All Signals"]
    Classify --> CSV["results/<tag>.csv"]
    CSV --> ReportGen["results/report.md (Tables + Taxonomy + Delta)"]
```

### Failure Taxonomy Mapping

| Failure Class | Detection Rule | Guard Fix |
|---|---|---|
| `tool_misuse` | Missing/extra/non-dict args | `schema_hint` |
| `goal_drift` | Missing output artefact, skipped step, or `schema` not called first | `restate_goal` |
| `looping` | Consecutive identical `(action, args)` > `max_repeats` | `dedupe` |
| `hallucinated_tool` | Unknown tool name returned by LLM | `list_tools` |
| `premature_final` | `action == "final"` with `observed == 0` | `require_observation` |
| `wrong_result` | Artefact exists but values/classifications disagree with ground truth | `restate_goal` + tighter descriptions |
| `step_limit` | Hit `max_steps` without `final` | `dedupe` / raise `max_steps` if progressing |
| `invalid_json` | Non-JSON or non-object model response | JSON mode + feedback loop |
| `tool_error` | Uncaught exception inside tool function | `schema_hint` + tool input validation |
| `api_error` | HTTP 400/402/429/5xx or network failure | Infrastructure (key/quota/provider) |

---

## 7. Data & Trace Schema

### Structured Trace JSON (`traces/*.json`)
```json
{
  "ok": true,
  "answer": "...",
  "steps": 6,
  "secs": 15.48,
  "prompt_tokens": 2800,
  "completion_tokens": 367,
  "model": "openai/gpt-4.1-mini",
  "guards": ["schema_hint", "list_tools", "dedupe", "require_observation", "restate_goal"],
  "goal": "...",
  "trace": [
    {
      "step": 1,
      "thought": "...",
      "action": "http_get",
      "args": {"url": "https://httpbin.org/status/200"},
      "observation": "status=200 ms=412 bytes=0",
      "observation_source": "environment"
    }
  ]
}
```

### Web API Endpoints (`server.py`)

| Method | Path | Protection | Purpose |
|---|---|---|---|
| `GET` | `/` | Host check | Serves single-page dashboard ([web/index.html](../web/index.html)) |
| `GET` | `/api/agents` | Host check | Lists registered agents, default goals, tools, and active model |
| `POST` | `/api/run` | `X-Agent-UI: 1` + Mutex | Starts background agent run (supports `dry_run` and `guards`) |
| `GET` | `/api/state` | Host check | Polls running status, live trace steps, log tail, result, or error |
| `GET` | `/api/output/{name}` | Host check | Reads latest artefact for an agent |
| `GET` | `/api/inbox` | Host check | Lists waiting and categorized inbox files |
| `POST` | `/api/inbox/reset` | `X-Agent-UI: 1` + Mutex | Restores `inbox/` from `fixtures/inbox/` |
| `POST` | `/api/bench/{tag}` | `X-Agent-UI: 1` + Mutex | Launches `bench.py` (`baseline` or `fixed`) in background |
| `GET` | `/api/results` | Host check | Aggregated summary tables from `results/baseline.csv` and `results/fixed.csv` |

---

## 8. Phased Implementation Plan

```mermaid
flowchart LR
    P1["Phase 1: Core Runtime"] --> P2["Phase 2: 3 Domain Agents + Safety"]
    P2 --> P3["Phase 3: Stretch Agent + Offline Tests"]
    P3 --> P4["Phase 4: Web Console"]
    P4 --> P5["Phase 5: Live Evidence & Benchmarks"]
    P5 --> P6["Phase 6: Final Packaging & Submission"]
```

| Phase | Scope | Status | Verification |
|---|---|---|---|
| **1. Core Runtime** | Extract `Agent` loop, JSON protocol, tracing, token counting, switchable `GUARDS`, OpenAI-compatible adapter (`AGENT_MODEL`, `AGENT_MAX_TOKENS`, `OPENAI_BASE_URL`). | **Done** | [prove_shared.py](../prove_shared.py) → [import_graph.md](../docs/import_graph.md) |
| **2. Three Domain Agents** | Implement `agent_files.py`, `agent_ops.py`, `agent_data.py` with tool-level safety and synthetic fixtures (`fixtures/inbox/`, `sales.csv` 800 rows). | **Done** | `pytest -q` (16/16 offline tests pass) |
| **3. Stretch Agent** | Add `agent_logs.py` and `logs/app.log` with zero edits to `runtime.py`. | **Done** | [incident.md](../incident.md) (`TOP: billing - 29`) |
| **4. Web Dashboard** | FastAPI server + single HTML console with live trace polling, guard/dry-run toggles, inbox reset, and benchmark runner. | **Done** | [tests/test_server.py](../tests/test_server.py) passes |
| **5. Live Evidence & Benchmarks** | Generate dry-run/live traces, blocked-host trace, `manifest.csv`, `status_report.md`, `findings.md`, `incident.md`, and clean **same-model** 30-run `baseline` + 30-run `fixed` benchmarks. | **Partial** (all artefacts & traces done; clean benchmarks pending funded key) | Run `bench.py` with a single funded key (`--tag baseline` and `--tag fixed --guards all`) |
| **6. Final Submission** | Review README/reflection, verify zero secrets in git history, push to public GitHub repo, record Loom/YouTube demo using [demo_script.md](../docs/demo_script.md). | **Pending user** | LMS submission checklist |

---

## 9. Deployment / Run Operations

### Environment Variables
| Variable | Default | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | *(required)* | API key for OpenAI, OpenRouter, or Groq |
| `OPENAI_BASE_URL` | OpenAI default | Override for OpenRouter (`https://openrouter.ai/api/v1`) or Groq (`https://api.groq.com/openai/v1`) |
| `AGENT_MODEL` | `gpt-4o-mini` | Model identifier used by all agents and `bench.py` |
| `AGENT_MAX_TOKENS` | *(unset)* | Optional cap on completion tokens (prevents OpenRouter `402` max-token reservation errors) |
| `PRICE_IN_PER_M` / `PRICE_OUT_PER_M` | `0.10` / `0.50` | USD per 1M input/output tokens for cost reporting |
| `PORT` | `8000` | Web dashboard listening port |

### Provider Trade-offs Discovered During Testing
| Provider / Model | Compatibility with JSON Loop | Limitation |
|---|---|---|
| OpenRouter `openai/gpt-4.1-mini` | Excellent (fast, accurate) | Free/trial balance hits HTTP `402 in_flight_budget_exhausted`; requires \$1–\$2 credits for 60-run bench |
| OpenRouter `nvidia/nemotron-3.5-super-vl:free` | Good (occasional `goal_drift` on long triage) | 50 free requests/day (too small for 60-run bench) |
| Groq `qwen/qwen3.8-27b` | Good | Free tier capped at 7,000 ITPM & 100 requests/day |
| Groq `openai/gpt-oss-120b` / `20b` | Incompatible | `json_validate_failed` (multiple JSON objects) / `tool_use_failed` (native tool call format) |

---

## 10. Known Limitations & Future Improvements

1. **Multi-filter analytics:** `agent_data.py` currently supports one optional row filter per `aggregate` call; add a list of filter predicates.
2. **Argument type validation:** `_act()` validates key presence/absence; add lightweight JSON-schema type checking before calling tool functions.
3. **Long-context cost growth:** The file agent's 23-step loop re-sends all prior observations each turn (~36k tokens/run); sliding-window summarization or compact state tracking would sharply lower token cost and ITPM usage.
4. **Classification window:** `peek()` reads only the first 400 characters; larger real-world documents may need chunked reading.
5. **Statistical power:** 10 runs per agent is small — 30+ runs per agent would reduce variance when interpreting baseline vs. fixed deltas.
6. **Pandas 4 readiness:** Update `fillna("")` in [bench.py](../bench.py#L199) and [server.py](../server.py#L198) to avoid `Pandas4Warning` on float columns.
