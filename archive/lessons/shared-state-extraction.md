# Making shared globals private let O2 erase their behavior

A per-function extractor can silently change Linux semantics by internalizing mutable globals. Optimization may then fold reads or delete writes whose observers were removed.

## What happened

The 2026-10-08 WK baseline limitation is recorded in the original index and the [WK archive](../history/2026-10-10-wk-whole-kernel-rounds.md). Its O2 regression checks that a shared read and write survive extraction; the repaired transport/state controls are `results/wk-transport-state-controls-20261008/`. The archive explicitly says the baseline delta includes this measurement repair as well as owner compiler changes.


The distinct 2026-10-10 extraction failure that retained a declaration without its storage definition is recorded in [extracted global definition](extracted-global-definition.md).

## Root cause

The extracted module no longer represented external observers of source state. Inference: ordinary dead-code elimination correctly optimized the wrong module semantics.

## Options and trade-offs

Private state makes fixtures compact and can improve generated code, but is invalid for externally mutable source objects. Retaining all image data preserves observers but costs memory and repeated parsing. Keeping reachable data with its actual initialization and external visibility gives compact units without invented immutability. It fits P4/P9, with genuine static readonly facts usable only when proved.

## Decision and rule location

[Design Data stays where it is and P4](../../docs/design.md) preserves original storage; [WK extraction protocol](../history/2026-10-10-wk-whole-kernel-rounds.md) preserves mutable visibility.

## Notice it early

Compare pre/post-O2 loads and stores to shared globals. Include a separately updated observer in a diagnostic; a constant fixture cannot catch lost shared behavior.

## Related lessons

[per function compilation](per-function-compilation.md), [debug type recovery](debug-type-recovery.md), [source less admissions](source-less-admissions.md).

October24 [native pointer imports/CSV](../../experiments/v-linking/native-pointer-data-20261024/analysis.md): the importer refused printk's original log_buf pointer cell. Bind the original cell before optimization, discarding the replacement initializer, so reads and writes still reach live original targets. Equal opaque LLVM pointer cells do not establish equal pointees: the shared recursive source comparison rejects changed target layouts, qualifiers and callback signatures. Host execution observes original pointer reassignment and writes through replacement code; KVM switches both buffer getters through five generations and unloads their modules while preserving original storage. This trusted-native binding supplies no pointer lifetime, NULL or effects guarantee.

October24 [automatic native import plans/CSV](../../experiments/v-linking/native-import-plan-20261024/analysis.md): derive data only from selected bodies and their inline helpers, stopping at unchanged native functions whose private state remains original. The unoptimized NTP frontend initially suggested 16 nonexistent assertion exports; standard intraprocedural LLVM simplification removes these dead calls without changing function ABIs. Always-inline helpers stay in callers. A host control also reproduces a wrong import request when another C file retains the same static helper name: consult the owning object’s original IR before treating an ELF name as that helper. The corrected extracted caller and the other file’s helper execute their separate expected results. Named source objects need original storage bindings; nameless debug records on string literals follow the existing module-constant path. Four source cuts prepare, one retains assembly discovery, and the generated printk plan passes KVM. These dependency proposals are neither source-write effects nor protected admission.

October25 [Boolean imports/CSV](../../experiments/v-linking/native-bool-data-20261025/analysis.md): GlobalOpt represents the original `tracefs_registered` byte as `i1` with a computed `DW_OP_stack_value` description. That value expression is not a source storage declaration. Native alias preparation now reads the saved configured C frontend before optimization and retains the original C allocation; Boolean byte encoding remains distinct from character storage, and computed descriptions still refuse. Keep the original optimized object and the pre-optimization description: a successful native baseline does not establish that every containing entry can be replaced.
