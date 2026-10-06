#!/usr/bin/env python3
"""Report observed timing batches; consumes logs only, not source or IR."""
import statistics
import sys
from pathlib import Path
from timing_rows import dispersion, read_batches

lines = Path(sys.argv[1]).read_text().splitlines()
assert "S_SLOT_TIMING_GUEST_EXIT status=0" in lines
assert "S_SLOT_CLOCK hpet" in lines and "S_SLOT_CLOCK_END hpet" in lines
assert any(line.startswith("S_SLOT_TIMING_PASS ") for line in lines)
assert not any("S_SLOT_FAIL " in line for line in lines)
rows, small, large, repeats = read_batches(lines, "S_SLOT", 1)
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
        assert f"S_SLOT_TIMING_COUNTS backend={name} entries={33 * (small + large)} active=0" in lines
assert observed_names == set(names)
assert set(rows) == {(name, round) for name in names for round in range(33)}
print(f"HPET, 4 vCPUs; paired {small}/{large} calls, {repeats} sub-batches, "
      "2 warmups and 31 retained pairs.")
print("Slope estimates constant clock cost; pauses can make slopes negative. No retained pair is filtered.")
print("Isolated stages are not additive path attribution; absolute costs include batch clock reads.")
slopes_by_name = {}
for name in names:
    pairs = [rows[(name, round)] for round in range(33)]
    assert all(set(pair) == {small, large} for pair in pairs)
    slopes = [(p[large] - p[small]) / (large - small) for p in pairs[2:]]
    slopes_by_name[name] = slopes
    costs = [p[large] / large for p in pairs[2:]]
    print(f"{name}: paired_slope={statistics.median(slopes):.3f} ns/call "
          f"{dispersion(slopes)} negative_pairs={sum(s < 0 for s in slopes)} "
          f"{large}_batch_median={statistics.median(costs):.3f} ns/call "
          f"absolute_{dispersion(costs)}")
for name in argument_names:
    if name in slopes_by_name:
        deltas = [new - old for new, old in zip(slopes_by_name[name], slopes_by_name[name[:-5]])]
        print(f"{name}: paired_API_delta={statistics.median(deltas):.3f} ns/call "
              f"p10={sorted(deltas)[3]:.3f} p90={sorted(deltas)[27]:.3f}")
