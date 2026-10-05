#!/usr/bin/env python3
"""Report observed timing batches; consumes logs only, not source or IR."""
import statistics
import sys
from collections import defaultdict
from pathlib import Path

lines = Path(sys.argv[1]).read_text().splitlines()
assert "S_SLOT_TIMING_GUEST_EXIT status=0" in lines
assert "S_SLOT_CLOCK hpet" in lines and "S_SLOT_CLOCK_END hpet" in lines
assert any(line.startswith("S_SLOT_TIMING_PASS ") for line in lines)
assert not any("S_SLOT_FAIL " in line for line in lines)
rows = defaultdict(dict)
for line in lines:
    if not line.startswith("S_SLOT_BATCH "):
        continue
    row = dict(item.split("=", 1) for item in line.split()[1:])
    key = (row["mode"], int(row["sample"]))
    count = int(row["calls"])
    assert count in (2048, 4096) and count not in rows[key]
    rows[key][count] = int(row["ns"])
names = ("native", "linked", "native-lease-global", "native-lease-context", "gate-lease",
         "callbacks-indirect", "callbacks-direct", "accounting", "step-scope", "jit")
print("HPET, 4 vCPUs; paired 2048/4096 batches, 2 warmups and 31 retained pairs.")
print("Slope removes constant batch clock cost. Isolated stages are not additive path attribution.")
for name in names:
    pairs = [rows[(name, round)] for round in range(33)]
    assert all(set(pair) == {2048, 4096} for pair in pairs)
    slopes = [(p[4096] - p[2048]) / 2048 for p in pairs[2:]]
    costs = [p[4096] / 4096 for p in pairs[2:]]
    print(f"{name}: paired_slope={statistics.median(slopes):.3f} ns/call "
          f"p10={sorted(slopes)[3]:.3f} p90={sorted(slopes)[27]:.3f} "
          f"4096_batch_median={statistics.median(costs):.3f} ns/call")
