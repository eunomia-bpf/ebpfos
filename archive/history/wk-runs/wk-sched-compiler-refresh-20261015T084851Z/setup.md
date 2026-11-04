# Scheduler compiler follow-up

All827 scheduler originals are selected on committed compiler `142aebf1e1d140389cd0ae702075cd696534b342`, using registered image `88c947901ce935adf098c32dd67b4e0b2f740fb73ee4da4cf1b42a66bdfa37a5` and four-CPU/4-GiB verifier configuration. Compilation, own-body and closure are pending. [Setup counts](setup.csv). The audited and pushed predecessor is [wk-sched-compiler-refresh-20261015T074803Z](../wk-sched-compiler-refresh-20261015T074803Z/analysis.md).

This follow-up starts only after that result's analysis/CSV push and generated-unit retirement. It measures the queued compiler/native-boundary changes with content-addressed stage/verdict caches; a changed image requires fresh matching-image verdicts. No duplicate scheduler or whole-image batch. Outside calls remain checked native kfuncs, inside calls need real compiled bodies, and limits stay unchanged. Canonical inputs and registered image are borrowed, never copied. Real-entry execution and per-call cost receive no credit from admission loads.

Raw: `results/wk-sched-compiler-refresh-20261015T084851Z/`. Native registry metadata references P's already measured bootstrap; no fresh registration boot is claimed. The completed publisher will add paired counts, first stops, cause classes/mechanisms and physical load readback.

The later committed checked-loop and argument-transport compiler changes are queued as one coalesced follow-up, after this run completes its audited analysis/CSV push and generated-unit retirement. The current compiler/image/configuration stays frozen; the concurrent1,012-root BusyBox check is separate and creates no whole-image batch. Raw queue receipt: `queued-followup.json.gz`.

P’s complete5,808-ID context-switch assembly image is queued for the following run ([inputs and limits](context-boundary.md), [CSV](context-boundary.csv)). The current image remains unchanged; no admission or execution credit follows from registration.
