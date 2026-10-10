# Source inventories did not establish exclusive ownership

A field census can identify observed writes without proving that no other alias, callback or source path accesses the object. Unsupported metadata cannot be silently treated as absent.

## What happened

The [M3 discovery archive](../history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md) records interior array aliases, empty members versus unknown size, folded source-type ambiguities and a null debug location crash whose partial inventory was discarded. The [kfifo lifecycle archive](../history/toolchain-before-end-state/kfifo-lifecycle/README.md) records a parser emitting a plan after skipping the fifth `void *data` member. The 2026-10-05 [M3 port archive](../history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md) rejects stale ownership layout versions.

The [2026-10-02 descriptor-binding controls](../history/toolchain-before-end-state/kfifo-lifecycle/DESCRIPTOR-BINDING.md) expose missing facts separately. A type-compatible `data→source` relation loaded but left the actual queue byte unchanged; swapping counter mappings loaded but updated the wrong counter; mapping two request slots to key zero loaded but left slot one uninitialized. Positive bindings, explicit missing-relation failures and interleaved two-object controls are retained in `results/kfifo-binding-{source,x86-v3-swapped,x86-v3-alias}-20261002/` (the alias retry is `...-20261002b/`). DWARF supplied offsets and shapes; pointer relationship, semantic field correspondence and object identity were supplied by the experiment. These controls cannot be counted as automatic inference. [Member-capacity controls](array-member-bounds-versus-allocation.md) additionally show why a compatible pointer field does not establish its target extent.

The [2026-07-28 source-accounting review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-agent-workspace-rq3-oracle-accounting-repair.md) found deployed sources omitted and operation ownership inferred with an unrestricted regex. It read the actual module Makefile, configured FUSE source set and explicit registered VFS tables, separating six Wrapfs sources/34 slots from fifteen configured FUSE sources/83 slots. These were descriptive counts, not LOC, safety or performance scores. This earlier correction illustrates why an inventory must follow the actual configured declarations and consumers.

The 2026-10-10 [read-only local-address merge](read-only-merge-local-effects.md) correction distinguishes excluding observed local data effects from proving exclusive access to the public APIC key. Its two corrected local stores grant no ownership fact for foreign addresses.

## Root cause

Inference: incomplete observation was at risk of becoming a negative fact or authority grant. Layout identity also did not prove synchronization or lifetime.

## Options and trade-offs

Heuristic censuses are cheap for prioritization but cannot certify completeness. Conservative ambiguity/unknown states reduce apparent coverage but preserve honest proof obligations. Full source/BTF alias and layout-user analysis costs effort and supports source-exact write authority under P3/P4/P5. Runtime checks or copied objects do not recover the missing static ownership proof; no census alone establishes performance.

## Decision and rule location

[Design function/type safety](../design.md) computes source writes and layout users; idiom candidate inventories remain observations under [WK protocol](../history/2026-10-10-wk-whole-kernel-rounds.md).

## Notice it early

Include unsupported members, empty/unknown extents, unions, dynamic arrays and aliases in controls. Preserve unresolved views explicitly.

## Related lessons

[function type safety units](function-type-safety-units.md), [typed memory model](typed-memory-model.md), [stale pointee layouts](stale-pointee-layouts.md).
