"""Agent A: file triage. Safety is enforced inside the tools, not the prompt."""
import argparse
import csv
import pathlib
import shutil

from runtime import Agent, save_trace

CATEGORIES = ("invoice", "contract", "other")
PROMPT = ("You triage documents. Read each file with peek and classify it by its "
          "content, not its name, before moving it. invoice = a request for payment "
          "for goods or services. contract = an agreement that binds parties to terms. "
          "other = everything else, including documents that only mention invoices "
          "or contracts.")
GOAL = ("Classify every file in the inbox, move each into its category folder, "
        "then write manifest.csv with one 'file,category' line per file.")


def make_tools(root="inbox", manifest="manifest.csv", dry_run=False, log=None):
    root = pathlib.Path(root).resolve()
    log = log if log is not None else []

    def safe_file(name):
        p = root / name
        if pathlib.Path(name).name != name or p.is_symlink() or p.resolve().parent != root:
            return None
        return p if p.is_file() else None

    def list_files():
        return "\n".join(sorted(p.name for p in root.iterdir()
                                if p.is_file() and not p.is_symlink())) or "empty"

    def peek(name):
        p = safe_file(name)
        if p is None:
            return "denied: not a file directly inside the inbox"
        return p.read_text(errors="ignore")[:400]

    def move_file(name, category):
        if category not in CATEGORIES:
            return f"denied: category must be one of {', '.join(CATEGORIES)}"
        src = safe_file(name)
        if src is None:
            return "denied: not a file directly inside the inbox"
        dest = root / category / name
        if dest.parent.is_symlink() or dest.exists():
            return "denied: destination is a link or already exists"
        if dry_run:
            log.append(f"[dry-run] would move {name} -> {category}/")
            return log[-1] + " (logged; treat as done)"
        dest.parent.mkdir(exist_ok=True)
        shutil.move(str(src), str(dest))
        log.append(f"moved {name} -> {category}/")
        return log[-1]

    def write_manifest(rows):
        lines = rows if isinstance(rows, list) else str(rows).strip().splitlines()
        parsed = [[c.strip() for c in str(line).split(",")] for line in lines]
        parsed = [r for r in parsed if r != ["file", "category"]]
        if not parsed or any(len(r) != 2 or r[1] not in CATEGORIES
                             or pathlib.Path(r[0]).name != r[0]
                             or r[0].startswith(("=", "+", "-", "@")) for r in parsed):
            return "error: each line must be 'filename,category' with a valid category"
        if dry_run:
            log.append(f"[dry-run] would write manifest with {len(parsed)} rows")
            return log[-1] + " (logged; treat as done)"
        with open(manifest, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["file", "category"])
            w.writerows(parsed)
        return f"manifest written with {len(parsed)} rows"

    return {
        "list_files": {"fn": list_files, "args": [], "desc": "List files still in the inbox."},
        "peek": {"fn": peek, "args": ["name"], "example": {"name": "a.txt"},
                 "desc": "Read the first 400 characters of a file."},
        "move_file": {"fn": move_file, "args": ["name", "category"],
                      "example": {"name": "a.txt", "category": "invoice"},
                      "desc": "Move a file into invoice, contract or other."},
        "write_manifest": {"fn": write_manifest, "args": ["rows"],
                           "example": {"rows": "a.txt,invoice\nb.txt,other"},
                           "desc": "Write newline-separated 'file,category' lines."},
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--trace")
    a = ap.parse_args()
    res = Agent(make_tools(dry_run=a.dry_run), PROMPT, max_steps=40).run(GOAL)
    save_trace(res, a.trace or f"traces/files_{'dry' if a.dry_run else 'live'}.json")
    print(res["stop"], res["answer"])
    if res["stop"] == "api_error":
        raise SystemExit(1)
