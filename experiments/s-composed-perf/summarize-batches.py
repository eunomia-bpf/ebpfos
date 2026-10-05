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
batch_sizes = set()
repeat_counts = set()
for line in lines:
    if not line.startswith("S_SLOT_BATCH "):
        continue
    row = dict(item.split("=", 1) for item in line.split()[1:])
    key = (row["mode"], int(row["sample"]))
    count = int(row["calls"])
    repeats = int(row.get("sub_batches", "1"))
    base_count = int(row.get("base_calls", count))
    assert repeats in (1, 8) and base_count in (2048, 4096)
    assert count == repeats * base_count and count not in rows[key]
    batch_sizes.add(count)
    repeat_counts.add(repeats)
    rows[key][count] = int(row["ns"])
assert len(batch_sizes) == 2 and len(repeat_counts) == 1
small, large = sorted(batch_sizes)
repeats, = repeat_counts
names = ("native", "linked", "native-lease-global", "native-lease-context", "gate-lease",
         "callbacks-indirect", "callbacks-direct", "accounting", "step-scope", "jit")
argument_names = ("native-lease-global-args", "native-lease-context-args")
observed_names = {name for name, _ in rows}
if observed_names & set(argument_names):
    names += argument_names
slot_names = ("native-slot-raw", "native-slot-context")
if observed_names & set(slot_names):
    names += slot_names
    for name in slot_names:
        assert f"S_SLOT_TIMING_COUNTS backend={name} entries=1622016 active=0" in lines
assert observed_names == set(names)
assert set(rows) == {(name, round) for name in names for round in range(33)}
print(f"HPET, 4 vCPUs; paired {small}/{large} calls, {repeats} sub-batches, "
      "2 warmups and 31 retained pairs.")
print("Slope removes constant batch clock cost. Isolated stages are not additive path attribution.")
slopes_by_name = {}
for name in names:
    pairs = [rows[(name, round)] for round in range(33)]
    assert all(set(pair) == {small, large} for pair in pairs)
    slopes = [(p[large] - p[small]) / (large - small) for p in pairs[2:]]
    slopes_by_name[name] = slopes
    costs = [p[large] / large for p in pairs[2:]]
    print(f"{name}: paired_slope={statistics.median(slopes):.3f} ns/call "
          f"p10={sorted(slopes)[3]:.3f} p90={sorted(slopes)[27]:.3f} "
          f"{large}_batch_median={statistics.median(costs):.3f} ns/call")
for name in argument_names:
    if name in slopes_by_name:
        deltas = [new - old for new, old in zip(slopes_by_name[name], slopes_by_name[name[:-5]])]
        print(f"{name}: paired_API_delta={statistics.median(deltas):.3f} ns/call "
              f"p10={sorted(deltas)[3]:.3f} p90={sorted(deltas)[27]:.3f}")
