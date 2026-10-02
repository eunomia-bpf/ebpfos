#!/usr/bin/env python3
"""Join a BusyBox function trace to the vmlinux function census by exact symbol."""

import argparse
import base64
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


CATEGORIES = ("boot", "mm", "process/exec", "sched/time", "irq",
              "syscall entry", "vfs + ramfs/tmpfs", "tty/serial", "pipe",
              "locking/rcu/workqueue", "other")
ENTRY = re.compile(r"\[\d+\].*?\d+\.\d+:\s+([^\s<]+)(?:\s+<([0-9a-fA-Fx]+)>)?")


def extract_trace(console, output):
    encoded = []
    in_data = False
    ended = False
    with console.open(errors="replace") as stream:
        for line in stream:
            line = line.strip()
            if line == "TRACE_DATA_BEGIN":
                in_data = True
            elif line == "TRACE_DATA_END":
                ended = True
                in_data = False
            elif in_data:
                if not re.fullmatch(r"[A-Za-z0-9+/=]+", line):
                    raise RuntimeError("serial console interrupted the encoded trace")
                encoded.append(line)
    if not ended or not encoded:
        raise RuntimeError("encoded function trace is incomplete")
    output.write_bytes(gzip.decompress(base64.b64decode("".join(encoded), validate=True)))


def trace_entries(console, trace):
    events = Counter()
    names = {}
    entries_per_cpu = []
    overruns = []
    dropped = []
    commit_overruns = []
    tracer = None
    tracing_on = None
    markers = set()
    with console.open(errors="replace") as stream:
        for line in stream:
            line = line.strip()
            if line.startswith("TRACE_TRACER "):
                tracer = line.split(" ", 1)[1]
            elif line.startswith("TRACE_ON "):
                tracing_on = line.split(" ", 1)[1]
            elif line in ("BUSYBOX_BOOT_OK", "BUSYBOX_TEST_DONE"):
                markers.add(line)
            elif line.startswith("entries:"):
                entries_per_cpu.append(int(line.split(":", 1)[1].strip()))
            elif line.startswith("overrun:"):
                overruns.append(int(line.split(":", 1)[1].strip()))
            elif line.startswith("commit overrun:"):
                commit_overruns.append(int(line.split(":", 1)[1].strip()))
            elif line.startswith("dropped events:"):
                dropped.append(int(line.split(":", 1)[1].strip()))
    with trace.open(errors="replace") as stream:
        for line in stream:
            match = ENTRY.search(line)
            if not match:
                continue
            name, address = match.groups()
            key = address.lower() if address else name
            events[key] += 1
            names[key] = name
    if markers != {"BUSYBOX_BOOT_OK", "BUSYBOX_TEST_DONE"}:
        raise RuntimeError(f"incomplete workload markers: {markers}")
    if tracer != "function" or tracing_on != "1":
        raise RuntimeError(f"function tracing was not active from init: {tracer}, {tracing_on}")
    if not events:
        raise RuntimeError("function trace is missing or empty")
    if (len(entries_per_cpu) != 4 or sum(entries_per_cpu) != sum(events.values()) or
            len(overruns) != 4 or any(overruns) or len(dropped) != 4 or
            any(dropped) or len(commit_overruns) != 4 or any(commit_overruns)):
        raise RuntimeError("trace data loss or inconsistent four-CPU stats: "
                           f"{entries_per_cpu}, {overruns}, {dropped}, "
                           f"{commit_overruns}")
    return events, names, entries_per_cpu


def source_paths(vmlinux, addresses):
    result = {}
    for start in range(0, len(addresses), 500):
        batch = addresses[start:start + 500]
        output = subprocess.check_output(
            ["addr2line", "-e", str(vmlinux), *
             ["0x" + value.removeprefix("0x") for value in batch]],
            text=True).splitlines()
        if len(output) != len(batch):
            raise RuntimeError("addr2line returned incomplete source locations")
        for address, location in zip(batch, output):
            result[address] = location.rsplit(":", 1)[0]
    return result


def category(source):
    path = source.split("kernel-src/", 1)[-1]
    if path.startswith("init/"):
        return "boot"
    if path == "fs/pipe.c":
        return "pipe"
    if path == "mm/shmem.c":
        return "vfs + ramfs/tmpfs"
    if path.startswith(("kernel/locking/", "kernel/rcu/")) or path == "kernel/workqueue.c":
        return "locking/rcu/workqueue"
    if path.startswith("drivers/tty/"):
        return "tty/serial"
    if path.startswith(("arch/x86/entry/", "kernel/entry/")):
        return "syscall entry"
    if path.startswith(("kernel/irq/", "arch/x86/kernel/apic/")) or path == "kernel/softirq.c":
        return "irq"
    if path.startswith(("kernel/sched/", "kernel/time/")) or path.startswith("arch/x86/kernel/tsc"):
        return "sched/time"
    if path in ("fs/exec.c", "kernel/fork.c", "kernel/exit.c", "kernel/signal.c",
                "kernel/cred.c", "kernel/pid.c", "kernel/task_work.c"):
        return "process/exec"
    if path.startswith(("mm/", "arch/x86/mm/")):
        return "mm"
    if path.startswith("fs/"):
        return "vfs + ramfs/tmpfs"
    return "other"


def read_baseline(path):
    by_name = defaultdict(list)
    with path.open() as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            by_name[row["function"]].append(row)
    return by_name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--vmlinux", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True,
                        help="whole-kernel census vmlinux coverage.tsv")
    parser.add_argument("--trace-kernel-revision", required=True)
    parser.add_argument("--same-image", action="store_true",
                        help="trace and per-function census use the same guest image")
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    raw = args.raw.resolve()
    extract_trace(raw / "console.log", raw / "trace.txt")
    events, names, entries_per_cpu = trace_entries(raw / "console.log", raw / "trace.txt")
    addresses = sorted(key for key in events if re.fullmatch(r"(?:0x)?[0-9a-f]+", key))
    locations = source_paths(args.vmlinux, addresses)
    baseline = read_baseline(args.baseline)
    guest_cases = {}
    guest_failure = None
    if args.same_image:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] /
                               "tools/componentizer/whole_kernel"))
        from run import failure, guest_failure, guest_results
        for path in sorted((args.baseline.parent / "guests").glob("*/guest.log")):
            guest_cases.update(guest_results(path.read_text(errors="replace")))
    groups = defaultdict(Counter)
    failures = Counter()
    matches = Counter()
    with (raw / "executed-functions.tsv").open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("function", "address", "events", "source", "subsystem",
                         "join", "bpf_codegen", "verified", "first_failure"))
        for key in sorted(events, key=lambda item: (names[item], item)):
            name = names[key]
            candidates = baseline.get(name, [])
            match = "exact" if len(candidates) == 1 else (
                "ambiguous" if candidates else "unmatched")
            row = candidates[0].copy() if match == "exact" else {}
            if row.get("first_failure") == "verifier_reject" and guest_failure:
                row["first_failure"] = guest_failure(guest_cases.get(row["id"], ""))
            elif row.get("first_failure") == "llvm_error" and args.same_image:
                folder = Path(row["evidence"].split(";", 1)[0])
                details = "".join((folder / suffix).read_text(errors="replace")
                                  for suffix in ("codegen-asm.log", "codegen-mc.log")
                                  if (folder / suffix).exists())
                if details:
                    row["first_failure"] = failure("codegen", details)
            source = locations.get(key, "??")
            if source == "??" and row:
                source = row["source"]
            subsystem = category(source)
            groups[subsystem]["executed"] += 1
            groups[subsystem][match] += 1
            matches[match] += 1
            if row.get("bpf_codegen") == "pass":
                groups[subsystem]["compiled"] += 1
            if row.get("verified") == "pass":
                groups[subsystem]["verified"] += 1
            elif row.get("first_failure"):
                failures[row["first_failure"]] += 1
            writer.writerow((name, key if key in locations else "", events[key],
                             source, subsystem, match, row.get("bpf_codegen", ""),
                             row.get("verified", ""), row.get("first_failure", "")))
    total = len(events)
    compiled = sum(group["compiled"] for group in groups.values())
    verified = sum(group["verified"] for group in groups.values())
    image_hash = (raw / "image.sha256").read_text().split()[0]
    if args.same_image:
        inputs = json.loads((args.baseline.parent / "inputs.json").read_text())
        measured = hashlib.sha256(Path(inputs["image"]).read_bytes()).hexdigest()
        guest_hashes = {path.read_text().split()[0] for path in
                        (args.baseline.parent / "guests").glob("*/kernel-image.sha256")}
        if measured != image_hash or guest_hashes != {image_hash}:
            raise RuntimeError("trace and verifier guest images differ")
    source_label = ("the matching-image vmlinux LTO census" if args.same_image
                    else "the earlier whole-kernel vmlinux LTO baseline")
    verifier_label = ("the matching image's" if args.same_image
                      else "that baseline's")
    lines = [
        "# Minimal BusyBox kernel execution set",
        "",
        f"Trace kernel revision: `{args.trace_kernel_revision}`; image SHA-256: "
        f"`{image_hash}`. Real KVM guest: four vCPUs, function tracer enabled "
        "after `/init` mounted tracefs, tracing stopped after "
        "`busybox sh -c 'echo EBPFOS | cat; cat /hello'` returned. "
        f"Per-CPU entries: `{entries_per_cpu}`; overruns and dropped events: zero.",
        "",
        f"**{total:,} distinct ftrace-visible kernel function addresses executed** "
        f"in {sum(events.values()):,} entries. By exact symbol name against "
        f"{source_label}: {matches['exact']:,} joined, "
        f"{compiled:,} compiled to BPF, {verified:,} accepted by {verifier_label} "
        f"stock verifier; {matches['unmatched']:,} unmatched and "
        f"{matches['ambiguous']:,} ambiguous.",
        "",
        "| Subsystem | Executed | Exact join | BPF compiled | Guest verified | Unmatched | Ambiguous |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    if args.same_image:
        fallback = sum(row["bpf_codegen"] == "pass" and
                       (Path(row["evidence"].split(";", 1)[0]) /
                        "codegen-mc.log").exists()
                       for candidates in baseline.values() for row in candidates)
        lines[6:6] = [f"{fallback} BPF objects used LLVM assembly output plus "
                      "`llvm-mc` ELF emission after direct LLVM object emission "
                      "failed. Every emitted object was submitted to the stock "
                      "guest loader.", ""]
    for name in CATEGORIES:
        group = groups[name]
        lines.append(f"| {name} | {group['executed']:,} | {group['exact']:,} | "
                     f"{group['compiled']:,} | {group['verified']:,} | "
                     f"{group['unmatched']:,} | {group['ambiguous']:,} |")
    lines.extend([
        f"| **Total** | **{total:,}** | **{matches['exact']:,}** | "
        f"**{compiled:,}** | **{verified:,}** | **{matches['unmatched']:,}** | "
        f"**{matches['ambiguous']:,}** |",
        "", "## First failures among exact-joined executed functions", "",
        "| Pattern | Functions |", "| --- | ---: |",
    ])
    for pattern, count in failures.most_common():
        lines.append(f"| `{pattern}` | {count:,} |")
    lines.extend([
        "", "Subsystems use DWARF source paths in the traced image. The boot "
        "row excludes kernel startup and the initial tracefs mounts, which "
        "precede the trace window. The join uses exact symbol names only. " +
        ("The trace and verifier runs use the same image. " if args.same_image else
         "The trace kernel has a different configuration and revision from "
         "the earlier Clang LTO baseline, so those outcomes are comparisons, "
         "not verifier results for the traced image. ") +
        "ftrace omits inline, assembly and "
        "uninstrumented functions; the executed count is a lower bound. "
        "Arena compat isolation is not verification.",
        "", f"Raw console, per-CPU stats and per-function join: `{args.raw}`. "
        f"Compiler and guest logs: `{args.baseline.parent}`.", "",
    ])
    args.report.write_text("\n".join(lines))
    print(f"executed={total} exact={matches['exact']} bpf={compiled} verified={verified}")


if __name__ == "__main__":
    main()
