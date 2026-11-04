# Checked CPU selection for integer per-CPU addresses

## Question

Can checked CPU selection remove the scheduler's remaining integer-offset
address failures without giving a pointer any new trust or write permission?
What does its added CPU-range branch cost beside the same standard helper?

## Setup

Retain WK062409Z/compiler `fab7fa73a`, LLVM18.1.3/BPFv4 and image
`4523b5a21be1`. Scan all 778 compiled units in the frozen 827-original set.
The C++ [pass](check.cpp) recognizes `__per_cpu_offset[cpu] + template_field`,
including merged offset loads only when they use the same CPU value.
Check the CPU against the actual table extent, call standard helper153 with
the real per-CPU section template, check its result against NULL, then use
the original constant field offset and source operation. Retain the preceding
bounds/NULL composition and checked typed entries. No whole-image batch.

The valid path introduces no saved state, loop cut or resume entry. Failure
retains the integer-error/diagnostic-terminal policy. The helper checks the
actual per-CPU template and returns a read-only pointer. Every submitted
program receives ordinary BPF checking; verifier semantics and limits stay
unchanged.

## Result

**290/827 known admitted bodies versus 151 in the retained proof control.**
This step adds `update_rq_clock`, with no losses; its complete diagnostic
program also loads. Compilation stays 778, with 345 rejected, 143 unexamined
and 49 uncompiled. This is independent body evidence, not an admitted
827-function object or a workload-execution count.

Sixteen address expressions in seven originals gain 32 guards. Their 117
linked roots retain 15 identical preparation failures per form; 102 per form
get 204 fresh KVM load attempts. All previous control statuses reproduce.
Two deadline bodies pass their CPU-offset failure and next require a trusted
pointer. All seven root ELF sequences shrink; `update_rq_clock` is 169→75
slots. [All originals](functions.csv), [changed bodies](changed-bodies.csv),
[analysis and U/V/P/WK handoff](analysis.md).

A separate real per-CPU CPU-number fragment passes 653,184 timed calls,
33 ordinary admissions and three bound-contract refusals. Its checked-minus-
bounded medians span **−0.625..+1.504 ns**, while BPF-identical control
workers differ by −0.625..+1.211 ns. Both forms retain the helper and its NULL
check. This does not establish a precise range-branch price or time the
rewritten scheduler bodies. [Paired windows](cost-paired.csv),
[complete JIT instructions](cost-jit-instructions.csv).

## What it teaches

An index bound cannot make a loaded offset into a typed object pointer.
Use the existing checked address producer, then preserve all source accesses.
Its read-only result cannot serve original writes merely because an analysis
finds their field rows. Fifteen host controls pass; 14 writer diagnostics find
two additional rows, neither installed. No product, checker or JIT change.

Raw: `results/proto-sched-cpu-offset-checks-20261016-01/`.

```sh
python3 experiments/proto/archive/typed-memory/sched-cpu-offset-checks/run.py --out results/<fresh> --stage build
python3 experiments/proto/archive/typed-memory/sched-cpu-offset-checks/controls.py --out results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-cpu-offset-checks/run.py --out results/<fresh> --stage shape
python3 experiments/proto/archive/typed-memory/sched-cpu-offset-checks/run.py --out results/<fresh> --stage authority
# For each arm: before, after; finish each load before starting the next.
python3 experiments/proto/archive/typed-memory/sched-cpu-offset-checks/run.py --out results/<fresh> --stage prepare --arm <arm>
python3 experiments/proto/archive/typed-memory/sched-cpu-offset-checks/run.py --out results/<fresh> --stage load --arm <arm>
python3 experiments/proto/archive/typed-memory/sched-record-word-checks/writers.py --out results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-cpu-offset-checks/cost.py --out results/<fresh> --stage build
python3 experiments/proto/archive/typed-memory/sched-cpu-offset-checks/cost.py --out results/<fresh> --stage kvm
python3 experiments/proto/archive/typed-memory/sched-cpu-offset-checks/cost-report.py --raw results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-cpu-offset-checks/report.py --raw results/<fresh>
```


After analysis and CSV push `887501b85`, the completed raw tree was retired
(6,493 files; 1,633,271,808 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
