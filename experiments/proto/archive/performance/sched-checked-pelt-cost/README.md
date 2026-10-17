# Whole-body cost of the checked PELT segment helper

## Question

What does the exact explicit-check route cost in the real scalar Linux body
`__accumulate_pelt_segments`, and can ordinary LLVM simplification reduce its
expanded array selection while retaining admission? This measures the current
typed-global form, not the older immutable-table replacement experiment.

## Setup

Freeze WK062409Z, compiler `fab7fa73a`, LLVM18.1.3/BPFv4 and image
`4523b5a21be1`. Reuse the [matched 827-function census](../../typed-memory/sched-composed-checks/README.md).
This function has two fixed-array sites; the other six prototype rules have
no sites in it. Preserve the actual typed kernel global and all source
arithmetic. Test original, checked, correlated propagation alone (`cvp`), and
`function(correlated-propagation,instcombine,simplifycfg)` (`local`), before
the frozen linker/driver. All code stays in this prototype.

Two separate KVM guests run the original native Linux body and the compiled
forms. The oracle is the original extracted scalar body compiled for a guest
user process, with the original three scalar parameters and result. Its
128-byte table matches the actual kernel image byte for byte. Native profiling
instrumentation is explicitly removed; the execution image has no return
thunk. This is not a live scheduler-entry measurement.

Eight input tuples cover both table paths, 31/32 and 2016/2017 boundaries,
and 32-bit arithmetic wrap. Three loaded copies each run seven warmup and
63 recorded rounds of 1,024 calls. Rotate checked/cvp/local/native each round.
Pin the controller to guest CPU0; both guests retain TSC before and after.
Native uses CLOCK_MONOTONIC, BPF uses its ordinary time helper. Timer/loop
cost is retained. Results are **window-average ns/call**, including p95/p99
of those averages; they are not individual-call tails.

## Result

The retained census is **285/827 own bodies versus 150/827** without inserted
NULL/backedge passes. This focused run adds no body or real-entry count.
It completes 144 fresh program loads, three original-form refusals, 72 exact
result comparisons and 6,709,248 recorded calls. All observed instruction
limits remain 1,000,000; the largest successful program count is 9,984.

| Form | ELF slots | Loaded worker slots | JIT bytes | x86 instructions | Static guarded reads |
|---|---:|---:|---:|---:|---:|
| Checked | 404 | 341 | 4,162 | 922 | 64 |
| CVP only | 404 | 341 | 4,162 | 922 | 64 |
| Local simplification | 399 | 337 | 1,753 | 363 | 2 |

Local simplification retains both selectors, combines their selected addresses,
and loads once after each selection. The verifier checks those paths normally.
The worker makes no calls and has no BPF spill stores. These are static counts:
only the selected case executes on a call.

Across copies, checked medians are 2.44–8.51ns/call against native
1.85–2.77ns/call. Paired additions are 0.29–5.76ns. Local simplification
changes time by −0.61 to +1.21ns versus checked; identical checked/cvp worker
code varies by −0.92 to +0.91ns. There is **no uniform speedup claim**.

[Costs and tails](costs.csv), [per-copy summaries](summary.csv),
[paired differences](paired.csv), [loads](loads.csv), [exact results](checks.csv),
[IR shape](ir-shape.csv), [loaded code](code.csv),
[every dumped JIT instruction](jit-instructions.csv), [short analysis/handoff](analysis.md).

## What it teaches

After inserting checks, simplify selection before lowering. A five-slot
change can remove 2,409 JIT bytes because 64 cloned reads each carry the
ordinary guarded-read sequence. Preserve selected pointer paths and let the
verifier check them; do not turn them into one unchecked variable offset.
Smaller static code does not imply the same saving in executed instructions
or time. Isolated check prices remain in the
[prior census's cost table](../../typed-memory/sched-composed-checks/prior-check-costs.csv).

Raw evidence, including excluded attempts, is
`results/proto-sched-checked-pelt-cost-20261016-01/`.

```sh
python3 experiments/proto/archive/performance/sched-checked-pelt-cost/run.py --out results/<fresh> --stage build
python3 experiments/proto/archive/performance/sched-checked-pelt-cost/run.py --out results/<fresh> --stage native
python3 experiments/proto/archive/performance/sched-checked-pelt-cost/run.py --out results/<fresh> --stage compiled
python3 experiments/proto/archive/performance/sched-checked-pelt-cost/report.py --raw results/<fresh>
```


After analysis and CSV push `a9578bc99`, the completed raw tree was retired
(1,500 files; 112,484,352 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
