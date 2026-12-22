"""Stretch agent D: log triage. Added without touching runtime.py."""
import collections
import pathlib

from runtime import Agent, save_trace

LEVELS = ("INFO", "WARN", "ERROR")
PROMPT = "You triage application logs. Report only what the tools show."
GOAL = ("Find which service logged the most ERROR lines and how many, then write an "
        "incident note containing a line 'TOP: <service> - <count>'.")


def make_tools(log_path="logs/app.log", note="incident.md"):
    rows = [ln.split(" ", 3) for ln in
            pathlib.Path(log_path).read_text(encoding="utf-8").splitlines() if ln.strip()]

    def count_by_service(level):
        if level not in LEVELS:
            return f"level must be one of {', '.join(LEVELS)}"
        c = collections.Counter(r[2] for r in rows if r[1] == level)
        return "\n".join(f"{s} {n}" for s, n in c.most_common()) or "none"

    def sample(service, level):
        return "\n".join([" ".join(r) for r in rows
                          if r[1] == level and r[2] == service][:5]) or "none"

    def write_note(text):
        pathlib.Path(note).write_text(text, encoding="utf-8")
        return "note written"

    return {
        "count_by_service": {"fn": count_by_service, "args": ["level"],
                             "example": {"level": "ERROR"}, "desc": "Line counts per service."},
        "sample": {"fn": sample, "args": ["service", "level"],
                   "example": {"service": "auth", "level": "ERROR"},
                   "desc": "Up to five matching lines."},
        "write_note": {"fn": write_note, "args": ["text"], "example": {"text": "TOP: x - 1"},
                       "desc": "Write the incident note."},
    }


if __name__ == "__main__":
    res = Agent(make_tools(), PROMPT).run(GOAL)
    save_trace(res, "traces/logs.json")
    print(res["stop"], res["answer"])
    if res["stop"] == "api_error":
        raise SystemExit(1)
