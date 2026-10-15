# Scheduler accounting: division cost and spills

Question: why is the largest spilling admitted scheduler body slower than
native, and can fast arithmetic and outlining remove that cost?

Setup: freeze WK `20261015T123955Z` (198 admitted originals). Measure the
original `cputime_adjust` and four compiled forms through direct bindings in
separate native/compiled KVM guests on the same image and TSC clock. Both use
the real current task's initialized `prev_cputime`, valid private scalar
inputs/outputs, and the original native lock functions. Reset and restore the
source fields under their lock outside each timed call. No verifier/JIT change
or larger limit. All transformations are C++ LLVM code in this directory.

Medians of three resident-copy medians, ns/call, for 32-call window means:

| Input | Native | Baseline | Guarded divide | Range guard + outlining |
|---|---:|---:|---:|---:|
| Filtered, no division | 26.9 | 27.5 | 27.5 | 27.8 |
| Small counts | 27.8 | 185.3 | 31.9 | 30.3 |
| 32-bit edge | 29.7 | 197.8 | 33.8 | 30.3 |
| Large factor, zero high half | 27.2 | 182.2 | 31.9 | 32.8 |
| Nonzero high half | 30.6 | 182.2 | 183.4 | 184.4 |
| Near maximum | 33.4 | 182.5 | 183.4 | 184.4 |

These intervals include two ordered TSC reads **per source call**. The clock
floor is not subtracted. Individual-call and averaged-window tails remain
separate: on small counts, single-call p99 medians are native 40 ns, baseline
220 ns, guarded 80 ns and combined 40 ns. Copies and shared-host effects limit
fine attribution; some combined-form copies are slower than the guarded form.

Result: **12 normal admissions, three complexity refusals, 42,660 matching
timing records, 302,130 timed source calls**, nine input conditions. Checksums
use unsigned 64-bit sums, including intentional wrap on the near-maximum
case; final source fields are checked separately. No invalid input is run.
The inlined range fast path exceeds the unchanged 1,000,000-instruction proof
limit. Outlining admits the same arithmetic at 10,451 processed instructions.
The largest admitted form uses 10,475. Caller spills fall from seven slots /
56 bytes to four / 32 bytes; the scalar arithmetic callee has no spill slots.

What it teaches: the demonstrated large cost is the compiler's **64-step
128-by-64 divide**, not the two already-bound native lock calls. If the actual
high half is zero and divisor nonzero, emit a normal 64-bit divide and keep the
existing loop otherwise. A second guarded path uses one multiply/divide when
both factors fit 32 bits. Moving wide arithmetic into a separately checked
three-scalar callee makes that path verify within the existing limit. Outlining
without the range path is not a general runtime improvement; fewer spills alone
do not establish a speed win. Wide-input performance remains far from native.

[Analysis](analysis.md), [U/V/P handoff](handoff.md),
[full 198-function inventory](inventory.csv), [timings](summary.csv),
[per-copy medians and tails](latency.csv), [frames](frames.csv).
Raw: `results/proto-sched-cputime-body-cost-20261015-01/`.
The complete set has 13 spilling functions, 178 NULL sites, 67 native-call
sites and 18 loop functions. Only one body is newly timed here. The previous
62 scalar and five task-reader forms reproduce unchanged from these inputs,
but their timings remain historical; **130 originals remain untimed**. A
complete set-wide cost ranking is still open. No real scheduler entry or linked
scheduler set is activated by this measurement fixture.

Reproduce: `run.py --out results/<unique-run> --stage prepare`, `image.py --out
...`, then `run.py --stage native` and `--stage compiled` with that output.
`report.py --out ... --native <label> --compiled <label>` checks the actual arms;
`census.py`, `reconcile.py`, `audit.py` accept `--out ...`.
`run.py --stage controls --out ...` checks the recognizer against deliberately
wrong high/low product expressions. Both counterexamples must refuse. All raw
outputs stay compressed; scratch is retained in a checked compressed archive.
