"""Offline tests. A scripted stand-in replaces the model, so no key or network
is needed. These check the code; they are NOT benchmark evidence."""
import json
import pathlib
import shutil
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import agent_data  # noqa: E402
import agent_files  # noqa: E402
import agent_ops  # noqa: E402
import bench  # noqa: E402
from runtime import GUARDS, Agent  # noqa: E402


def scripted(*steps):
    """steps: (action, args) tuples, or raw strings."""
    it = iter(steps)

    def llm(messages):
        s = next(it)
        if not isinstance(s, str):
            s = json.dumps({"thought": "", "action": s[0], "args": s[1], "answer": "done"})
        return s, 10, 5

    return llm


ECHO = {"echo": {"fn": lambda x: x, "args": ["x"], "desc": "echo", "example": {"x": 1}}}


def run(*steps, guards=(), max_steps=10, tools=ECHO):
    return Agent(tools, "s", max_steps=max_steps, guards=guards, llm=scripted(*steps)).run("g")


def signals(res):
    return [e.get("failure") for e in res["trace"]]


def test_loop_survives_bad_output():
    res = run("not json", ("nope", {}), ("echo", {}), ("echo", {"x": 1}), ("final", {}))
    assert signals(res)[:3] == ["invalid_json", "hallucinated_tool", "tool_misuse"]
    assert res["ok"] and res["prompt_tokens"] == 50


def test_guards():
    res = run(("final", {}), ("echo", {"x": 1}), ("echo", {"x": 1}), ("final", {}), guards=GUARDS)
    assert signals(res)[:3] == ["premature_final", None, "looping"]
    assert res["trace"][2]["observation"].startswith("skipped")


def test_step_limit_and_trace_reset():
    agent = Agent(ECHO, "s", max_steps=2, llm=lambda m: ('{"action":"echo","args":{"x":1}}', 1, 1))
    assert agent.run("g")["stop"] == "step_limit"
    assert len(agent.run("g")["trace"]) == 2


def test_file_tools_are_safe(tmp_path):
    inbox = tmp_path / "inbox"
    shutil.copytree(ROOT / "fixtures" / "inbox", inbox)
    (tmp_path / "secret.txt").write_text("secret")
    before = sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*"))
    dry = agent_files.make_tools(inbox, tmp_path / "m.csv", dry_run=True)
    dry["move_file"]["fn"]("doc_01.txt", "invoice")
    dry["write_manifest"]["fn"]("doc_01.txt,invoice")
    assert sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*")) == before
    live = agent_files.make_tools(inbox, tmp_path / "m.csv")
    assert live["peek"]["fn"]("../secret.txt").startswith("denied")
    assert live["move_file"]["fn"]("../secret.txt", "other").startswith("denied")
    assert live["move_file"]["fn"]("doc_01.txt", "../..").startswith("denied")
    assert (tmp_path / "secret.txt").exists()


@pytest.mark.parametrize("url", [
    "https://example.com", "https://httpbin.org@evil.com/", "https://evil.com/?h=httpbin.org",
    "http://httpbin.org/status/200", "https://httpbin.org:8080/", "file:///etc/passwd"])
def test_blocked_urls_never_reach_network(url, tmp_path):
    def explode(*a, **k):
        raise AssertionError("network was called")

    tools = agent_ops.make_tools(tmp_path / "r.md", getter=explode)
    assert tools["http_get"]["fn"](url).startswith("denied")


class Fake:
    def __init__(self, code):
        self.status_code, self.content = code, b"ok"


def test_retry_is_allowed_once_and_redirects_off(tmp_path):
    calls = []

    def getter(url, **kw):
        calls.append(kw["allow_redirects"])
        return Fake(503)

    tools = agent_ops.make_tools(tmp_path / "r.md", getter=getter)
    call = ("http_get", {"url": agent_ops.URLS[1]})
    res = run(call, call, call, ("final", {}), guards=GUARDS, tools=tools)
    assert calls == [False, False]
    assert signals(res)[:3] == [None, None, "looping"]


def test_data_tools_reject_bad_input(tmp_path):
    t = agent_data.make_tools(ROOT / "sales.csv", tmp_path / "f.md")
    assert t["aggregate"]["fn"]("__class__", "revenue") == "unknown column"
    assert t["aggregate"]["fn"]("region", "revenue", how="eval") == "unsupported aggregation"
    res = run(("filter_count", {"column": "nope", "op": ">", "value": 1}), ("final", {}), tools=t)
    assert signals(res)[0] == "tool_error"


def test_bench_verifies_and_reports(tmp_path, monkeypatch):
    """End to end with scripted models: correct runs pass, lazy runs fail."""
    real = agent_ops.make_tools
    monkeypatch.setattr(agent_ops, "make_tools", lambda report: real(
        report, getter=lambda url, **k: Fake(503 if url.endswith("503") else 200)))
    answers = bench.expected_answers()

    def good(name):
        if name == "files":
            steps = [("move_file", {"name": n, "category": c}) for n, c in bench.LABELS.items()]
            steps.append(("write_manifest", {"rows": "\n".join(f"{n},{c}" for n, c in bench.LABELS.items())}))
        elif name == "data":
            text = "\n".join(f"Q{i}: {n} - {v:.2f}" for i, (n, v) in enumerate(answers, 1))
            steps = [("schema", {}), ("write_findings", {"text": text})]
        else:
            urls = agent_ops.URLS
            calls = [urls[0], urls[1], urls[1], urls[2]]

            def llm(messages, state={}):
                i = state[id(messages)] = state.get(id(messages), -1) + 1
                if i < 4:
                    d = {"action": "http_get", "args": {"url": calls[i]}}
                elif i == 4:
                    obs = [m["content"] for m in messages if "status=" in m["content"]]
                    lines = [f"{u}: {o.split('Observation: ')[1]}" for u, o in
                             zip(urls, [obs[0], obs[2], obs[3]])]
                    d = {"action": "write_report", "args": {"text": "\n".join(lines)}}
                else:
                    d = {"action": "final"}
                return json.dumps(d), 10, 5

            return llm
        return scripted(*steps, ("final", {}))

    names = ["files", "ops", "data"]
    rows = bench.run_bench("baseline", names, 1, (), tmp_path, llm_factory=good)
    assert [r["success"] for r in rows] == [1, 1, 1], rows
    rows = bench.run_bench("fixed", names, 1, (), tmp_path,
                           llm_factory=lambda n: scripted(("final", {})))
    assert [r["failure_class"] for r in rows] == ["premature_final"] * 3
    bench.report(tmp_path)
    assert "Delta" in (tmp_path / "results" / "report.md").read_text()
