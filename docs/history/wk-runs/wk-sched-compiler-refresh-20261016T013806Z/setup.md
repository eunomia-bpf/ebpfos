# Scheduler compiler follow-up

All827 scheduler originals are selected on committed compiler `80f88aaf65a8c3cb3fffa85f299206ba55444e06`, using registered image `7619d6a242d96d7714c7bff569360591f9687fe688aec89c3f639da0813d6c7e` and four-CPU/4-GiB verifier configuration. Compilation, own-body and closure are pending. [Setup counts](setup.csv). The audited and pushed predecessor is [wk-sched-compiler-refresh-20261016T000746Z](../wk-sched-compiler-refresh-20261016T000746Z/analysis.md).

This follow-up starts only after that result's analysis/CSV push and generated-unit retirement. It measures the queued compiler/native-boundary changes with content-addressed stage/verdict caches; a changed image requires fresh matching-image verdicts. No duplicate scheduler or whole-image batch. Outside calls remain checked native kfuncs, inside calls need real compiled bodies, and limits stay unchanged. Canonical inputs and registered image are borrowed, never copied. Real-entry execution and per-call cost receive no credit from admission loads.

Raw: `results/wk-sched-compiler-refresh-20261016T013806Z/`. Native registry metadata reuses the predecessor's measured bootstrap; no fresh registration boot is claimed. The completed publisher will add paired counts, first stops, cause classes/mechanisms and physical load readback.
