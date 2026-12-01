# A compiled callee was absent from its open load group

A function's successful BPF emission does not guarantee that a load contains every body required to check it. A callee can be compiled in the inventory yet absent from a selected open load group, so a libbpf failure must not be reported as the caller's verifier rejection or as proof that the immediate callee never compiled.

The [October20 memory overlap rerun](../experiments/p-asm-files/memory-20261020/analysis.md)
initially lifts `memset_orig` but omits the separately called `memset` entry.
KVM stops in libbpf before verification. Selecting both original symbols from
the same assembled object supplies the complete fixture closure and admits
all three source bodies. This repairs test orchestration, with no invented
implementation or native binding; the failed selection remains raw.

## What happened

The nine-gain recurrence below is recorded by [ef12fc4d](https://github.com/eunomia-bpf/ebpfos/commit/ef12fc4d), 2026-10-10; the retained original object verdicts and load-scope audit are distinct from a completed whole-image delta.

On 2026-10-10 [71eb9723](https://github.com/eunomia-bpf/ebpfos/commit/71eb9723) reported three further compilation gains with no measured own-body admission. `arg_track_join` and `__free_by_rcu` emitted 475 and 28 slots, but their loads lacked `arg_join_imprecise` and `do_call_rcu_ttrace` respectively. Those immediate callees were compiled in the inventory but absent from the open groups; the roots also reached 1,266 and 1,304 uncompiled/unavailable transitive dependencies. Libbpf reported missing BTF externs before checking their own bodies.

`clear_stack_for_all_offs` emitted 320 slots but was not checked after a different global's return-ABI error in a saturated log. Two complete raw verdicts were reusable; the transient log-capacity result remained uncached. Evidence: `results/wk-newly-compiled-stock-20261010/summary.json.gz`, including its explicit `load_scope_note`, and [WK report](../../experiments/wk-whole-kernel/STATUS.md). No placeholder bodies or execution were used.

A subsequent checkpoint attempted stock loading of nine more compilation gains from that same frozen compiler in 9.554 seconds. All nine failed in libbpf opening, before any own-body check; all nine complete raw verdicts have independently matched parent object/image/BTF/loader keys and are reusable. Six first name `mod_node_page_state`, and one `down_write`; both fail independent compilation for typed CPU/context storage (U). The other two name `folio_rotate_reclaimable` and `is_valid_gup_args`, which emitted 21 and 41 slots but are absent from their open load groups. [Observed callees and exact inventory states](../../results/wk-compile-gains-stock-20261010/observed-load-symbols.json.gz), [raw checkpoint/audit](../../results/wk-compile-gains-stock-20261010/summary.json.gz). Across the diagnostic checkpoints, 13 of 17 compilation gains have stock load attempts: one own body admitted, 12 unmeasured. Four remain unprepared; this is not a full admission/closure delta or single-rule incremental timing. [Scope and names](../../results/wk-compile-gains-stock-20261010/compilation-gain-coverage.json.gz). Generated control objects were deleted and the source/logs compressed.

## Root cause

Compilation inventory, supplied load object and transitive dependency closure are different sets. The retained summary identifies absent loaded definitions separately from uncompiled downstream dependencies and records `not_checked` for the named roots.

## Options and trade-offs

Loading only the root is small but cannot satisfy BPF_PROG_LOAD's required actual callee bodies. Supplying the available faithful group can permit independent checks, at greater preparation, object size and stock proof cost; unavailable dependencies remain open. Empty stand-ins or native bindings might hide preparation failures but violate the source and current architecture. Reporting the root as unmeasured preserves the gradient's meaning while retaining the compilation gain. This fits [Design P3/P4/P9](../../docs/design.md) and supplies no performance claim.

## Decision and rule location

[Design Measurement](../../docs/design.md) separates own-body checks from closure completeness; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires honest raw failures. These rows remain unmeasured until their actual named checks run. Available-body grouping and unresolved closures remain WK work.

## Notice it early

Compare inventory presence with definitions in the actual load object, then locate the named function's verifier section. Distinguish missing immediate bodies, uncompiled transitive dependencies, another global's rejection and the root's own verdict.

## Related lessons

[Global verification attribution](global-verification-attribution.md), [barrier dependency closure](barrier-dependency-closure.md), [partial cohort scope](partial-stock-cohort-scope.md), [extracted global definition](extracted-global-definition.md).
