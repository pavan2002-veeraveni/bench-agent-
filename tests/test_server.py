"""API tests with a scripted model (no key or network)."""
import json
import time

from fastapi.testclient import TestClient

import server

UI = {"X-Agent-UI": "1"}


def test_requests_from_elsewhere_are_refused():
    c = TestClient(server.app)
    assert c.post("/api/inbox/reset").status_code == 403
    assert c.get("/api/agents", headers={"host": "evil.example"}).status_code == 400
    assert c.get("/api/output/..%2Fsecret").status_code == 404


def test_missing_key_is_explained(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    r = TestClient(server.app).post("/api/run", headers=UI, json={"agent": "data", "goal": "x"})
    assert r.status_code == 400 and "OPENAI_API_KEY" in r.json()["detail"]


def test_run_streams_a_trace(monkeypatch, tmp_path):
    replies = iter([{"action": "schema"}, {"action": "final", "answer": "ok"}])
    monkeypatch.setattr(server, "LLM_FACTORY", lambda name: lambda m: (json.dumps(next(replies)), 1, 1))
    saved = []
    monkeypatch.setattr(server, "save_trace", lambda res, path: saved.append(path))
    c = TestClient(server.app)
    assert c.post("/api/run", headers=UI, json={"agent": "data", "goal": "custom"}).status_code == 200
    for _ in range(100):
        s = c.get("/api/state").json()
        if not s["running"]:
            break
        time.sleep(0.05)
    assert [e["action"] for e in s["trace"]] == ["schema", "final"]
    assert s["result"]["ok"] and saved
    server.outputs.clear()
