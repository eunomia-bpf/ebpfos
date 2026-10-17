# Reproduction

LLVM/Clang18 and the retained matching
`.build/rt-scheduler-frontier-20261015-07` inputs are required. Read canonical
IR/BTF/images in place; run.py reads only RT's small derived component and
creates derived outputs. Build helper paths/flags and source snapshots are
retained in the raw logs; exact source/output identities are in identities.csv.

From the repository root:

```
python3 experiments/proto/archive/performance/sched-pointer-order-lowering/run.py --out results/NEW --stage build
python3 tools/componentizer/component_link/test_parallel_pointer_selects.py --plugin results/NEW/work/prepare.so --out results/NEW/controls2
python3 experiments/proto/archive/performance/sched-pointer-order-lowering/run.py --out results/NEW --stage dump --form baseline
python3 experiments/proto/archive/performance/sched-pointer-order-lowering/run.py --out results/NEW --stage dump --form ordered
python3 experiments/proto/archive/performance/sched-pointer-order-lowering/run.py --out results/NEW --stage dump --form composed
python3 experiments/proto/archive/performance/sched-pointer-order-lowering/run.py --out results/NEW --stage context
python3 experiments/proto/archive/performance/sched-pointer-order-lowering/run.py --out results/NEW --stage switch
python3 experiments/proto/archive/performance/sched-pointer-order-lowering/report.py --out results/NEW
```

The historical baseline plugin was built from HEAD before pointer ordering
was added. The --baseline-revision default6fa6faefd selects that same source byte for
byte after publication; use a different explicit revision only for a new
comparison. Do not compare the changed pass with itself. Composed mode
uses existing shared-search lowering, normal real-image tzcnt64 binding and
final component preparation, including RT's constant quotient rule.
All semantic transforms are C++; Python orchestrates and extracts results.
The dump stages load and read code only. The switch stage attaches no timing
observer. Every guest directory must be fresh. Normal verification still
checks each program. The borrowed image has the historical2048 cap, so
compliant256-cap replay and complete scheduler coverage remain outstanding.
