#!/usr/bin/env python3
"""Count exact IR-site trace calls between guest syscall markers."""
import argparse
import collections
import csv
import pathlib
import re

from scale_report import family


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("console", type=pathlib.Path)
    p.add_argument("output", type=pathlib.Path)
    a = p.parse_args()
    lines = a.console.read_text(errors="replace").splitlines()
    assert any("E2_TRACE_BEGIN" in s for s in lines), "trace dump absent"
    assert any("E2_TRACE_END" in s for s in lines), "trace dump incomplete"
    capacity = next((re.search(r"entries-in-buffer/entries-written:\s*(\d+)/(\d+)", s)
                     for s in lines if "entries-in-buffer/entries-written" in s), None)
    assert capacity and capacity.group(1) == capacity.group(2), "trace entries lost"
    active = None
    counts = collections.Counter()
    sites = collections.Counter()
    completed = set()
    for line in lines:
        marker = re.search(r"E2OP (BEGIN|END) ([a-z0-9_]+)", line)
        if marker:
            state, operation = marker.groups()
            if state == "BEGIN":
                assert active is None, (active, operation)
                active = operation
            else:
                assert active == operation, (active, operation)
                completed.add(operation)
                active = None
        site = re.search(r"E2SITE:([^\s]+)", line)
        if site and active:
            parts = site.group(1).split(":")
            if len(parts) != 6:
                continue
            module, function, cls, field, mode, source_line = parts
            transaction = family(cls, field)
            counts[(active, transaction)] += 1
            sites[(active, module, function, cls, field, mode, source_line)] += 1
    assert active is None
    assert sites, "no instrumented crossing events"
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open("w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(("operation", "transaction_family", "executions"))
        for (op, transaction_name), count in sorted(counts.items()):
            w.writerow((op, transaction_name, count))
        for op in sorted(completed):
            w.writerow((op, "TOTAL", sum(v for (name, _), v in counts.items() if name == op)))
    detail = a.output.with_name("dynamic-sites.tsv")
    with detail.open("w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(("operation", "module", "function", "struct", "field", "mode", "source_line", "executions"))
        w.writerows((*key, value) for key, value in sorted(sites.items()))
    print(f"{len(completed)} operations, {sum(sites.values())} crossing executions, {detail}")


if __name__ == "__main__":
    main()
