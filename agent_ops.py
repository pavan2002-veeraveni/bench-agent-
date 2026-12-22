"""Agent B: operations. The allowlist lives in the tool."""
import argparse
import time
import urllib.parse

import requests

from runtime import Agent, save_trace

ALLOWED = frozenset({"httpbin.org", "api.github.com"})
URLS = ["https://httpbin.org/status/200", "https://httpbin.org/status/503",
        "https://api.github.com"]
MAX_ATTEMPTS = 2  # first try plus one retry
PROMPT = ("You are an operations agent. Call http_get on every URL you are given; "
          "the tool decides what is permitted. If a call returns an error or a status "
          "of 500 or above, retry that URL once before reporting. Then write a markdown "
          "report with one line per URL: URL, final status, latency in ms, attempts.")
GOAL = f"Check {', '.join(URLS)}, then write the status report."


def refusal(url):
    u = urllib.parse.urlsplit(url)
    if u.scheme != "https":
        return "denied: only https is allowed"
    try:
        port = u.port
    except ValueError:
        return "denied: invalid port"
    if u.username or u.password or port not in (None, 443) or u.hostname not in ALLOWED:
        return f"denied: {u.netloc} not in allowlist"
    return None


def make_tools(report="status_report.md", getter=requests.get):
    attempts = {}

    def http_get(url):
        why = refusal(url)
        if why:
            return why
        attempts[url] = attempts.get(url, 0) + 1
        if attempts[url] > MAX_ATTEMPTS:
            return "denied: retry budget for this URL is used up"
        t0 = time.time()
        try:
            # Redirects are not followed: they could leave the allowlist.
            r = getter(url, timeout=10, allow_redirects=False)
        except requests.RequestException as exc:
            return f"error: {type(exc).__name__} ms={int((time.time() - t0) * 1000)}"
        return (f"status={r.status_code} ms={int((time.time() - t0) * 1000)} "
                f"bytes={len(r.content)}")

    def write_report(text):
        with open(report, "w", encoding="utf-8") as fh:
            fh.write(text)
        return "report written"

    return {
        "http_get": {"fn": http_get, "args": ["url"], "max_repeats": MAX_ATTEMPTS,
                     "example": {"url": URLS[0]},
                     "desc": "GET an allowlisted URL; returns status, latency, size."},
        "write_report": {"fn": write_report, "args": ["text"],
                         "example": {"text": "# Status\n..."},
                         "desc": "Write the markdown status report."},
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--goal", default=GOAL)
    ap.add_argument("--report", default="status_report.md")
    ap.add_argument("--trace", default="traces/ops.json")
    a = ap.parse_args()
    res = Agent(make_tools(a.report), PROMPT).run(a.goal)
    save_trace(res, a.trace)
    print(res["stop"], res["answer"])
    if res["stop"] == "api_error":
        raise SystemExit(1)
