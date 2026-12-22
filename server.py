"""Local web API and dashboard.  Run: python server.py  ->  http://127.0.0.1:8000

The API key stays in this process. The server listens on localhost only.
"""
import datetime
import os
import pathlib
import subprocess
import sys
import threading

import pandas as pd
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

import agent_data
import agent_files
import agent_logs
import agent_ops
from run_all import reset_inbox
from runtime import DEFAULT_MODEL, GUARDS, Agent, save_trace

HERE = pathlib.Path(__file__).resolve().parent
LLM_FACTORY = None  # tests replace the model here
AGENTS = {
    "files": ("File triage", agent_files, "manifest.csv", 40),
    "ops": ("Operations", agent_ops, "status_report.md", 10),
    "data": ("Data analysis", agent_data, "findings.md", 10),
    "logs": ("Log triage", agent_logs, "incident.md", 10),
}

app = FastAPI(title="Agent bench")
allowed_hosts = ["127.0.0.1", "localhost", "testserver"]
if os.environ.get("VERCEL"):
    allowed_hosts += ["*.vercel.app"]
app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)
busy = threading.Lock()  # one run or benchmark at a time: they share files
state = {"kind": None, "agent": None, "live": None, "result": None, "log": [], "error": None}
outputs = {}


def from_ui(x_agent_ui: str = Header(None)):
    """A custom header cannot be sent cross-site without a CORS preflight, which we refuse."""
    if x_agent_ui != "1":
        raise HTTPException(403, "Requests must come from the dashboard.")


def require_key():
    if LLM_FACTORY is None and not os.environ.get("OPENAI_API_KEY"):
        raise HTTPException(400, "OPENAI_API_KEY is not set. Set it in the terminal, "
                                 "then restart server.py.")


def claim(kind, agent):
    if not busy.acquire(blocking=False):
        raise HTTPException(409, "Something is already running. Wait for it to finish.")
    state.update(kind=kind, agent=agent, live=None, result=None, log=[], error=None)


def build_tools(name, output, dry_run):
    if name == "files":
        return agent_files.make_tools(HERE / "inbox", output, dry_run=dry_run)
    if name == "ops":
        return agent_ops.make_tools(output)
    if name == "data":
        return agent_data.make_tools(HERE / "sales.csv", output)
    return agent_logs.make_tools(HERE / "logs" / "app.log", output)


class RunRequest(BaseModel):
    agent: str
    goal: str
    dry_run: bool = False
    guards: bool = False


def work(agent, req, name):
    try:
        res = agent.run(req.goal)
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        mode = "_dry" if req.dry_run else ""
        path = HERE / "traces" / f"ui_{name}{mode}_{stamp}.json"
        save_trace(res, path)
        res["saved_to"] = path.relative_to(HERE).as_posix()
        state["result"] = res
    except Exception as exc:
        state["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        busy.release()


@app.get("/")
def index():
    return FileResponse(HERE / "web" / "index.html")


@app.get("/api/agents")
def agents():
    return {"model": DEFAULT_MODEL,
            "agents": [{"id": k, "title": t, "goal": m.GOAL,
                        "tools": list(build_tools(k, HERE / o, True))}
                       for k, (t, m, o, _) in AGENTS.items()]}


@app.post("/api/run", dependencies=[Depends(from_ui)])
def start_run(req: RunRequest):
    if req.agent not in AGENTS or not req.goal.strip():
        raise HTTPException(400, "Choose an agent and write a goal.")
    require_key()
    _, module, default_output, max_steps = AGENTS[req.agent]
    claim("run", req.agent)
    try:
        # A custom goal must not overwrite the submitted artefact.
        custom = req.goal.strip() != module.GOAL.strip()
        output = HERE / ("traces" if custom else ".") / (
            f"custom_{default_output}" if custom else default_output)
        dry = req.dry_run and req.agent == "files"
        llm = LLM_FACTORY(req.agent) if LLM_FACTORY else None
        agent = Agent(build_tools(req.agent, output, dry), module.PROMPT, max_steps=max_steps,
                      guards=GUARDS if req.guards else (), llm=llm)
        outputs[req.agent] = output
        state["live"] = agent
        req.dry_run = dry
        threading.Thread(target=work, args=(agent, req, req.agent), daemon=True).start()
    except Exception:
        busy.release()
        raise
    return {"started": True}


@app.get("/api/state")
def get_state():
    res, agent = state["result"], state["live"]
    trace = res["trace"] if res else [dict(e) for e in list(agent.trace)] if agent else []
    return {"running": busy.locked(), "kind": state["kind"], "agent": state["agent"],
            "trace": trace, "log": state["log"][-40:], "error": state["error"],
            "result": {k: v for k, v in res.items() if k != "trace"} if res else None}


@app.get("/api/output/{name}")
def output(name: str):
    if name not in AGENTS:
        raise HTTPException(404, "Unknown agent.")
    path = outputs.get(name, HERE / AGENTS[name][2])
    if not path.is_file():
        return {"file": path.name, "text": None}
    return {"file": path.relative_to(HERE).as_posix(), "text": path.read_text(encoding="utf-8"),
            "modified": datetime.datetime.fromtimestamp(path.stat().st_mtime).strftime("%d %b, %H:%M")}


@app.get("/api/inbox")
def inbox():
    root = HERE / "inbox"
    folders = {"waiting": root, **{c: root / c for c in agent_files.CATEGORIES}}
    return {k: sorted(p.name for p in d.glob("*") if p.is_file()) for k, d in folders.items()}


@app.post("/api/inbox/reset", dependencies=[Depends(from_ui)])
def reset():
    claim("reset", "files")
    try:
        reset_inbox()
    finally:
        busy.release()
    return inbox()


def bench_work(tag):
    cmd = [sys.executable, "-u", str(HERE / "bench.py"), "--tag", tag]
    if tag == "fixed":
        cmd += ["--guards", "all"]
    try:
        with subprocess.Popen(cmd, cwd=HERE, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True) as p:
            for line in p.stdout:
                state["log"].append(line.rstrip())
        if p.returncode:
            state["error"] = "Benchmark stopped. See the log for the reason."
    except OSError as exc:
        state["error"] = str(exc)
    finally:
        busy.release()


@app.post("/api/bench/{tag}", dependencies=[Depends(from_ui)])
def start_bench(tag: str):
    if tag not in ("baseline", "fixed"):
        raise HTTPException(404, "Tag must be baseline or fixed.")
    require_key()
    claim("bench", None)
    threading.Thread(target=bench_work, args=(tag,), daemon=True).start()
    return {"started": True}


@app.get("/api/results")
def results():
    out = {}
    for tag in ("baseline", "fixed"):
        path = HERE / "results" / f"{tag}.csv"
        if not path.is_file():
            continue
        df = pd.read_csv(path, dtype={"failure_class": str, "reason": str, "signals": str}).fillna(
            {"failure_class": "", "reason": "", "signals": ""})
        out[tag] = [{"agent": a, "runs": len(g), "success": int(g.success.sum()),
                     "steps": round(float(g.steps.mean()), 1),
                     "secs": round(float(g.secs.mean()), 2),
                     "tokens": round(float((g.prompt_tokens + g.completion_tokens).mean())),
                     "cost": float(g.cost_usd.mean()),
                     "failures": g[g.failure_class != ""].failure_class.value_counts().to_dict()}
                    for a, g in df.groupby("agent", sort=False)]
    return out


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("PORT", "8000")))
