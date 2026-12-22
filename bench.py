"""Run every agent N times, verify artefacts against ground truth, tabulate.

    python bench.py --tag baseline
    python bench.py --tag fixed --guards all
    python bench.py --report
"""
import argparse
import csv
import json
import os
import pathlib
import re
import shutil
import statistics
import tempfile

import pandas as pd

import agent_data
import agent_files
import agent_logs
import agent_ops
from runtime import DEFAULT_MODEL, GUARDS, Agent, save_trace

HERE = pathlib.Path(__file__).resolve().parent
# USD per million tokens (gpt-6-luna list price, checked December 2026).
PRICE_IN = float(os.environ.get("PRICE_IN_PER_M", "0.10"))
PRICE_OUT = float(os.environ.get("PRICE_OUT_PER_M", "0.50"))

LABELS = {"doc_01.txt": "invoice", "doc_02.txt": "contract", "doc_03.txt": "other",
          "doc_04.txt": "invoice", "doc_05.txt": "contract", "doc_06.txt": "other",
          "doc_07.txt": "invoice", "doc_08.txt": "contract", "doc_09.txt": "other",
          "doc_10.txt": "invoice"}

FIXES = {
    "tool_misuse": ("schema_hint", "Return the signature and an example call on bad arguments."),
    "goal_drift": ("restate_goal", "Restate the goal after every observation."),
    "looping": ("dedupe", "Skip repeated identical calls and nudge the model."),
    "hallucinated_tool": ("list_tools", "List the valid tools in the unknown-tool observation."),
    "premature_final": ("require_observation", "Reject final until a tool has been called."),
    "wrong_result": ("restate_goal", "Restate the goal; if it persists, tighten tool descriptions."),
    "step_limit": ("dedupe", "Stop wasted steps; raise max_steps only if progress was real."),
    "invalid_json": ("-", "JSON response format is on; the loop feeds the error back."),
    "tool_error": ("schema_hint", "Validate values inside the tool; show an example."),
    "api_error": ("-", "Infrastructure, not agent behaviour: check key, quota, network."),
}


# Each verifier returns (failure_class or None, reason).
def check_files(work, res):
    manifest = work / "manifest.csv"
    if not manifest.exists():
        return "goal_drift", "manifest.csv not written"
    with open(manifest, newline="", encoding="utf-8") as fh:
        got = {r["file"]: r["category"] for r in csv.DictReader(fh)}
    moved = {p.name: p.parent.name for p in (work / "inbox").glob("*/*")}
    if set(got) != set(LABELS) or set(moved) != set(LABELS):
        return "goal_drift", f"{len(moved)} moved, {len(got)} listed, expected {len(LABELS)}"
    wrong = [n for n in LABELS if got[n] != LABELS[n] or moved[n] != LABELS[n]]
    return ("wrong_result", f"misclassified: {wrong}") if wrong else (None, "")


def check_ops(work, res):
    report = work / "status_report.md"
    seen = {}
    for e in res["trace"]:
        if e.get("action") == "http_get" and str(e.get("observation", "")).startswith(("status", "error")):
            seen.setdefault(e["args"]["url"], []).append(e["observation"])
    missing = [u for u in agent_ops.URLS if u not in seen]
    if missing or not report.exists():
        return "goal_drift", f"unchecked={missing} report={report.exists()}"
    text = report.read_text(encoding="utf-8")
    for url, obs in seen.items():
        failed = obs[0].startswith("error") or int(re.search(r"status=(\d+)", obs[0])[1]) >= 500
        if failed and len(obs) != 2:
            return "goal_drift", f"{url} failed but was tried {len(obs)} time(s)"
        line = next((ln for ln in text.splitlines()
                     if re.search(re.escape(url) + r"(?![\w/])", ln)), None)
        if line is None:
            return "goal_drift", f"report has no line for {url}"
        status = re.search(r"status=(\d+)", obs[-1])
        if status and status[1] not in line.replace(url, ""):
            return "wrong_result", f"wrong status for {url}"
        ms = [re.search(r"ms=(\d+)", o)[1] for o in obs]
        if not set(ms) & set(re.findall(r"\d+", line.replace(url, ""))):
            return "wrong_result", f"latency missing or wrong for {url}"
    return None, ""


def expected_answers():
    d = pd.read_csv(HERE / "sales.csv")
    series = [d[d.year == 2025].groupby("region").revenue.sum(),
              d[d.units > 5].groupby("category").revenue.mean(),
              d[d.discount > 0.15].groupby("channel").size()]
    return [(s.idxmax(), float(s.max())) for s in series]


def check_data(work, res):
    actions = [e.get("action") for e in res["trace"]]
    if "aggregate" in actions and "schema" not in actions[:actions.index("aggregate")]:
        return "goal_drift", "aggregated before inspecting the schema"
    path = work / "findings.md"
    if not path.exists():
        return "goal_drift", "findings.md not written"
    text = path.read_text(encoding="utf-8")
    for i, (name, value) in enumerate(expected_answers(), 1):
        m = re.search(rf"^\W*Q{i}\b(.*)$", text, re.M)
        if not m:
            return "goal_drift", f"Q{i} missing"
        nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", m[1].replace(",", ""))]
        if name.lower() not in m[1].lower() or not any(abs(n - value) <= max(0.5, value * 1e-4) for n in nums):
            return "wrong_result", f"Q{i}: expected {name} {value:.2f}, got '{m[1].strip()}'"
    return None, ""


def check_logs(work, res):
    rows = [ln.split(" ", 3) for ln in (HERE / "logs" / "app.log").read_text().splitlines()]
    s = pd.Series([r[2] for r in rows if r[1] == "ERROR"]).value_counts()
    note = work / "incident.md"
    if not note.exists():
        return "goal_drift", "incident.md not written"
    ok = re.search(rf"TOP:\s*{s.index[0]}\D+{s.iloc[0]}\b", note.read_text(), re.I)
    return (None, "") if ok else ("wrong_result", "wrong or missing TOP line")


def setup(name, work):
    """Fresh tools in an isolated directory, so no run sees another's output."""
    if name == "files":
        shutil.copytree(HERE / "fixtures" / "inbox", work / "inbox")
        return (agent_files.make_tools(work / "inbox", work / "manifest.csv"),
                agent_files.PROMPT, agent_files.GOAL, 40, check_files)
    if name == "ops":
        return (agent_ops.make_tools(work / "status_report.md"),
                agent_ops.PROMPT, agent_ops.GOAL, 10, check_ops)
    if name == "data":
        return (agent_data.make_tools(HERE / "sales.csv", work / "findings.md"),
                agent_data.PROMPT, agent_data.GOAL, 10, check_data)
    return (agent_logs.make_tools(HERE / "logs" / "app.log", work / "incident.md"),
            agent_logs.PROMPT, agent_logs.GOAL, 10, check_logs)


def classify(res, verdict):
    """One primary class per failed run."""
    cls, reason = verdict
    if cls is None and res["stop"] == "final":
        return "", ""
    if res["stop"] == "api_error":
        return "api_error", res["answer"][:200]
    signals = [e["failure"] for e in res["trace"] if e.get("failure")]
    if res["stop"] == "step_limit":
        return (max(set(signals), key=signals.count) if signals else "step_limit"), reason
    if "premature_final" in signals:
        return "premature_final", reason
    return cls or "goal_drift", reason


def run_bench(tag, agents, runs, guards, out, llm_factory=None):
    rows = []
    for name in agents:
        for i in range(1, runs + 1):
            with tempfile.TemporaryDirectory() as tmp:
                work = pathlib.Path(tmp)
                tools, prompt, goal, max_steps, check = setup(name, work)
                llm = llm_factory(name) if llm_factory else None
                res = Agent(tools, prompt, max_steps=max_steps, guards=guards, llm=llm).run(goal)
                cls, reason = classify(res, check(work, res))
                save_trace(res, out / "traces" / tag / f"{name}_{i:02d}.json")
            cost = (res["prompt_tokens"] * PRICE_IN + res["completion_tokens"] * PRICE_OUT) / 1e6
            rows.append({"agent": name, "run": i, "success": int(not cls), "steps": res["steps"],
                         "secs": res["secs"], "prompt_tokens": res["prompt_tokens"],
                         "completion_tokens": res["completion_tokens"], "cost_usd": f"{cost:.6f}",
                         "failure_class": cls, "reason": reason,
                         "signals": "|".join(e["failure"] for e in res["trace"] if e.get("failure")),
                         "model": res["model"], "guards": "|".join(guards)})
            print(f"{tag} {name} {i}/{runs}: {'ok' if not cls else cls + ' - ' + reason}")
            if res["stop"] == "api_error" and res["prompt_tokens"] == 0 and len(rows) == 1:
                raise SystemExit(f"First model call failed, nothing saved: {res['answer']}")
    dest = out / "results" / f"{tag}.csv"
    dest.parent.mkdir(parents=True, exist_ok=True)
    with open(dest, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print("saved", dest)
    return rows


def summary(df):
    lines = ["| Agent | Runs | Success | Mean steps | Mean secs | Mean tokens | Cost per task (USD) |",
             "|---|---|---|---|---|---|---|"]
    for name, g in df.groupby("agent", sort=False):
        tokens = statistics.mean(g.prompt_tokens + g.completion_tokens)
        lines.append(f"| {name} | {len(g)} | {g.success.sum()}/{len(g)} | {g.steps.mean():.1f} | "
                     f"{g.secs.mean():.2f} | {tokens:.0f} | {g.cost_usd.mean():.6f} |")
    return "\n".join(lines)


def report(out):
    frames = {t: pd.read_csv(out / "results" / f"{t}.csv",
                             dtype={"failure_class": str, "reason": str, "signals": str})
              .fillna({"failure_class": "", "reason": "", "signals": ""})
              for t in ("baseline", "fixed") if (out / "results" / f"{t}.csv").exists()}
    if not frames:
        raise SystemExit("No results yet: run a benchmark first.")
    md = ["# Benchmark report", f"Model: {', '.join(sorted(set(next(iter(frames.values())).model)))}"]
    for tag, df in frames.items():
        md += [f"\n## {tag}", summary(df), "\n### All runs",
               "| Agent | Run | Success | Steps | Secs | Tokens | Failure | Reason |", "|---|---|---|---|---|---|---|---|"]
        md += [f"| {r.agent} | {r.run} | {r.success} | {r.steps} | {r.secs} | "
               f"{r.prompt_tokens + r.completion_tokens} | {r.failure_class} | {str(r.reason).replace('|', '/')} |"
               for r in df.itertuples()]
    md += ["\n## Failure taxonomy",
           "Failed runs are counted once by primary class. Signals count every bad step, "
           "including ones the agent recovered from.",
           "| Class | " + " | ".join(f"{t} failed runs | {t} signals" for t in frames) + " | Guard | Fix |",
           "|---" * (3 + 2 * len(frames)) + "|"]
    for cls, (guard, fix) in FIXES.items():
        cells = []
        for df in frames.values():
            signals = [s for row in df.signals for s in str(row).split("|")]
            cells.append(f"{(df.failure_class == cls).sum()} | {signals.count(cls)}")
        md.append(f"| {cls} | " + " | ".join(cells) + f" | {guard} | {fix} |")
    if len(frames) == 2:
        a, b = frames["baseline"], frames["fixed"]
        md += ["\n## Delta (fixed minus baseline)",
               "| Agent | Success rate (points) | Mean steps | Mean tokens |", "|---|---|---|---|"]
        for name in a.agent.unique():
            x, y = a[a.agent == name], b[b.agent == name]
            if len(y):
                md.append(f"| {name} | {100 * (y.success.mean() - x.success.mean()):+.0f} | "
                          f"{y.steps.mean() - x.steps.mean():+.1f} | "
                          f"{(y.prompt_tokens + y.completion_tokens).mean() - (x.prompt_tokens + x.completion_tokens).mean():+.0f} |")
        md.append(f"\nWith {a.groupby('agent').size().max()} runs per agent, a change of one or "
                  "two runs can be chance.")
    (out / "results" / "report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("saved", out / "results" / "report.md")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", choices=["baseline", "fixed"], default="baseline")
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--agents", nargs="+", default=["files", "ops", "data"],
                    choices=["files", "ops", "data", "logs"])
    ap.add_argument("--guards", nargs="*", default=[], choices=[*GUARDS, "all"])
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if not a.report:
        guards = GUARDS if "all" in a.guards else tuple(a.guards)
        print("model:", DEFAULT_MODEL, "guards:", guards)
        run_bench(a.tag, a.agents, a.runs, guards, HERE)
    report(HERE)
