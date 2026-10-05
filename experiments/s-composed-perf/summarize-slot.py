#!/usr/bin/env python3
"""Summarize experiment output; never read or generate source or IR."""
import statistics
import sys
from collections import defaultdict
from pathlib import Path

console = Path(sys.argv[1]).read_text().splitlines()
if "S_SLOT_PASS" not in console or "S_SLOT_GUEST_EXIT status=0" not in console:
    raise SystemExit("incomplete guest: execution checks did not finish")
if "S_SLOT_CLOCK tsc" not in console or "S_SLOT_CLOCK_END tsc" not in console:
    raise SystemExit("timing invalid: TSC was not selected throughout the run")
samples = defaultdict(list)
stages = defaultdict(list)
for line in console:
    if not line.startswith(("S_SLOT_SAMPLE ", "S_SLOT_STAGE ")):
        continue
    row = dict(item.split("=", 1) for item in line.split()[1:])
    if int(row["sample"]) >= 2:
        target = stages if line.startswith("S_SLOT_STAGE ") else samples
        target[row["mode"]].append(int(row["ns"]) / int(row["calls"]))
for mode in ("native", "control", "direct", "borrowed", "component", "linked", "typed-native", "btf-native"):
    values = samples[mode]
    if len(values) != 31:
        raise SystemExit(f"incomplete {mode}: {len(values)} samples")
    print(f"{mode}: median={statistics.median(values):.3f} ns "
          f"p10={sorted(values)[3]:.3f} p90={sorted(values)[27]:.3f} n=31")
base = statistics.median(samples["control"])
new = statistics.median(samples["direct"])
print(f"direct vs original C entry: {new-base:+.3f} ns ({(new/base-1)*100:+.2f}%)")
print(f"direct / linked: {new/statistics.median(samples['linked']):.3f}")
owned = statistics.median(samples["direct"])
borrowed = statistics.median(samples["borrowed"])
print(f"borrowed vs owned: {borrowed-owned:+.3f} ns ({(borrowed/owned-1)*100:+.2f}%)")
for mode, values in stages.items():
    if len(values) != 31:
        raise SystemExit(f"incomplete stage {mode}: {len(values)} samples")
    print(f"stage {mode}: median={statistics.median(values):.3f} ns "
          f"p10={sorted(values)[3]:.3f} p90={sorted(values)[27]:.3f} n=31")
