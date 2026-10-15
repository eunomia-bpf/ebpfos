# Scheduler compiler follow-up

All827 scheduler originals are selected on committed compiler `462fe0ce6d697cad17226b1ec6b472a06843b6b4`, using registered image `0f682802abb43148f2c4985c558b5670ad5d4bef002b8860f415f1b31ee833a2` and four-CPU/4-GiB verifier configuration. Compilation, own-body and closure are pending. [Setup counts](setup.csv). The audited and pushed predecessor is [wk-sched-compiler-refresh-20261015T172810Z](../wk-sched-compiler-refresh-20261015T172810Z/analysis.md).

This follow-up starts only after that result's analysis/CSV push and generated-unit retirement. It measures the queued compiler/native-boundary changes with content-addressed stage/verdict caches; a changed image requires fresh matching-image verdicts. No duplicate scheduler or whole-image batch. Outside calls remain checked native kfuncs, inside calls need real compiled bodies, and limits stay unchanged. Canonical inputs and registered image are borrowed, never copied. Real-entry execution and per-call cost receive no credit from admission loads.

Raw: `results/wk-sched-compiler-refresh-20261015T183356Z/`. Native registry metadata references P's already measured bootstrap; no fresh registration boot is claimed. The completed publisher will add paired counts, first stops, cause classes/mechanisms and physical load readback.
