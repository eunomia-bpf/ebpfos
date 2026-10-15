# Scheduler compiler follow-up

All827 scheduler originals are selected on committed compiler `bb86a7e9b1b98c2818ec1bdaa966a50c14fa2a21`, using registered image `2ce9c4a2248f673f11f0e8f1f6ea1b131f481d064b09faf52c2714591de4ac4d` and four-CPU/4-GiB verifier configuration. Compilation, own-body and closure are pending. [Setup counts](setup.csv). The audited and pushed predecessor is [wk-sched-compiler-refresh-20261015T123955Z](../wk-sched-compiler-refresh-20261015T123955Z/analysis.md).

This follow-up starts only after that result's analysis/CSV push and generated-unit retirement. It measures the queued compiler/native-boundary changes with content-addressed stage/verdict caches; a changed image requires fresh matching-image verdicts. No duplicate scheduler or whole-image batch. Outside calls remain checked native kfuncs, inside calls need real compiled bodies, and limits stay unchanged. Canonical inputs and registered image are borrowed, never copied. Real-entry execution and per-call cost receive no credit from admission loads.

Raw: `results/wk-sched-compiler-refresh-20261015T134004Z/`. Native registry metadata references P's already measured bootstrap; no fresh registration boot is claimed. The completed publisher will add paired counts, first stops, cause classes/mechanisms and physical load readback.

One waiting follow-up observer (PID3292687) records committed compiler `fa27452a45f2b236305058ec1f55e6c4ac84d0b0` and coalesces later compiler changes when the current run completes. It starts only after the current result analysis/CSV is pushed and generated units are retired; no second concurrent scheduler or whole-image batch is launched. `queued-followup-launch.json.gz` retains the actual observer launch, not a new compiler/KVM execution.
