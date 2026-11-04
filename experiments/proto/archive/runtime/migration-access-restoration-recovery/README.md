# Recovering accepted work after the producer returns

**Question.** After failed restoration leaves accepted work claimed, can later
recovery use the current payload, or must the original fields survive producer return?

**Setup.** A producer claims the payload, reserves pending work and saves the
original offset/increment and validity in three shared journal words. It prepares
new fields and really fails
publication (-E2BIG) and restoration (-EEXIST). It removes only its failed count
contribution, retains the payload claim and returns. Later recovery claims phase
2→3, restores either the current prepared fields or the journal's original fields,
clears validity and releases phase 3→1. The accepted continuation then runs.
Repeated recovery is tried before and after completion. Sixteen trials per policy
run the same C steps in separate native Linux and stock-JIT KVM guests.

**Result.** All **16 saved-field recoveries per guest** restore the accepted
increment and complete correctly. All **16 current-field recoveries per guest**
finish with the counter **two too high**, despite successful restoration,
zero pending and balanced access release. Recovery itself never changes pending;
all **64 repeated attempts per guest refuse** without reviving completed work.
Markers stay intact. Each guest records 32 actual -7 publication failures,
32 actual -17 initial restoration failures and 32 successful recovery restorations.

Native/JIT match **64 cases / 1,088 snapshots / 128 reports / 1,024 entries**.
All **32 stock loads admit** (607 BPF instructions / 3,260 JIT bytes), with
unchanged budgets. First builds, guests and extraction pass; timeouts,
recursion misses and unexpected execution/helper errors are zero.

**What it teaches.** Exclusive recovery and a successful store cannot reconstruct
original fields from a payload already changed by failed preparation. Retaining
those fields across return preserves the increment in this finite schedule;
this is not a general recovery protocol or compiler lowering.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[stages](stages.csv), [reports](reports.csv), [attempts](attempts.csv),
[differential](differential.csv), [admission](admission.csv), [maps](maps.csv),
[layouts](layouts.csv), and the
[existing lesson](../../../../../archive/lessons/hash-map-value-reuse.md).
Raw: `results/proto-migration-access-restoration-recovery-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-restoration-recovery/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-restoration-recovery/extract.py --run results/NEW-RUN
```

C is prototype input; C++ uses libbpf's C API; Python orchestrates and extracts.
Canonical IR, BTF, libraries and images are reused in place.
