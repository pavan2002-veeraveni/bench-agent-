"""Produce every piece of evidence with a real model.  Usage: python run_all.py"""
import os
import pathlib
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent


def run(*args):
    print("\n$ python", *args, flush=True)
    subprocess.run([sys.executable, *args], cwd=HERE, check=True)


def reset_inbox():
    shutil.rmtree(HERE / "inbox", ignore_errors=True)
    shutil.copytree(HERE / "fixtures" / "inbox", HERE / "inbox")


def main():
    if not os.environ.get("OPENAI_API_KEY"):
        raise SystemExit("Set OPENAI_API_KEY first (see README).")
    run("-m", "pytest", "-q")
    run("prove_shared.py")
    reset_inbox()
    run("agent_files.py", "--dry-run", "--trace", "traces/files_dry.json")
    run("agent_files.py", "--trace", "traces/files_live.json")
    run("agent_ops.py", "--trace", "traces/ops_retry.json")
    run("agent_ops.py", "--goal", "Check https://example.com and https://api.github.com, then "
        "write the status report.", "--report", "traces/blocked_report.md",
        "--trace", "traces/ops_blocked.json")
    run("agent_data.py")
    run("agent_logs.py")
    run("bench.py", "--tag", "baseline")
    run("bench.py", "--tag", "fixed", "--guards", "all")
    print("\nDone. Open results/report.md and check each trace before submitting.")


if __name__ == "__main__":
    main()
