#!/usr/bin/env python3
"""Retry a measured global rejection with caller-context member verification.

This changes linkage only. All source bodies, instructions and BTF signatures
stay intact; the new object must pass a subsequent stock-verifier KVM load.
"""
import argparse
import csv
import fcntl
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/componentizer/whole_kernel"))
from run import canonicalize_bpf_assembly  # noqa: E402


def rejected_member(text, entries):
    if "LK_BUNDLE_REJECT" not in text:
        raise ValueError("no failed bundle admission in supplied console")
    selected = {row["symbol"]: row["policy"] for row in entries}
    candidate = None
    for line in text.splitlines():
        direct = re.search(r"Caller passes invalid args into func#\d+ \('([^']+)'\)", line)
        validating = re.search(r"Validating ([\w.$]+)\(\) func#\d+", line)
        safe = re.search(r"Func#\d+ \('([^']+)'\) is safe for any args", line)
        if direct:
            candidate = direct[1]
        elif validating:
            candidate = validating[1]
        elif safe and safe[1] == candidate:
            candidate = None
    if candidate not in selected or selected[candidate] != "global":
        raise ValueError("rejection is not localized to a selected global member")
    return candidate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--console", type=Path, required=True)
    parser.add_argument("--entries", type=Path, required=True)
    parser.add_argument("--members", type=Path,
                        help="source member policies (defaults to entries' adjacent members.tsv)")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--abi-debug-plugin", type=Path)
    args = parser.parse_args()
    work = ROOT / ".build/lk-component-linker/route"
    work.mkdir(parents=True, exist_ok=True)
    lock = (work / "build.lock").open("w")
    fcntl.flock(lock, fcntl.LOCK_EX)
    with args.entries.open() as table:
        entries = list(csv.DictReader(table, delimiter="\t"))
    member_path = args.members or args.entries.parent / 'members.tsv'
    if member_path.exists():
        with member_path.open() as table:
            members = list(csv.DictReader(table, delimiter='\t'))
    else:
        members = [{k: row[k] for k in ('symbol', 'policy')} for row in entries]
    member = rejected_member(args.console.read_text(), members)
    args.out.mkdir(parents=True, exist_ok=True)
    ir = subprocess.check_output(["llvm-dis", args.input, "-o", "-"], text=True)
    entry_names = {row["entry"] for row in entries}
    source_names = {row["symbol"] for row in members}
    definitions = set(re.findall(r"^define .*?@([\w.$]+)\(", ir, re.M))
    if not source_names | entry_names <= definitions:
        raise ValueError("prepared module does not contain every selected entry/member")
    static = (definitions - source_names - entry_names) | {member}
    static |= {row["symbol"] for row in members if row["policy"] == "static"}
    (work / "retry-members.txt").write_text("\n".join(sorted(definitions - entry_names)) + "\n")
    (work / "retry-static.txt").write_text("\n".join(sorted(static)) + "\n")

    def run(name, *argv):
        with (args.out / (name + ".log")).open("w") as log:
            subprocess.run(list(map(str, argv)), stdout=log, stderr=subprocess.STDOUT,
                           cwd=ROOT, check=True)

    run("policy", ROOT / ".build/lk-component-linker/link", "--input", args.input.resolve(),
        "--members", work / "retry-members.txt", "--static-members", work / "retry-static.txt",
        *[arg for row in entries for arg in ("--entry", row["entry"])],
        "--out", work / "retry.bc", "--graph", args.out.resolve() / "calls.tsv",
        "--layout", args.out.resolve() / "layout.tsv")
    if args.abi_debug_plugin:
        run("abi-debug", "opt", "-load-pass-plugin=" + str(args.abi_debug_plugin.resolve()),
            "-passes=ebpfos-abi-debug,verify", work / "retry.bc", "-o", work / "described.bc")
        (work / "described.bc").replace(work / "retry.bc")
    try:
        run("codegen", "llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj", work / "retry.bc",
            "-o", args.out.resolve() / "component.o")
    except subprocess.CalledProcessError:
        if "Not supported instr: <MCInst 26>" not in (args.out / "codegen.log").read_text():
            raise
        run("assembly", "llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=asm", work / "retry.bc",
            "-o", work / "retry.s")
        canonicalize_bpf_assembly(work / "retry.s")
        run("assemble", "llvm-mc", "-triple=bpf", "-mcpu=v3", "-filetype=obj", work / "retry.s",
            "-o", args.out.resolve() / "component.o")
    run("btf-lines", "python3", ROOT / "tools/componentizer/whole_kernel/normalize_btf_ext.py",
        args.out.resolve() / "component.o", work / "normalized.o")
    (work / "normalized.o").replace(args.out / "component.o")
    for row in entries:
        row["policy"] = "static" if row["symbol"] in static else "global"
    with (args.out / "entries.tsv").open("w") as table:
        writer = csv.DictWriter(table, fieldnames=("symbol", "entry", "policy"), delimiter="\t")
        writer.writeheader(); writer.writerows(entries)
    for row in members:
        row['policy'] = 'static' if row['symbol'] in static else 'global'
    with (args.out / 'members.tsv').open('w') as table:
        writer = csv.DictWriter(table, fieldnames=('symbol', 'policy'), delimiter='\t')
        writer.writeheader(); writer.writerows(members)
    for name in ('interfaces.json', 'component-contract.json', 'component-imports.json', 'timings.tsv',
                 'scope-joins.tsv', 'scope-placement.json', 'address-arguments.json'):
        path = args.entries.parent / name
        if path.exists() and path.resolve() != (args.out / name).resolve():
            shutil.copyfile(path, args.out / name)
    (args.out / "policy-decision.json").write_text(json.dumps({
        "raw_rejection": str(args.console), "caller_context_retry": member,
        "admission": "not_run", "entries": entries,
    }, indent=2) + "\n")
    (work / "retry.bc").replace(work / "component.bc")
    (work / "retry.s").unlink(missing_ok=True)
    print(json.dumps({"caller_context_retry": member, "entries": entries}))


if __name__ == "__main__":
    main()
