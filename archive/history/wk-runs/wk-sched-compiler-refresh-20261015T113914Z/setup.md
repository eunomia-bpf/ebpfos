# Scheduler compiler follow-up

All827 scheduler originals are selected on committed compiler `3737fb8a1edf2832e711c8055c88412b8263bee7`, using registered image `2ce9c4a2248f673f11f0e8f1f6ea1b131f481d064b09faf52c2714591de4ac4d` and four-CPU/4-GiB verifier configuration. Compilation, own-body and closure are pending. [Setup counts](setup.csv). The audited and pushed predecessor is [wk-sched-compiler-refresh-20261015T103846Z](../wk-sched-compiler-refresh-20261015T103846Z/analysis.md).

This follow-up starts only after that result's analysis/CSV push and generated-unit retirement. It measures the queued compiler/native-boundary changes with content-addressed stage/verdict caches; a changed image requires fresh matching-image verdicts. No duplicate scheduler or whole-image batch. Outside calls remain checked native kfuncs, inside calls need real compiled bodies, and limits stay unchanged. Canonical inputs and registered image are borrowed, never copied. Real-entry execution and per-call cost receive no credit from admission loads.

Raw: `results/wk-sched-compiler-refresh-20261015T113914Z/`. Native registry metadata references P's already measured bootstrap; no fresh registration boot is claimed. The completed publisher will add paired counts, first stops, cause classes/mechanisms and physical load readback.

One follow-up coalesces committed compiler changes after3737fb8a1 (including the new checked callback-field views and native ABI provider replay), keeping this typed-storage image and verifier configuration/limits. It starts only after this827-root run’s complete audited result and exact analysis/CSV push, then intermediate retirement. No extra compiler/KVM run has started. Raw queue: `results/wk-sched-compiler-refresh-20261015T113914Z/queued-next-compiler.json.gz`.
