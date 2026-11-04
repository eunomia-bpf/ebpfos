# Scheduler compiler follow-up

All827 scheduler originals are selected on committed compiler `18db88cc9c3ed27e7932e30b381b47a3c86d1838`, using registered image `761333bc7163b39b43a91391ad13ddc7de0db80e9c328f59480415ae77099249` and four-CPU/4-GiB verifier configuration. Compilation, own-body and closure are pending. [Setup counts](setup.csv). The audited and pushed predecessor is [wk-sched-compiler-refresh-20261015T215253Z](../wk-sched-compiler-refresh-20261015T215253Z/analysis.md).

This follow-up starts only after that result's analysis/CSV push and generated-unit retirement. It measures the queued compiler/native-boundary changes with content-addressed stage/verdict caches; a changed image requires fresh matching-image verdicts. No duplicate scheduler or whole-image batch. Outside calls remain checked native kfuncs, inside calls need real compiled bodies, and limits stay unchanged. Canonical inputs and registered image are borrowed, never copied. Real-entry execution and per-call cost receive no credit from admission loads.

Raw: `results/wk-sched-compiler-refresh-20261015T225224Z/`. Native registry metadata reuses the predecessor's measured bootstrap; no fresh registration boot is claimed. The completed publisher will add paired counts, first stops, cause classes/mechanisms and physical load readback.
