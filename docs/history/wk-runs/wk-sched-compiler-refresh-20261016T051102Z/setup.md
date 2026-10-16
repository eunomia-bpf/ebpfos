# Scheduler compiler follow-up

All827 scheduler originals are selected on committed compiler `5024e1c03630272b702f12dbb432b41108e59b41`, using registered image `4523b5a21be188f8e51102bd6ed6881672ccde8c428040a72018b97042efd21a` and four-CPU/4-GiB verifier configuration. Compilation, own-body and closure are pending. [Setup counts](setup.csv). The audited and pushed predecessor is [wk-sched-compiler-refresh-20261016T032528Z](../wk-sched-compiler-refresh-20261016T032528Z/analysis.md).

This follow-up starts only after that result's analysis/CSV push and generated-unit retirement. It measures the queued compiler/native-boundary changes with content-addressed stage/verdict caches; a changed image requires fresh matching-image verdicts. No duplicate scheduler or whole-image batch. Outside calls remain checked native kfuncs, inside calls need real compiled bodies, and limits stay unchanged. Canonical inputs and registered image are borrowed, never copied. Real-entry execution and per-call cost receive no credit from admission loads.

Raw: `results/wk-sched-compiler-refresh-20261016T051102Z/`. Native registry metadata reuses the predecessor's measured bootstrap; no fresh registration boot is claimed. The completed publisher will add paired counts, first stops, cause classes/mechanisms and physical load readback.

Removed after5024e1c03 push: .build/wk-whole-kernel/wk-scheduler-cut-20261015T052501Z/wk-sched-compiler-refresh-20261016T045609Z, .build/wk-whole-kernel/wk-sched-compiler-refresh-20261016T045609Z-run.py, .build/wk-whole-kernel/wk-sched-compiler-refresh-20261016T045609Z-scoped.py, results/wk-sched-compiler-refresh-20261016T045609Z/sched/build; 60325888 allocated bytes; compressed logs/controllers and raw evidence retained; active image/inputs untouched. Retirement receipt: `results/wk-sched-compiler-refresh-20261016T045609Z/precompile-retirement.json.gz`.

Removed obsolete published raw payloads in six older scopes: 1,035,251,712 allocated bytes across30 paths; retained active readers and comparison/registration metadata. [Paths, source analyses and limitations](payload-retirement.md).

Shared preparation failed before any selected-root compile or KVM call. [Actual failure/counts](preparation-failure.md); [host-verified repair](native-call-sites.md). Relaunch only after these exact analyses/CSVs and the repair push.
