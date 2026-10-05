#!/usr/bin/env python3
"""Report the generated native bridge's checked HPET batches from guest logs."""
import statistics
import sys
from collections import defaultdict
from pathlib import Path

lines = Path(sys.argv[1]).read_text().splitlines()
assert "S_BRIDGE_GUEST_EXIT status=0" in lines
assert "S_BRIDGE_CLOCK hpet" in lines and "S_BRIDGE_CLOCK_END hpet" in lines
assert not any("S_BRIDGE_FAIL " in line for line in lines)
rows = defaultdict(dict)
for line in lines:
    if not line.startswith("S_BRIDGE_BATCH "):
        continue
    row = dict(item.split("=", 1) for item in line.split()[1:])
    key, count = (row["mode"], int(row["sample"])), int(row["calls"])
    assert count not in rows[key]
    rows[key][count] = int(row["ns"])
names = ("native-oracle", "compiled-bridge")
if any(name == "compiled-packed" for name, sample in rows):
    names += ("native-packed", "compiled-packed")
    for kind in (0,2):
        assert f"S_BRIDGE_TIMING_PASS kind={kind} compiled_entries=1622016 active=0 failures=0" in lines
else:
    assert "S_BRIDGE_TIMING_PASS compiled_entries=1622016 active=0 failures=0" in lines
if any(name == "compiled-pointer" for name, sample in rows):
    names += ("native-pointer", "compiled-pointer")
    assert "S_BRIDGE_TIMING_PASS kind=4 compiled_entries=1622016 active=0 failures=0" in lines
    rebinds = {}
    for line in lines:
        if not line.startswith("S_BRIDGE_REBIND kind="):
            continue
        row = dict(item.split("=", 1) for item in line.split()[1:])
        kind = int(row["kind"])
        assert kind not in rebinds
        assert row["replacements"] == "128" and row["callers"] == "2"
        assert int(row["calls"]) > 0 and row["calls"] == row["compiled"] == row["entries"]
        assert all(row[field] == "0" for field in ("fallback", "mismatches", "active"))
        rebinds[kind] = row
    assert set(rebinds) == {0, 1}
assert set(rows) == {(name, sample) for name in names for sample in range(33)}
assert all(set(pair) == {16384, 32768} for pair in rows.values())
print("HPET, 4 vCPUs; eight checked sub-batches per sample, paired 16384/32768 calls,")
print("alternating path and batch order; two warmups and 31 retained pairs.")
print("Complete native bridges include their compiler-emitted compiled counters.")
slopes = {}
for name in names:
    pairs = [rows[name, sample] for sample in range(2, 33)]
    slopes[name] = [(pair[32768] - pair[16384]) / 16384 for pair in pairs]
    costs = [pair[32768] / 32768 for pair in pairs]
    ordered = sorted(slopes[name])
    print(f"{name}: paired_slope={statistics.median(ordered):.3f} ns/call "
          f"p10={ordered[3]:.3f} p90={ordered[27]:.3f} "
          f"32768_batch_median={statistics.median(costs):.3f} ns/call")
for native, compiled in zip(names[::2],names[1::2]):
    deltas = sorted(c - n for c, n in zip(slopes[compiled],slopes[native]))
    print(f"paired_overhead mode={compiled} median={statistics.median(deltas):.3f} ns/call "
          f"p10={deltas[3]:.3f} p90={deltas[27]:.3f}")
