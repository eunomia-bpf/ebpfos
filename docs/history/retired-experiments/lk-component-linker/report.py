#!/usr/bin/env python3
"""Report kernel function copies and measured shared-member placement choices.

Costs describe this fixture/image, not the BusyBox composed entry path. JIT
bytes exclude trampolines, maps and program metadata. Never choose an unmeasured
member's placement from these numbers.
"""
import argparse
import json
from pathlib import Path
import re
import statistics


def report(console):
    records = []
    for line in console.splitlines():
        if line.startswith("LK_FUNCTION ") or line.startswith("LK_PROGRAM "):
            records.append(dict(re.findall(r"(\w+)=([^\s]+)", line)))
    functions = [r for r in records if "symbol" in r]
    programs = [r for r in records if "id" in r]
    samples = {}
    for mode, number, calls, elapsed in re.findall(
            r"LK_SAMPLE mode=(\S+) sample=(\d+) calls=(\d+) body_ns=(\d+)", console):
        if int(number) >= 3:
            samples.setdefault(mode, []).append(int(elapsed) / int(calls))
    costs = {mode: {"median_ns": statistics.median(values), "min_ns": min(values),
                    "max_ns": max(values), "samples": len(values)}
             for mode, values in sorted(samples.items())}

    def copies(path, symbol):
        matches = [r for r in functions if r["path"] == path and r["symbol"] == symbol]
        return {"copies": len(matches), "jited_bytes": sum(int(r["jited_bytes"]) for r in matches)}

    copied = copies("/target.o", "lk_import")
    shared = copies("/export.o", "lk_export")
    stubs = copies("/stubs.o", "lk_import")
    decision = "unmeasured"
    if all(mode in costs for mode in ("copy-first", "copy-second", "dynamic-first", "dynamic-second")):
        copy_cost = statistics.mean(costs[mode]["median_ns"] for mode in ("copy-first", "copy-second"))
        dynamic_cost = statistics.mean(costs[mode]["median_ns"] for mode in ("dynamic-first", "dynamic-second"))
        decision = "per_entry_copy" if copy_cost <= dynamic_cost else "dynamic_export"
    return {"scope": "synthetic fixture, not cohort admission or BusyBox composition",
            "programs_loaded": len(programs), "costs": costs,
            "cohort_admitted": 0, "linked_composed": 0,
            "shared_members": [{"symbol": "lk_import", "entry_programs": copied["copies"],
                                "per_entry_copy": copied, "dynamic_body": shared,
                                "dynamic_stubs": stubs, "selected": decision,
                                "objective": "lowest mean of per-entry median call costs"}],
            "programs": programs,
            "verification_us": list(map(int, re.findall(r"verification time (\d+) usec", console)))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("console", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = report(args.console.read_text(errors="replace"))
    args.out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({key: result[key] for key in
                      ("programs_loaded", "cohort_admitted", "costs", "shared_members", "linked_composed")}))


if __name__ == "__main__":
    main()
