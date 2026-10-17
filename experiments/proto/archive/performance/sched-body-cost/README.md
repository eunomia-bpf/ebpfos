# Scheduler body cost through a direct binding

Question: how close are WK-admitted scheduler bodies to the corresponding
native Linux bodies, and which compiler changes remove the largest costs?

Setup: freeze WK's completed `20261015T074803Z` scheduler table (135 admitted
bodies, 91 closed). Inventory all 135; measure the 63 whose used inputs and
effects fit the previously measured four-scalar direct binding. These are
59 trivial bodies and four arithmetic bodies. Native originals are extracted
from canonical Linux IR; compiled bodies come from WK's retained lowered IR.
Both use the same scalar adapter and kernel return hardening. Run native and
compiled arms in separate KVM guests, and retain native controls inside the
compiled guest. Binding and Tasks RCU retirement happen outside timed calls.
The ordinary BPF verifier checks every loaded program with unchanged limits.

Result: 398,160 baseline timing windows, 189 admitted loads and exact matches
on every timed result. PELT's expanded constant lookup has the largest positive
median gap: up to 3.33 ns/call. `calc_load_n` is next among measured bodies,
up to 1.51 ns/call on the short inputs; the long input is slightly faster than
the native control. These are call-plus-body measurements, including common
argument reloads and the measurement loop, not pure instruction latencies.

Two compiler changes and one negative control add 36,024 timing windows and
nine admitted paired objects. Restoring PELT's bounded immutable table reduces
its machine code from 1,255 to 197 bytes and saves 0.61–1.82 ns/call across the
four input cohorts. Factoring `calc_load_n`'s final weighted sum removes its
`RBX` save, but speed changes vary in sign across copies and call-site order.
Simply reusing its shifted loop value leaves the save and has no general win.

What it teaches: preserve source constant tables when ordinary verification
can check their bounds. Judge register-pressure changes by emitted code and
paired measurements, rather than instruction count alone. The remaining
72 bodies need real object or execution-context contracts before execution;
this prototype does **not** establish a whole-scheduler cost ranking. All 63
measured functions remain admitted in WK's later completed `093420Z` table;
[eight membership changes](cohort-drift.csv) concern unmeasured functions.

[Analysis](analysis.md) gives identities, medians/tails, failed attempts,
coverage, and exact transformations. [Handoff to U, V and P](handoff.md) records
what can be folded into the compiler and what remains unmeasured. No product
code or kernel code is changed; these runs add no real-entry replacement count.

Raw evidence: `results/proto-sched-body-cost-20261015-01/`, including compressed
source/build receipts, original failures, JIT bytes, verifier logs, per-window
samples and guest output. `latency.csv` and `changes-latency.csv` preserve
per-copy medians, p90s, p99s and maxima. Each committed CSV is below 1 MB.

To reproduce, borrow the existing image and canonical inputs; never copy them.
The existing source archive materializes only the 135 selected derived units:

```sh
run=results/proto-sched-body-cost-rerun
mkdir -p "$run/work"
python3 experiments/wk-whole-kernel/admitted_sources.py \
  results/wk-sched-compiler-refresh-20261015T074803Z/sched \
  --extract "$run/work/units"
python3 experiments/proto/archive/performance/sched-body-cost/run.py --out "$run" --stage build
python3 experiments/proto/archive/performance/sched-body-cost/run.py --out "$run" --stage native
python3 experiments/proto/archive/performance/sched-body-cost/run.py --out "$run" --stage compiled
python3 experiments/proto/archive/performance/sched-body-cost/run_pairs.py --out "$run" --stage build
python3 experiments/proto/archive/performance/sched-body-cost/run_pairs.py --out "$run" --stage native
python3 experiments/proto/archive/performance/sched-body-cost/run_pairs.py --out "$run" --stage compiled
```

The commands print attempt names. For a fresh run with no failures they are
`02-native`, `03-compiled`, `05-paired-native`, `06-paired-compiled`; pass the
actual names to the reports. Reports write CSVs beside their sources:

```sh
python3 experiments/proto/archive/performance/sched-body-cost/report.py --raw "$run" \
  --native 02-native --compiled 03-compiled
python3 experiments/proto/archive/performance/sched-body-cost/report_pairs.py --raw "$run" \
  --native 05-paired-native --compiled 06-paired-compiled
python3 experiments/proto/archive/performance/sched-body-cost/code_shape.py --raw "$run" \
  --compiled 03-compiled --paired 06-paired-compiled
```

`inventory.csv` is the complete frozen inventory, not a new admission claim.
`inspect.cpp` reads each `id function` pair from `work/selection.txt` and
inspects the corresponding extracted unit. The original inspection command
and its LLVM flags are retained in compressed build receipts. Selection in
`run.py` requires zero used pointer arguments, loads, stores and non-intrinsic
calls. The two reports replay retained outputs without running another guest.
