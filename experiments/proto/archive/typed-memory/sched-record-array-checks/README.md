# Fixed record arrays at lowered memory instructions

## Question

Can explicit bounds and constant element addresses remove `cpupri_set`'s
101-record offset failure while preserving its original atomic operations?
What does the same 101-record selection shape cost per call?

## Setup

Retain the frozen 827-original scheduler comparison, WK062409Z/compiler
`fab7fa73a`, LLVM18.1.3/BPFv4 and image `4523b5a21be1`. Scan all778 compiled
units. The C++ [pass](check.cpp) checks each actual scalar or decoded memory
use, selecting a constant array element on its valid edges. An embedded
single-word bitmap also gets `word_index == 0`. Keep operation width,
volatility, atomicity, instruction bytes/register constraints and metadata.
Run this selection before the previous composition's operand checks.
Every submitted program gets ordinary BPF checking with unchanged limits.

Small ordinary scalar arrays remain with the earlier selector. This question
adds arrays65–128 and lowered/atomic uses. Stack storage, unknown extents,
multiple array indices and used aggregate results remain excluded. Failure
retains the previous integer-error/diagnostic-terminal policy; no saved state
or resume entry is introduced. No whole-image batch.

## Result

**290/827 known admitted bodies versus151 proof control, unchanged: zero
gains and zero losses.** Compilation remains778, with345 rejected,
143 unexamined and49 uncompiled. This is independent body evidence, not an
admitted827-function object.

Eight uses in three originals become808 constant access copies plus three
bitmap-word guards. Their53 linked roots retain one identical preparation
failure per form;52 per form get104 fresh KVM load attempts. All previous
control statuses reproduce. `cpupri_set` passes its variable-offset failure
and reaches a missing field declaration: type49995, offset40, size8.
`cpupri_init` reaches a stored-pointer type failure. Neither admits.
[All originals](functions.csv), [changed bodies](changed-bodies.csv),
[analysis and U/V/P/WK handoff](analysis.md).

A separate read-only 101-record fixture completes1,959,552 timed calls,
69 admissions and three bound-contract refusals. Checked-minus-bounded
medians are1.172–2.725ns at index0,1.484–2.109ns at50 and3.289–4.238ns at100;
BPF-identical control differences remain within±0.625ns. Loaded worker size
is7→508 BPF slots and45→3208 JIT bytes. These are window averages for the
selection shape with distinct values1/51/101, not the Linux atomic body or individual-call tails.
[Costs](cost-paired.csv), [complete representative JIT paths](cost-jit-instructions.csv).

## What it teaches

Bounds can expose the original addresses without supplying write authority
or pointer type/lifetime. Six writer diagnostics derive zero new rows;
loading permissions remain identical. Seventeen final compiler controls
pass. Constant-case code can be large while a valid call traverses one path.
The full827-body verdict and aggregate scheduler-call cost remain incomplete.

Main raw: `results/proto-sched-record-array-checks-20261016-01/`.
Cost raw: `results/proto-sched-record-array-cost-20261016-01/`.

```sh
python3 experiments/proto/archive/typed-memory/sched-record-array-checks/run.py --out results/<main> --stage build
python3 experiments/proto/archive/typed-memory/sched-record-array-checks/controls.py --out results/<main>
python3 experiments/proto/archive/typed-memory/sched-record-array-checks/run.py --out results/<main> --stage shape
python3 experiments/proto/archive/typed-memory/sched-record-array-checks/run.py --out results/<main> --stage authority
# For each arm: before, after; complete each load before the next.
python3 experiments/proto/archive/typed-memory/sched-record-array-checks/run.py --out results/<main> --stage prepare --arm <arm>
python3 experiments/proto/archive/typed-memory/sched-record-array-checks/run.py --out results/<main> --stage load --arm <arm>
python3 experiments/proto/archive/typed-memory/sched-record-word-checks/writers.py --out results/<main>
python3 experiments/proto/archive/typed-memory/sched-record-array-checks/cost.py --out results/<cost> --stage build
python3 experiments/proto/archive/typed-memory/sched-record-array-checks/cost.py --out results/<cost> --stage kvm
python3 experiments/proto/archive/typed-memory/sched-record-array-checks/cost-report.py --raw results/<cost>
python3 experiments/proto/archive/typed-memory/sched-record-array-checks/report.py --raw results/<main>
```


After analysis and CSV push `2e164d1ec`, both completed raw trees were
retired (7,937 files; 978,735,104 allocated bytes). Source and extracts
remain. [Removed paths and reader checks](retirement.md).
