#!/usr/bin/env python3
"""Classify actual load stages; never count pre-verifier failures as rejections."""
import collections
import csv
import json
import pathlib
import re
import subprocess
import sys


def first_error(lines):
    patterns = ("invalid", "expected", "unbounded", "stack", "loop",
                "too many", "not allowed", "not supported", "cannot",
                "unknown", "type=", "R0 !read_ok", "R1 !read_ok",
                "call to", "jump", "arg#", "doesn't match")
    for line in lines:
        line = line.strip()
        if line.startswith(("stack use/def", "subprog#", "func#", "topo_order",
                            "Validating ")):
            continue
        if line and not re.match(r"^(\d+:|from \d+ to \d+)", line) and \
                any(word in line.lower() for word in patterns):
            return line
    return next((line.strip() for line in lines if line.strip()), "")


def libbpf_error(block):
    messages = re.findall(r"^libbpf:.*$", block, re.M)
    for phrase in ("failed to find BTF", "unrecognized extern",
                   "not found in kernel", "BTF loading error",
                   "unrecognized relo", "failed to resolve"):
        for message in messages:
            if phrase in message:
                return message.strip()
    return next((message.strip() for message in messages
                 if "failed" in message), "libbpf load error")


def category(reason):
    reason = reason.lower()
    for label, words in (
        ("pointer or argument type", ("type=", "arg#", "expected=", "ptr_", "pointer")),
        ("stack", ("stack", "invalid write to stack", "invalid read from stack")),
        ("loop or jump", ("loop", "jump", "back-edge")),
        ("unsupported operation", ("not supported", "not allowed", "unknown func",
                                   "unknown opcode")),
        ("instruction limit", ("too many insn", "processed", "complexity")),
    ):
        if any(word in reason for word in words):
            return label
    return "other verifier rejection"


def elf_insns(path):
    if not path:
        return "NA"
    output = subprocess.run(["llvm-readelf", "-W", "-S", path],
                            capture_output=True, text=True, check=True).stdout
    sizes = re.findall(r"^\s*\[\s*\d+\]\s+(\.text|socket)\s+PROGBITS\s+"
                       r"\S+\s+\S+\s+([0-9a-fA-F]+)", output, re.M)
    return sum(int(size, 16) for _, size in sizes) // 8


def main():
    run = pathlib.Path(sys.argv[1])
    cases = json.loads((run / "cases.json").read_text())
    guest = (run / "guest.log").read_text(errors="replace")
    blocks = dict(re.findall(r"F_CASE_BEGIN ([^\r\n]+)\s*(.*?)F_CASE_END \1",
                             guest, re.S))
    rows = []
    for case in cases:
        key = f'{case["unit"]}__{case["function"]}__{case["mode"]}'
        block = blocks.get(key, "")
        log_match = re.search(r"VERIFIER_LOG_BEGIN\s*(.*?)\s*VERIFIER_LOG_END",
                              block, re.S)
        verifier_log = log_match.group(1) if log_match else ""
        processed = re.findall(r"processed (\d+) insns", verifier_log)
        reason = ""
        if case["compile_rc"]:
            status = "compile_error"
            log = pathlib.Path(case["object"] or run / case["unit"] /
                               case["mode"] / case["function"] / "missing")
            log = log.parent / "object.log"
            reason = first_error(log.read_text(errors="replace").splitlines()) \
                if log.exists() else "compiler failed"
        elif not block:
            status = "missing_guest_result"
        elif "OPEN_FAIL" in block:
            status = "libbpf_open_error"
            reason = libbpf_error(block)
        elif re.search(r"LOAD_RESULT 0(?:\r?\n|$)", block):
            status = "verified"
        elif "LOAD_RESULT" in block and verifier_log.strip():
            status = "verifier_rejected"
            reason = first_error(verifier_log.splitlines())
        elif "LOAD_RESULT" in block:
            status = "load_error_before_verifier"
            reason = libbpf_error(block)
        else:
            status = "loader_error"
            reason = first_error(block.splitlines())
        rows.append({"unit": case["unit"], "function": case["function"],
                     "mode": case["mode"], "status": status,
                     "first_reason": reason, "processed_insns":
                     max(map(int, processed)) if processed else "NA",
                     "undefined_count": len(case.get("undefined", [])),
                     "elf_insns": elf_insns(case["object"])})
    with (run / "per-function.tsv").open("w") as output:
        writer = csv.DictWriter(output, fieldnames=rows[0].keys(), delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)
    counts = collections.Counter((row["mode"], row["status"]) for row in rows)
    summary = {mode: {status: count for (m, status), count in counts.items()
                      if m == mode} for mode in ("closure", "function")}
    reasons = collections.Counter(category(row["first_reason"]) for row in rows
                                  if row["mode"] == "function" and
                                  row["status"] == "verifier_rejected")
    pairs = collections.defaultdict(dict)
    for row in rows:
        pairs[row["unit"], row["function"]][row["mode"]] = row
    larger = [key for key, pair in pairs.items()
              if pair["closure"]["elf_insns"] > pair["function"]["elf_insns"]]
    (run / "aggregate.json").write_text(json.dumps({"counts": summary,
        "per_function_verifier_rejections": reasons.most_common(),
        "larger_closure_objects": len(larger),
        "largest_closure_elf_insns": max(row["elf_insns"] for row in rows
                                          if row["mode"] == "closure"),
        "largest_function_elf_insns": max(row["elf_insns"] for row in rows
                                           if row["mode"] == "function")},
        indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
