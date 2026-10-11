# A scalar replacement signature does not bind its state layout

Stock acceptance of a replacement's callable prototype and bounded map
accesses does not establish compatibility of the state those accesses use.

## What happened

The [shared-state layout prototype](../../experiments/proto/shared-state-layout/README.md)
compiled two equal-size, same-name BTF records with counter and marker fields
at opposite offsets. Both helpers have the same scalar prototype. All 16
reordered candidates sharing the original state map loaded and attached per
stock-JIT KVM guest, then incremented the original marker and left its final
counter short by the candidate increment. Separate native execution matched
all observations. The 16 compatible shared-map controls and 16 separate-map
controls with explicit scalar transfer preserved the unchanged history.
All 49 loads admitted; 192 calls per guest and 768 combined stages matched.
Unexpected errors were zero.
[Analysis and raw path](../../experiments/proto/shared-state-layout/analysis.md)
and [summary](../../experiments/proto/shared-state-layout/summary.csv) retain
the measured scope.

## Root cause

The scalar signature contains no state-record pointer. Each helper's map
access uses its compiled byte offsets. Sharing a descriptor supplies one
bounded storage object; it does not establish equality of these source field
interpretations. The actual load/attachment and subsequent wrong-field
observations establish this gap without assuming a verifier failure.

## Options and trade-offs

Sharing compatible state avoids transfer. Refusing an incompatible layout
before sharing prevents this observed corruption but requires accounting for
the state layouts each function accesses. Separate storage with field transfer
costs copying and coordinated publication; this fixture has four scalars and
no active invocation during transfer. It supplies neither general migration
nor an alias registry. Callable ABI compatibility remains a separate check.

## Decision and rule location

[Design Components and Safety](../design.md) already requires layout versions,
compatible linking and joint publication of type users. No new rule, product
gate or verifier change is added. The prototype measures ordinary stock scalar
maps and helper replacement, not the product's typed-pointer-store authority.

## Notice it early

Keep the scalar callable prototype fixed, swap two state fields at equal size,
and observe both fields and helper returns after an actual attachment. Use
distinct initial values and an actual unchanged-history control. A load-only
test misses this incompatibility.

## Related lessons

[Incomplete layout descriptions](btf-layout-version-omitted-representation.md)
and [equal layouts with different meaning](state-layout-versus-meaning.md)
cover separate compatibility failures. This result has different offsets
and measures actual stock map reuse and scalar helper attachment.

## Migrated state with partially published accessors, 2026-10-11

The [layout-user publication control](../../experiments/proto/layout-user-publication/README.md)
first executes an admitted scalar field migration, then publishes its writer,
reader or both. All 16 writer-only trials per separate native/stock-JIT guest
return the marker through the old-layout reader even though the final counter
and sum match the unchanged history. All 16 reader-only trials write the
marker and leave the final counter short by the middle increment, including
after the missing writer attaches. All 16 both-accessor controls preserve the
counter history and both helper returns. Native and JIT match 192 source calls
/ 384 helper calls each, 48 migrations each and 896 combined stage rows. All
97 loads admit and 96 compiled links attach/close; unexpected errors are zero.
[Analysis and raw path](../../experiments/proto/layout-user-publication/analysis.md)
and [summary](../../experiments/proto/layout-user-publication/summary.csv) retain
the measured scope.

Correct field transfer does not repair an accessor still compiled against the
previous offsets. Completing its binding later changes future interpretation
but does not undo earlier reads or writes. A final-counter-only check misses
the writer-only failure; record both returns at each publication phase. The
migration is explicit fixture C and every call finishes before manager work.
This measures the existing joint-type-user obligation, not generated migration,
concurrent entry exclusion or general accessor discovery. The rule remains in
Design Components and Safety; no product or verifier check is added.
