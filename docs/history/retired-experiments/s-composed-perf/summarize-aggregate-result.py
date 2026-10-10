#!/usr/bin/env python3
"""Report checked guest batches; no source/IR processing or code generation."""
import statistics
import sys
from collections import defaultdict
from pathlib import Path

lines = Path(sys.argv[1]).read_text().splitlines()
assert "S_RESULT_GUEST_EXIT status=0" in lines
assert "S_RESULT_CLOCK hpet" in lines and "S_RESULT_CLOCK_END hpet" in lines
assert not any(line.startswith("S_RESULT_FAIL ") for line in lines)
rows = defaultdict(dict)
for line in lines:
    if not line.startswith("S_RESULT_BATCH "):
        continue
    row = dict(item.split("=", 1) for item in line.split()[1:])
    key = int(row["kind"]), int(row["native"]), int(row["sample"])
    count = int(row["calls"])
    assert count in (16384, 32768) and count not in rows[key]
    rows[key][count] = int(row["ns"])
assert set(rows) == {(kind, native, sample) for kind in range(4)
                     for native in range(2) for sample in range(33)}
print("HPET, four vCPUs, eight checked sub-batches; paired 16384/32768 calls,")
print("alternating order, two warmups and 31 retained pairs; native C result bytes checked.")
for kind, name in enumerate(("nested-bitfields", "integer-union", "small-bitfields", "two-register-record")):
    assert f"S_RESULT_TIMING_PASS kind={kind} entries=1622016 active=0 fallback=0" in lines
    for native in (1, 0):
        pairs = [rows[kind, native, sample] for sample in range(2, 33)]
        assert all(set(pair) == {16384, 32768} for pair in pairs)
        slopes = sorted((pair[32768] - pair[16384]) / 16384 for pair in pairs)
        path = "native" if native else "compiled"
        print(f"{name}-{path}: paired_slope={statistics.median(slopes):.3f} ns/call "
              f"p10={slopes[3]:.3f} p90={slopes[27]:.3f}")
