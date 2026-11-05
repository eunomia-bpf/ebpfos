"""Apply the operator's living-document cleanup from an explicit data plan."""
import argparse
import ast
import difflib
import json
import os
from pathlib import Path
import posixpath
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools/eval/whole_image"))
from tools.eval.whole_image.owned_rows import commit_selected

PROTECTED = ("docs/design.md", "docs/design/", "formal/design.md",
             "docs/user-instruction.md", "AGENTS.md", "docs/paper/")


def git(*args, data=None, env=None):
    result = subprocess.run(["git", *args], cwd=ROOT, input=data,
                            env=env, capture_output=True, check=True)
    return result.stdout


def tree():
    entries = {}
    for row in git("ls-tree", "-r", "-z", "HEAD").decode().split("\0"):
        if row:
            meta, path = row.split("\t")
            mode, kind, oid = meta.split()
            entries[path] = (mode, oid)
    return entries


def forbidden(path):
    return any(path == p or p.endswith("/") and path.startswith(p) for p in PROTECTED)


def draft(path, entries):
    source = ROOT / path
    if path not in entries:
        return source.exists()
    index = git("ls-files", "-s", "--", path).decode().split()
    return (not source.is_file() or not index or index[1] != entries[path][1]
            or source.read_bytes() != git("cat-file", "blob", entries[path][1]))


def processes():
    result = []
    for directory in Path("/proc").iterdir():
        if directory.name.isdigit():
            try:
                args = (directory / "cmdline").read_bytes().decode(errors="replace").split("\0")
                if int(directory.name) != os.getpid():
                    result.append(" ".join(args))
            except OSError:
                pass
    return "\n".join(result)


def readers(path, entries):
    name = Path(path).name
    found = []
    for other in entries:
        if other == path or not other.startswith(("docs/", "configs/", "tools/")):
            continue
        source = ROOT / other
        if not source.is_file() or source.suffix not in {".md", ".py", ".json", ".cpp", ".h", ".sh", ".config"}:
            continue
        text = source.read_text(errors="replace")
        if path in text or name in text:
            found.append(other)
    return found


def moved_links(text, old, new, moves):
    def replace(match):
        url = match.group(2)
        if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:|#|/", url):
            return match.group()
        path, mark, anchor = url.partition("#")
        original = posixpath.normpath(posixpath.join(posixpath.dirname(old), path))
        target = moves.get(original, original)
        if (ROOT / original).exists() or original in moves:
            relative = posixpath.relpath(target, posixpath.dirname(new))
            return match.group(1) + relative + (mark + anchor if mark else "") + match.group(3)
        return match.group()
    return re.sub(r"(!?\[[^\]\n]*\]\()([^\s)]+)(\))", replace, text)


def inspect(paths):
    entries = tree()
    for path in paths:
        row = dict(path=path, oid=entries.get(path, (None, None))[1],
                   draft=draft(path, entries))
        if (ROOT / path).is_file():
            row["lines"] = len((ROOT / path).read_text(errors="replace").splitlines())
        print(json.dumps(row))
    text = (ROOT / "docs/testing.md").read_text()
    for ref in dict.fromkeys(re.findall(r"(?:runtime|tools|tests)/[\w/.-]+\.py(?:::[\w\[\]-]+)?", text)):
        path, _, function = ref.partition("::")
        if not (ROOT / path).is_file():
            print("missing-test-file " + ref)
        elif function:
            names = {node.name for node in ast.walk(ast.parse((ROOT / path).read_text()))
                     if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
            if function.split("[")[0] not in names:
                print("missing-test-function " + ref)


def apply(plan):
    assert git("symbolic-ref", "--short", "HEAD").strip() == b"main"
    entries = tree()
    changes = dict(plan.get("edits", {}))
    for path, replacements in plan.get("replacements", {}).items():
        text = (ROOT / path).read_text()
        for old, new in replacements:
            text = text.replace(old, new)
        changes[path] = text
    moves = dict(plan.get("moves", {}))
    expected = plan["expected"]
    skipped = {}
    for path in set(changes) | set(moves):
        if forbidden(path):
            raise ValueError("protected document: " + path)
        if entries.get(path, (None, None))[1] != expected.get(path) or draft(path, entries):
            skipped[path] = "concurrent committed or uncommitted content"
    live = processes()
    for path in list(moves):
        evidence = readers(path, entries)
        print(json.dumps(dict(move=path, bare_name=Path(path).name, readers=evidence)), flush=True)
        if path in live:
            skipped[path] = "running process argument"
        if any(p.startswith("tools/") and path in (ROOT / p).read_text(errors="replace") for p in evidence):
            skipped[path] = "current tool reader"
    moves = {p: q for p, q in moves.items() if p not in skipped}
    changes = {p: value for p, value in changes.items() if p not in skipped}
    original = {p: (ROOT / p).read_bytes() for p in set(moves) | set(changes) if (ROOT / p).is_file()}
    with tempfile.TemporaryDirectory(prefix="layout-doc-index-") as directory:
        index = Path(directory) / "index"
        env = dict(os.environ, GIT_INDEX_FILE=str(index))
        git("read-tree", "HEAD", env=env)
        for source, destination in moves.items():
            if forbidden(destination):
                raise ValueError("protected destination: " + destination)
            (ROOT / destination).parent.mkdir(parents=True, exist_ok=True)
            git("mv", "--", source, destination, env=env)
            data = original[source].decode()
            (ROOT / destination).write_text(moved_links(data, source, destination, moves))
        for path, value in changes.items():
            if path not in moves and path in original:
                assert (ROOT / path).read_bytes() == original[path], path
            (ROOT / path).parent.mkdir(parents=True, exist_ok=True)
            (ROOT / path).write_text(value)
    paths = sorted(set(moves) | set(moves.values()))
    patches = {}
    for path, value in changes.items():
        if path in paths or path not in entries:
            if path not in paths:
                paths.append(path)
            continue
        old = original[path]
        new = value.encode()
        if old == new:
            continue
        oldid = entries[path][1]
        newid = git("hash-object", "-w", "--stdin", data=new).decode().strip()
        mode = entries[path][0]
        header = f"diff --git a/{path} b/{path}\nindex {oldid}..{newid} {mode}\n"
        body = "".join(difflib.unified_diff(old.decode().splitlines(True), value.splitlines(True),
                                           fromfile="a/" + path, tofile="b/" + path))
        patches[path] = (header + body).encode()
    if paths or patches:
        commit = commit_selected(ROOT, paths, {}, plan["message"], patch_edits=patches)
        print("commit " + commit)
    print("skipped " + json.dumps(skipped))
    print("moved " + json.dumps(moves))
    print("edited " + json.dumps(sorted(changes)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["inspect", "apply"])
    parser.add_argument("paths", nargs="*")
    parser.add_argument("--plan", type=Path)
    args = parser.parse_args()
    if args.command == "inspect":
        inspect(args.paths)
    else:
        apply(json.loads(args.plan.read_text()))
        from tools.eval.whole_image.publication import integrate_remote
        try:
            git("pull", "--rebase")
        except subprocess.CalledProcessError:
            git("fetch", "origin")
            integrate_remote(ROOT)
        git("push", "origin", "main")


if __name__ == "__main__":
    main()
