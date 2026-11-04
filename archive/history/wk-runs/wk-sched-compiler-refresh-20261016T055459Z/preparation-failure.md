# The next global binding stage still used strict imports

The523bda0f7 scheduler refresh passes native preparation and assembly, then stops before all827 root compilations: global binding reconstruction imports the complete catalog with strict NativeSet and rejects SEQ_printf's unadapted source ABI. [Actual phases/counts](preparation-failure.csv). No root compiler or KVM call occurred;562/209/75 remains the last completed scheduler measurement.

Raw `results/wk-sched-compiler-refresh-20261016T055459Z/sched/bindings.gz` retains the actual strict refusal. The proposed wiring carries compatible-catalog mode through both global reconciliation points without repeating source-frame reconstruction; strict per-unit imports remain unchanged. The [complete actual binding/unit-preparation replay](catalog-preparation.md) now passes; the strict negative ABI control still refuses. Raw is under `catalog-bindings-repair/`. Eight pipeline/39 cache controls pass. This host repair adds no per-function admission.

An initial candidate diagnostic accidentally rebuilt the cached log producer's source path, then correctly refused the unknown new pass. [Cached-origin evidence and repair](cached-origin.md). Canonical IR/BTF/images are borrowed, not copied. No verifier semantics, budget or native set changes.
