# Scheduler compiler follow-up

All827 scheduler originals are selected on committed compiler `71713b575d3d4c92f20a606b423a3c60f60acbc3`, using registered image `c431e6a202d51a7b07d3e9f15d14a8f82cc680bed707da4f62ba968dd2c23fbe` and four-CPU/4-GiB verifier configuration. Compilation, own-body and closure are pending. [Setup counts](setup.csv). The audited and pushed predecessor is [wk-sched-compiler-refresh-20261015T093420Z](../wk-sched-compiler-refresh-20261015T093420Z/analysis.md).

This follow-up starts only after that result's analysis/CSV push and generated-unit retirement. It measures the queued compiler/native-boundary changes with content-addressed stage/verdict caches; a changed image requires fresh matching-image verdicts. No duplicate scheduler or whole-image batch. Outside calls remain checked native kfuncs, inside calls need real compiled bodies, and limits stay unchanged. Canonical inputs and registered image are borrowed, never copied. Real-entry execution and per-call cost receive no credit from admission loads.

Raw: `results/wk-sched-compiler-refresh-20261015T103846Z/`. Native registry metadata references P's already measured bootstrap; no fresh registration boot is claimed. The completed publisher will add paired counts, first stops, cause classes/mechanisms and physical load readback.

A single compiler follow-up is queued behind this run: requested committed revision `55500676d28329803e18c6bbbb0dfae3a4e2aadf`, coalescing subsequent committed compiler changes at launch. It waits for this run’s complete audit, pushed analysis/CSVs and generated-unit retirement; it has started no additional compiler or KVM run. Request evidence: `results/wk-sched-compiler-refresh-20261015T103846Z/queued-followup-request.json.gz`. The same registered image and verifier limits remain selected.

The unstarted successor now selects U’s typed-storage image2ce9c4a2248f; current run unchanged. [Queue and image readback](typed-storage-followup.md).
