# Reproduction

Use LLVM/Clang18 and the retained matching RT build at
`.build/rt-scheduler-frontier-20261015-07`. Read its derived22.8MB component,
BTF and image in place. The baseline-revision default6ad80d22a selects the
pre-partial-unroll ELF preparation; it composes the existing bit-search,
constant-quotient and pointer-order rules. All semantic transforms are C++.

```
python3 experiments/proto/archive/performance/sched-fixed-loop-lowering/run.py --out results/NEW --stage build
python3 tools/componentizer/component_link/test_partial_effect_loops.py --plugin results/NEW/work/prepare.so --out results/NEW/controls
python3 experiments/proto/archive/performance/sched-fixed-loop-lowering/run.py --out results/NEW --stage dump --form baseline
python3 experiments/proto/archive/performance/sched-fixed-loop-lowering/run.py --out results/NEW --stage dump --form grouped
python3 experiments/proto/archive/performance/sched-fixed-loop-lowering/run.py --out results/NEW --stage context
python3 experiments/proto/archive/performance/sched-fixed-loop-lowering/run.py --out results/NEW --stage switch
python3 experiments/proto/archive/performance/sched-fixed-loop-lowering/report.py --out results/NEW
```

Fresh guest directories are required. Dump stages load and read code only;
the switch stage attaches zero observers. Report.py derives loop instruction
counts from actual bytes plus the exact source trip count, not timestamps.
The matching native function/caller are ordinary objdump readbacks. The
existing full-mode test is test_finite_effect_loops.py; its compiler needs
the matching libbpf include overlay and kernel tools/uapi include paths.

The borrowed image has the historical2048 cap. All checks/limits remain
unchanged here; compliant256-cap replay remains an explicit next step.
No canonical IR/BTF/image copy, whole-image batch or new timing study.
