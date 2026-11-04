# Placement and accounting in RT's linked scheduler object

Question: do the large accounting gains survive linking into RT's actual
121-original object, and does inlining a compiled callee reduce the previously
untimed `place_entity` body cost? This is the linked-object follow-up to the
[isolated accounting study](../sched-cputime-body-cost/README.md).

Setup: freeze RT's published timed-loop object, including real typed Linux
globals and all **356 source-write declarations**. Compare separate native and
compiled KVM guests, one TSC clock, direct patched call sites, five resident
copies, identical initialized inputs. All four complete objects pass ordinary
verification both as syscall programs and in RT's non-sleepable replacement
load context; **24 admissions**, unchanged verifier/JIT/limits.

Median ns/source call, median of five copy medians for 32-call records:

| Function / input | Native | Original compiled | Inlined | Combined |
|---|---:|---:|---:|---:|
| placement, empty queue | 23.75 | 25.63 | 24.69 | 24.69 |
| placement, current entity, scaled weight | 31.88 | 37.50 | 34.38 | 34.06 |
| placement, heavy new entity | 34.69 | 40.94 | 39.06 | 39.06 |
| accounting, small product | 28.13 | 185.63 | 183.13 | 28.13 |
| accounting, 32-bit edge | 25.94 | 182.19 | 182.19 | 27.19 |
| accounting, large factors / zero high half | 28.13 | 183.13 | 182.50 | 32.81 |
| accounting, nonzero high half | 31.56 | 182.82 | 182.50 | 183.75 |

Each source call includes the same two ordered TSC reads. Their floor is not
subtracted. These are instrumented body intervals, not isolated instruction
latencies or BusyBox speedups. Individual-call tails and 32-call mean tails
remain separate in [latency.csv](latency.csv) and [comparison.csv](comparison.csv).

Result: **150,400 matching recorded windows / 1,688,000 recorded timed calls**.
Inlining `avg_vruntime` into `place_entity` saves 0.63–3.13 ns across the sixteen
input medians. It removes one BPF call and reduces frame operands from 16 to 6,
but retains a 24-byte spill frame and grows the caller's JIT code 705→1,091 B.
The accounting combination preserves the wide fallback, moves pure arithmetic
to a checked scalar function and reduces caller spills 56→32 B. Zero-high
cases save about 149–158 ns across copy/control contrasts. Wide cases still
cost about 184 ns; the simple high-zero guard alone regresses some wide copies
by about 12 ns. Every negative contrast and timing outlier is retained.

What it teaches: the largest demonstrated removable cost is lowered wide
division. The next measured improvement here is removing a compiled call
and reducing stack traffic; it is not an isolated per-spill price.
Neither change needs weaker checks or private maps in place of kernel objects.
The unchanged native lock calls and memory checks remain in the measurement.

[Analysis](analysis.md), [U/V/P/RT handoff](handoff.md),
[whole121 inventory](inventory-counts.csv), [coverage](coverage.csv),
[reproduction](reproduce.md). Raw evidence:
`results/proto-sched-placement-linked-cost-20261015-01/`.
RT separately reports [118 active entries together](../../../../../../experiments/rt-live/timed-group-analysis.md).
This fixture adds no real scheduler entry or BusyBox activation claim.
Historical controlled timings cover 99 names in this object; 22 lack such
timings, including three functions that always trap. A whole-set runtime cost
ranking remains incomplete.

Finished raw output was retired after the measurement commit was pushed;
[cleanup record](cleanup.md) retains the removed path and byte count.
