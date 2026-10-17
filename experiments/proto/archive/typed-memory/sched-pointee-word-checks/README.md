# Word checks selected from existing producer layouts

## Question

Can retained pointee layout on a loaded or returned pointer select missing
word bounds when the earlier recursive source-address analysis cannot find
its origin? This specifically tests the remaining mask read in
`select_task_rq_fair`, with the frozen 827-original scheduler census.

## Setup

A C++ pass uses existing two-integer pointee descriptions only to select an
exact complete eight-byte scalar subobject. At each actual memory use it
checks the original word index against zero and uses a constant zero word
address on success. Original pointers, loads, stores, atomics, widths,
volatility, metadata and checking obligations remain. No pointer fact or
write declaration is added. Every submitted program receives ordinary BPF
checking with unchanged limits.

Raw: `results/proto-sched-pointee-word-checks-20261016-01/`.
The C++ pass runs after the previous twelve-rule composition. Scan all778
compiled units, keeping the49 original compilation failures. Six originals
get11 checks and affect36 linked roots. Rebuild both forms from identical
frozen compiler/image inputs, retain actual compiled callees and identical
source-write tables, and load only these affected programs freshly in KVM.

## Result

**290/827 known admitted bodies versus151 proof, unchanged: zero gains and
zero losses.** The remaining split is345 rejected,143 not checked and49
uncompiled. Each form retains one identical ABI preparation refusal and
completes35 ordinary KVM load attempts. All before statuses reproduce;
`ttwu_queue_wakelist` and its complete test program still admit.

`select_task_rq_fair` passes its variable mask-offset rejection and next
stops at a variable offset into `sched_domain`'s flexible tail. That is an
advance, not an admission. Its root shrinks1390→1380 BPF slots. Twenty-one
host controls pass;12 writer diagnostics derive zero new rows. Limits stay
unchanged; maximum processed665 and maximum49 functions per object, below
upstream256. The retained image has the approved generic pointer/argument
rules and historical2048-function cap; it is not pristine upstream coverage.

[All827 statuses](functions.csv), [counts](counts.csv),
[analysis and U/V/P/WK handoff](analysis.md), [complete BPF extracts](instructions.csv).
No source scheduler body executes or switches in this admission study.

No timing study repeats the already measured word-check shape. Prior actual
task-mask fragment differences are−0.303..+0.625ns, with identical-code
variation−0.303..+0.313ns. Earlier101-record selection costs1.17–4.24ns;
iteration budgets range from near resolution for zero/one iteration to
32.03–47.85ns for64 iterations in a register fixture. These are separate
call-window measurements, not additive prices or this whole body's cost.
[Exact prior cost scopes](cost-scope.csv), [new timing scope](new-cost-scope.csv).

## What it teaches

A retained pointee description can select a missing bound without recursive
origin tracing. The verifier must still establish the actual pointer's
safety. Numeric checks cannot supply an allocation extent, lifetime, type
or write authority. This hedge still does not answer all827 definitive
verdicts or aggregate scheduler-call cost. Nothing enters product code.

```sh
python3 experiments/proto/archive/typed-memory/sched-pointee-word-checks/run.py --out results/<fresh> --stage build
python3 experiments/proto/archive/typed-memory/sched-pointee-word-checks/controls.py --out results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-pointee-word-checks/run.py --out results/<fresh> --stage shape
python3 experiments/proto/archive/typed-memory/sched-pointee-word-checks/run.py --out results/<fresh> --stage authority
# Complete each arm: before, after.
python3 experiments/proto/archive/typed-memory/sched-pointee-word-checks/run.py --out results/<fresh> --stage prepare --arm <arm>
python3 experiments/proto/archive/typed-memory/sched-record-word-checks/writers.py --out results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-pointee-word-checks/run.py --out results/<fresh> --stage load --arm <arm>
python3 experiments/proto/archive/typed-memory/sched-pointee-word-checks/report.py --raw results/<fresh>
```


After analysis and CSV push `95b214dfb`, the completed raw tree was retired
(3,637 files; 690,827,264 allocated bytes). Source and extracts remain.
[Removed path and reader checks](retirement.md).
