# Scheduler compiler follow-up

All827 scheduler originals are selected on committed compiler `ba37b2996ec26ce025bb4d2ffbd8037a3675021e`, using registered image `88c947901ce935adf098c32dd67b4e0b2f740fb73ee4da4cf1b42a66bdfa37a5` and four-CPU/4-GiB verifier configuration. Compilation, own-body and closure are pending. [Setup counts](setup.csv). The audited and pushed predecessor is [wk-sched-forward-refresh-20261015T065209Z](../wk-sched-forward-refresh-20261015T065209Z/analysis.md).

This follow-up starts only after that result's analysis/CSV push and generated-unit retirement. It measures the queued compiler/native-boundary changes with content-addressed stage/verdict caches; a changed image requires fresh matching-image verdicts. No duplicate scheduler or whole-image batch. Outside calls remain checked native kfuncs, inside calls need real compiled bodies, and limits stay unchanged. Canonical inputs and registered image are borrowed, never copied. Real-entry execution and per-call cost receive no credit from admission loads.

Raw: `results/wk-sched-compiler-refresh-20261015T074803Z/`. Native registry metadata references P's already measured bootstrap; no fresh registration boot is claimed. The completed publisher will add paired counts, first stops, cause classes/mechanisms and physical load readback.

The report controller now retains the scheduler intersection of the original145 BusyBox regressions, with original commit/workstream evidence and same-module first-stop positions. `regression-reporter-reload.json.gz`, `module-reporter.py.gz` and `regression-followup.py.gz` retain this reporting-only continuation; the existing scoped child, compiler inputs, limits and measurement are unchanged.

[Runtime source retention and host controls](source-retention.md) preserve the admitted typed artifacts needed by link-style activation before intermediate directories retire. Actual new admission counts and source availability remain pending.

U compiler `9dcda271ee1643e66df4334103ce80b0997ce878` is queued for one scheduler follow-up after this current measurement is audited and pushed. Newer committed compiler changes coalesce only when that next run launches. The registered image remains `88c947901ce935adf098c32dd67b4e0b2f740fb73ee4da4cf1b42a66bdfa37a5` and limits/configuration remain fixed. `next-compiler-followup.json.gz`/`next-followup.py.gz` retain the scheduling record; it adds no compilation, KVM or admission result now.

[Compiler-only checkpoint and import repair](checkpoint-reporting.md) publishes the whole named compile cohort before verifier joining, with own-body/closure explicitly pending. Its reporter reload keeps the existing scoped compiler child and frozen inputs.

P's [checked-call provider class](../../../../experiments/p-asm-files/native-checked-class-20261015.md) is a separate272-registration diagnostic image, not a replacement for this5,807-entry image. Its149 advanced source functions are LLVM checks, not scheduler admissions. The older machine archive's164 generated ABI helpers need integration with that provider before a guest switch can preserve this boundary. The current and queued compiler reruns keep image88c947901ce9; this note claims no adoption or verifier delta from the provider image.
