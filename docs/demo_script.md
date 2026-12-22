# Demo video outline (about 6 minutes)

1. Show `runtime.py`, then `docs/import_graph.md`: one loop, four agents.
2. `python -m pytest -q`: path, URL and data guardrails.
3. Reset `inbox/`. Run `agent_files.py --dry-run`, show nothing moved, then run it live.
4. `python agent_ops.py`: point out the two 503 attempts in `traces/ops.json`.
5. Run the example.com goal and show the `denied` observation.
6. `python agent_data.py`: show `schema` before `aggregate`, then `findings.md`.
7. Open `results/report.md`: results table, failure classes, delta. State what did not improve.

Steps 3 to 7 can also be shown in the web console (`python server.py`).
