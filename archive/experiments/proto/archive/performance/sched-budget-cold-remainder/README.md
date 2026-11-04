# Stock loop-budget setup and an outlined remainder

## Question

What does the ordinary BPF iteration budget cost when a loop executes zero
or one iteration? Does peeling one iteration and outlining the remainder
avoid that cost? Does moving the outlined result store to successful exit
improve repeated iterations?

The earlier budget fixture measured16–128 iterations on a different image.
This prototype adds the missing fast cases and two paired compiler shapes.
It is a register-loop diagnostic, not a Linux scheduler body.

## Setup

Use the retained WK062409Z image, LLVM18.1.3/BPFv4 and frozen compiler headers.
A C++ LLVM pass creates five forms of the same64-bit recurrence: a checked
argument bound, ordinary `may_goto`, one peeled iteration plus a budgeted
helper, the same helper with its private output store moved to normal exit,
and an identical-code bound control. Normal inputs are0/1/2/8/64 iterations.
All forms receive ordinary BPF checking with unchanged limits.

The outlined helper receives next index, current result and limit in
registers, plus an8-byte caller-private output address. It returns a separate
32-bit status. Failure returns−ETIMEDOUT without reading that output; success
reads the result once. There is one immediate direct call for inputs≥2,
no saved input record and no external re-entry. [Exact pass](shape.cpp).

## Result

The final KVM guest admits153 programs, refuses three invalid bound callers,
checks75 complete64-bit results and exercises three actual budget errors.
It times1,209,600 calls in4,725 rotated windows across three loaded copies.
The first four-form guest is retained separately. [Analysis](analysis.md).

Ranges below are the three copies' paired medians, in ns per call. Each
sample averages256 calls; these are not individual-call tails.

| Iterations | Budget minus bound | Outlined minus budget | Store moved minus outlined |
|---:|---:|---:|---:|
| 0 | 0..0.313 | −0.313..+0.313 | −0.625..+0.625 |
| 1 | +0.313..+0.625 | −0.898..−0.313 | 0..+0.313 |
| 2 | +1.836 | +0.625..+0.898 | 0..+0.313 |
| 8 | +8.867..+9.453 | 0..+1.211 | −0.625..+0.898 |
| 64 | +32.027..+47.852 | +1.207..+17.109 | −0.586..+0.625 |

Identical bound workers differ by up to7.457ns at64 iterations in this guest.
Outlining removes budget setup from the zero/one paths but grows total worker
code148→234 bytes. Moving the output store removes62 executed stores at64
iterations, with unchanged static code size and no consistent timing gain.
[Paired costs](costs.csv), [all windows/tails](summary.csv),
[actual instruction origins](instruction-origins.csv).

## What it teaches

On this image, budget setup initializes two stack words; it does **not** read
a clock per call. Repeated counter work matters more than those initial
stores. Peeling also folds the first recurrence, so its small fast-path gain
cannot be assigned solely to budget setup. Outlining adds a call and result
transport. Fewer executed stores alone do not establish a speedup.

The independent scheduler hedge remains **286/827 known admitted bodies
versus150 in the matched control**, with337 rejected,155 unexamined and49
uncompiled. This cost step adds no source-body admissions or live entries.
[All827 retained statuses](../../typed-memory/sched-memory-use-null-checks/functions.csv).
No whole scheduler/native timing, workload non-exhaustion or source-completion
claim follows. Raw: `results/proto-sched-budget-cold-remainder-20261016-01/`.

```sh
python3 experiments/proto/archive/performance/sched-budget-cold-remainder/run.py --out results/<fresh> --stage build
python3 experiments/proto/archive/performance/sched-budget-cold-remainder/run.py --out results/<fresh> --stage kvm
python3 experiments/proto/archive/performance/sched-budget-cold-remainder/report.py --raw results/<fresh>
```

For a fresh final-form replay the report omits historical initial extracts
when their separately recorded first guest is absent.


After analysis and CSV push `181ad47e5`, the completed raw tree was retired
(1,625 files; 84,336,640 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
