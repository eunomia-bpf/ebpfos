# Scheduler compiler follow-up

All827 scheduler originals are selected on committed compiler `523bda0f745c40e887c8261ef73e5bf7b7c6cfea`, using registered image `4523b5a21be188f8e51102bd6ed6881672ccde8c428040a72018b97042efd21a` and four-CPU/4-GiB verifier configuration. Compilation, own-body and closure are pending. [Setup counts](setup.csv). The audited and pushed predecessor is [wk-sched-compiler-refresh-20261016T032528Z](../wk-sched-compiler-refresh-20261016T032528Z/analysis.md).

This follow-up starts only after that result's analysis/CSV push and generated-unit retirement. It measures the queued compiler/native-boundary changes with content-addressed stage/verdict caches; a changed image requires fresh matching-image verdicts. No duplicate scheduler or whole-image batch. Outside calls remain checked native kfuncs, inside calls need real compiled bodies, and limits stay unchanged. Canonical inputs and registered image are borrowed, never copied. Real-entry execution and per-call cost receive no credit from admission loads.

Raw: `results/wk-sched-compiler-refresh-20261016T055459Z/`. Native registry metadata reuses the predecessor's measured bootstrap; no fresh registration boot is claimed. The completed publisher will add paired counts, first stops, cause classes/mechanisms and physical load readback.

Removed after523bda0f7 analysis/CSV/source push: .build/wk-whole-kernel/wk-scheduler-cut-20261015T052501Z/wk-sched-compiler-refresh-20261016T051102Z, .build/wk-whole-kernel/wk-sched-compiler-refresh-20261016T051102Z-run.py, .build/wk-whole-kernel/wk-sched-compiler-refresh-20261016T051102Z-scoped.py, .build/wk-native-call-sites-20261016T0530Z, .build/wk-whole-kernel/rt-register-readback-0544; 366071808 allocated bytes. Failed logs, candidate source, input counts and control outputs remain compressed under `results/wk-sched-compiler-refresh-20261016T051102Z/`; active source reader, finalized image and preceding real-body source bundles remain.

This attempt failed global binding reconstruction after successful native preparation/assembly, before any selected-root compile or KVM call. [Failure/counts and pending repair](preparation-failure.md).

The complete host binding/unit-preparation repair now passes while retaining all827 source bodies and the strict ABI refusal. [Actual preparation and controls](catalog-preparation.md). A fresh committed cut is required before new root/admission counts.
