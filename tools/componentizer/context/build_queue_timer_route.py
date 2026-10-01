#!/usr/bin/env python3
"""Derive a queue timer registration route from native BTF and source IR."""
import argparse
import json
from pathlib import Path
import re
import subprocess

from build_route import field_offset, pahole


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("contract", type=Path)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--provider", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    spec = json.loads(args.contract.read_text())
    modules = list(args.build.resolve().rglob(f"{spec['module']}.ko"))
    if len(modules) != 1:
        raise ValueError(f"expected one native {spec['module']}.ko")
    owner = pahole(spec["owner_type"], modules[0])
    device = pahole(spec["device_type"], modules[0])
    ir = subprocess.check_output(["llvm-dis", "-o", "-",
                                  str(args.provider / "callback.bc")], text=True)
    intervals = set(re.findall(r"call i64 @hrtimer_forward\([^\n]*, i64 noundef (\d+)\)", ir))
    if len(intervals) != 1:
        raise ValueError("expected one constant hrtimer_forward interval")
    args.out.mkdir(parents=True, exist_ok=True)
    route = args.out / "queue-timer-route.tsv"
    route.write_text("\t".join(map(str, (
        spec["callback"],
        field_offset(owner, spec["timer_field"]),
        field_offset(owner, spec["queue_field"]),
        field_offset(owner, spec["counter_field"]),
        field_offset(owner, spec["device_field"]),
        field_offset(device, spec["rate_field"]),
        intervals.pop()))) + "\n")
    print(route)


if __name__ == "__main__":
    main()
