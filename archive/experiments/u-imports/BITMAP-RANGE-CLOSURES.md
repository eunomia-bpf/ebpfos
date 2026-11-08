# Original bitmap range closures — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**Two compiled / two stock-admitted / two running**: `__bitmap_set` and
`__bitmap_clear`, complete original leaf closures with no external source
implementation. Separate four-vCPU native/BPF KVM guests match **1,024
paired cases, zero differences**. The exact object also passes fresh admission
on the saved canonical image.

The initial compiler run stopped before codegen: `write has no exact
argument/extent contract`. The existing symbolic integer-buffer declaration
could not follow the advancing pointer PHI or its exit/tail PHIs. The C++
analysis now walks GEPs, PHIs, selects and pointer bitcasts. Every terminal
must be the same source argument. Other arguments, mixed allocations, pointer
loads/calls, erased pointers and rootless cycles do not qualify.

This is source attribution, not permission or a bound. The original SSA
addresses, signed loop tests, four eight-byte read/modify/write stores, masks,
loads and zero-length paths remain. A read-only instruction report compares
both complete source bodies before/after annotation and retains both original
`mustprogress` loop attachments. Its first attempt compared renumbered metadata
IDs literally; correcting that report changed no compiler or guest execution.
Original physical signatures stay `void(ptr, i32, i32)`.

No per-function compiler case, loop cap, bitmap replacement algorithm, native
import, argument helper, field accessor or new L1 implementation is added.
The unchanged stock verifier must prove actual allocation accesses and
termination in the compiled caller's context. Arbitrary signed lengths,
independent arbitrary-buffer exports, shared synchronization, ownership
handoff and general field authority remain unproven. Map allocation bounds
are not a claim of isolation between every C subobject in the map.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-bitmap-range-closures-20261007`, [results/u-bitmap-range-closures-20261007.tar.gz (record)](../../history/data/u-bitmap-range-closures-20261007.tar.gz.md).

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#bitmap-range-closures).
