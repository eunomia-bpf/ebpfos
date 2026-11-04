# Composing the scheduler check rules

## Question

Do the separately measured check rules compose when applied with the matched
proof/check loading recipe, and what is their combined admission count for
all 827 original scheduler functions? Earlier 273 and 283 tables used different
preparation paths and could not be added together.

## Setup

Freeze WK062409Z, compiler `fab7fa73a`, LLVM18.1.3/BPFv4 and image
`4523b5a21be1`. Retain the original 827 compiler outcomes and transform all
778 compiled units; 49 uncompiled originals remain in the denominator.
Keep the compiler's existing NULL checks and backedge budgets. The C++
[composition](compose.cpp) declares this order for the existing prototype passes:

1. Fixed-array selection with an integer error result.
2. Ordinary complete-word bounds at real kernel globals.
3. NULL checks on loaded per-CPU instruction operands.
4. Bounds at lowered bit/atomic instruction operands.
5. Per-CPU scalar-array selection with constant instruction offsets.
6. Fixed-array selection for interfaces needing a terminal failure.
7. Complete-word bounds after loading a typed object pointer.

The control retains only rules6–7, matching the preceding273 table. The proof
reference omits the compiler's inserted NULL/backedge passes and admits150;
it still retains original Linux checks and all other compiler checks.
Both new forms link actual compiled providers and use the same generated
caller, frozen native boundary, original source write declarations and ordinary BPF loader.
Derive the per-CPU selector's ten real write declarations with the frozen
writer compiler before candidate loading. No permission is supplied manually.

Only affected linked roots get fresh KVM loads. Whole unchanged-program
witnesses remain in the census. Canonical IR/BTF/images stay in place;
all code remains under `archive/experiments/proto/`. No whole-image batch runs.

## Result

**285/827 bodies admit, versus150 without the inserted NULL/backedge
passes.** The composition adds12 over the matched273 control, with zero
losses. All12 are scheduler logic/initialization; logic admissions reach196/604.
Compilation stays778;338 bodies reject,155 remain unexamined and49 uncompiled.

The seven prototype rules cover184 access sites in80 originals, producing
1,108 constant array/instruction cases. Relative to the control,69 units and
283 linked roots change. Each form retains15 identical interface preparation
stops and receives268 fresh KVM loads:536 loads in10 groups. Only five of
these affected programs load completely, versus zero controls. Named body
checks completed before a later refusal account for the other gains. No
program exceeds58 functions;420 instruction-stat records retain the1,000,000
limit, maximum29,325 processed, with zero truncated logs.

The C++ alias matches the explicit pass sequence byte for byte on seven real
units. All827 before statuses reproduce the retained control. The separate
five-rule283 preparation differs at four statuses; only housekeeping's gain
is from the additional loaded-object check. sched_getaffinity's prior
preparation correction was already established and is not a new guard gain.

[All827 originals](functions.csv), [counts](counts.csv), [12 names](gains.csv),
[fresh loads](loads.csv), [rule totals](rule-totals.csv),
[short analysis and U/V/P/WK handoff](analysis.md).

No new timing runs. Published isolated valid-case additions are NULL0.3125ns,
ordinary word0.625ns, array selection0.625–1.875ns and per-CPU selection
0.234375–1.171875ns. Atomic-word net differences are0–0.078125ns with address
work also changing. An older budget fixture adds13.4–24.5ns over16–128
iterations on another image. These are window averages, not individual-call
tails or full scheduler/native body costs. [Cost scopes](prior-check-costs.csv).
The new composition's whole-body per-call cost remains unmeasured.

## What it teaches

Check order is a compiler decision: a bounded array selection can expose the
next loaded object's word bound, and constant instruction offsets still need
source write declarations. Checks do not manufacture pointer origin, trusted
lifetime, object extent or a compatible physical interface. A Boolean/void
terminal failure also needs a production failure/cleanup policy.

Published isolated check costs remain separate from full scheduler/native
body costs. Adding their medians is not a measurement of the combined body.
This admission study executes no Linux body and adds no timing study.
Every verifier check and limit remains unchanged. The retained image has a
historical2048-function cap; the emitted function count is required to stay below the smaller
upstream256 cap before loading, without changing the image's cap.

```sh
python3 experiments/proto/archive/typed-memory/sched-composed-checks/run.py --out results/<fresh> --stage build
python3 experiments/proto/archive/typed-memory/sched-composed-checks/run.py --out results/<fresh> --stage shape
python3 experiments/proto/archive/typed-memory/sched-composed-checks/controls.py --out results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-composed-checks/run.py --out results/<fresh> --stage prepare --arm before
python3 experiments/proto/archive/typed-memory/sched-composed-checks/run.py --out results/<fresh> --stage prepare --arm after
python3 experiments/proto/archive/typed-memory/sched-composed-checks/run.py --out results/<fresh> --stage authority
python3 experiments/proto/archive/typed-memory/sched-composed-checks/run.py --out results/<fresh> --stage load --arm before
python3 experiments/proto/archive/typed-memory/sched-composed-checks/run.py --out results/<fresh> --stage load --arm after
python3 experiments/proto/archive/typed-memory/sched-composed-checks/report.py --raw results/<fresh>
```


After analysis and CSV push `1a7d986bb`, the completed raw tree was retired
(7,765 files; 1,079,373,824 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
