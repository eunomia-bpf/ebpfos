# Scheduler compiler follow-up

All827 scheduler originals are selected on committed compiler `ec836848102d0f5ad4618bd4f62ee23e414e11ae`, using registered image `0f682802abb43148f2c4985c558b5670ad5d4bef002b8860f415f1b31ee833a2` and four-CPU/4-GiB verifier configuration. Compilation, own-body and closure are pending. [Setup counts](setup.csv). The audited and pushed predecessor is [wk-sched-compiler-refresh-20261015T161029Z](../wk-sched-compiler-refresh-20261015T161029Z/analysis.md).

This follow-up starts only after that result's analysis/CSV push and generated-unit retirement. It measures the queued compiler/native-boundary changes with content-addressed stage/verdict caches; a changed image requires fresh matching-image verdicts. No duplicate scheduler or whole-image batch. Outside calls remain checked native kfuncs, inside calls need real compiled bodies, and limits stay unchanged. Canonical inputs and registered image are borrowed, never copied. Real-entry execution and per-call cost receive no credit from admission loads.

Raw: `results/wk-sched-compiler-refresh-20261015T172810Z/`. Native registry metadata references P's already measured bootstrap; no fresh registration boot is claimed. The completed publisher will add paired counts, first stops, cause classes/mechanisms and physical load readback.

A following incremental run is queued for U's committed bound-object consumer transport (`a91e8a6e8`), which landed after this frozen compiler. It waits for this run's audit, analysis/CSV push and generated-unit retirement, then coalesces any further committed compiler changes on the same registered image. No active compiler is restarted and no second scheduler run starts concurrently. `queued-followup-launch.json.gz` retains the host observer command.
