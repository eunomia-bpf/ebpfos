# Retire the completed registration bootstrap and scheduler build

Removed six pushed inactive WK build/reader paths, 4,603,904 allocated bytes; active full/scheduler/BusyBox inputs and all compact/source handoffs remain. [Exact removal CSV](register-bootstrap-retirement.csv).

The bba4e9f46 analysis/CSVs are verified at origin before deletion; no process argument or open descriptor points below the removed paths. Parent/bootstrap logs and init script are compressed first. The earlier scheduler publisher already removed its generated units and load objects after the same push. No borrowed image, canonical IR/BTF, live source reader or future registry metadata is removed. This step adds no compiler/KVM call or admission credit. Raw removal receipt and executed reader: `results/wk-sched-compiler-refresh-20261015T225224Z/register-class-handoff/bootstrap-retirement/`.
