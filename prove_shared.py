"""Write docs/import_graph.md: every agent imports the one runtime.py."""
import ast
import hashlib
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
LOCAL = {p.stem for p in HERE.glob("*.py")}


def imports(path):
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            found.add(node.module)
    return sorted(found & LOCAL)


def main():
    agents = sorted(HERE.glob("agent_*.py"))
    md = ["# Shared runtime evidence", "", "```mermaid", "graph LR"]
    md += [f"  {p.stem} --> {m}" for p in [*agents, HERE / "bench.py"] for m in imports(p)]
    digest = hashlib.sha256((HERE / "runtime.py").read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    md += ["```", "", f"runtime.py SHA-256: `{digest}`", ""]
    md += [f"- {p.name} imports: {', '.join(imports(p))}" for p in agents]
    (HERE / "docs").mkdir(exist_ok=True)
    (HERE / "docs" / "import_graph.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
