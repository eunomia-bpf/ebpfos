# Scheduler compiler follow-up

All827 scheduler originals are selected on committed compiler `232687c6e185057cb3e1c222aefbd0cb4f5a69f7`, using registered image `fd393fbf0154c01d2fba5e8945fc1ae13d10e62cbd9a71c13856d7a1a93af8b3` and four-CPU/4-GiB verifier configuration. Compilation, own-body and closure are pending. [Setup counts](setup.csv). The audited and pushed predecessor is [wk-sched-compiler-refresh-20261015T205136Z](../wk-sched-compiler-refresh-20261015T205136Z/analysis.md).

This follow-up starts only after that result's analysis/CSV push and generated-unit retirement. It measures the queued compiler/native-boundary changes with content-addressed stage/verdict caches; a changed image requires fresh matching-image verdicts. No duplicate scheduler or whole-image batch. Outside calls remain checked native kfuncs, inside calls need real compiled bodies, and limits stay unchanged. Canonical inputs and registered image are borrowed, never copied. Real-entry execution and per-call cost receive no credit from admission loads.

Raw: `results/wk-sched-compiler-refresh-20261015T215253Z/`. Native registry metadata reuses the predecessor's measured bootstrap; no fresh registration boot is claimed. The completed publisher will add paired counts, first stops, cause classes/mechanisms and physical load readback.
