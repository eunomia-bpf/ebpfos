# Scheduler compiler follow-up

All827 scheduler originals are selected on committed compiler `39f462e2b7bc67fbd4a34b0c1c4c65fdce26eeba`, using registered image `4523b5a21be188f8e51102bd6ed6881672ccde8c428040a72018b97042efd21a` and four-CPU/4-GiB verifier configuration. Compilation, own-body and closure are pending. [Setup counts](setup.csv). The audited and pushed predecessor is [wk-sched-compiler-refresh-20261016T074400Z](../wk-sched-compiler-refresh-20261016T074400Z/analysis.md).

This follow-up starts only after that result's analysis/CSV push and generated-unit retirement. It measures the queued compiler/native-boundary changes with content-addressed stage/verdict caches; a changed image requires fresh matching-image verdicts. No duplicate scheduler or whole-image batch. Outside calls remain checked native kfuncs, inside calls need real compiled bodies, and limits stay unchanged. Canonical inputs and registered image are borrowed, never copied. Real-entry execution and per-call cost receive no credit from admission loads.

Raw: `results/wk-sched-compiler-refresh-20261016T084732Z/`. Native registry metadata reuses the predecessor's measured bootstrap; no fresh registration boot is claimed. The completed publisher will add paired counts, first stops, cause classes/mechanisms and physical load readback.
