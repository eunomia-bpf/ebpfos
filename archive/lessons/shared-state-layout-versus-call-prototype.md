# A scalar replacement signature does not bind its state layout

Stock acceptance of a replacement's callable prototype and bounded map
accesses does not establish compatibility of the state those accesses use.

## What happened

The [shared-state layout prototype](../../experiments/proto/archive/process-versions/shared-state-layout/README.md)
compiled two equal-size, same-name BTF records with counter and marker fields
at opposite offsets. Both helpers have the same scalar prototype. All 16
reordered candidates sharing the original state map loaded and attached per
stock-JIT KVM guest, then incremented the original marker and left its final
counter short by the candidate increment. Separate native execution matched
all observations. The 16 compatible shared-map controls and 16 separate-map
controls with explicit scalar transfer preserved the unchanged history.
All 49 loads admitted; 192 calls per guest and 768 combined stages matched.
Unexpected errors were zero.
[Analysis and raw path](../../experiments/proto/archive/process-versions/shared-state-layout/analysis.md)
and [summary](../../experiments/proto/archive/process-versions/shared-state-layout/summary.csv) retain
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

[Design Components and Safety](../../docs/design.md) already requires layout versions,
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

The [layout-user publication control](../../experiments/proto/archive/native-abi/layout-user-publication/README.md)
first executes an admitted scalar field migration, then publishes its writer,
reader or both. All 16 writer-only trials per separate native/stock-JIT guest
return the marker through the old-layout reader even though the final counter
and sum match the unchanged history. All 16 reader-only trials write the
marker and leave the final counter short by the middle increment, including
after the missing writer attaches. All 16 both-accessor controls preserve the
counter history and both helper returns. Native and JIT match 192 source calls
/ 384 helper calls each, 48 migrations each and 896 combined stage rows. All
97 loads admit and 96 compiled links attach/close; unexpected errors are zero.
[Analysis and raw path](../../experiments/proto/archive/native-abi/layout-user-publication/analysis.md)
and [summary](../../experiments/proto/archive/native-abi/layout-user-publication/summary.csv) retain
the measured scope.

Correct field transfer does not repair an accessor still compiled against the
previous offsets. Completing its binding later changes future interpretation
but does not undo earlier reads or writes. A final-counter-only check misses
the writer-only failure; record both returns at each publication phase. The
migration is explicit fixture C and every call finishes before manager work.
This measures the existing joint-type-user obligation, not generated migration,
concurrent entry exclusion or general accessor discovery. The rule remains in
Design Components and Safety; no product or verifier check is added.


## Original Linux accessors with moved fields, October 12

[RT's prefix-layout measurement](../archive/experiments/rt-component-runtime/prefix-analysis.md)
moves the min/max sample array by eight bytes while adding an unsigned field.
C++ compilation maps all 37 original loads/stores from old to new BTF fields;
its two direct private-helper calls keep the complete record base. Shifting
that base at each function entry would apply the move twice on nested calls.
The first preparation instead failed because generated debug members kept the
old declaration order. Typed linking correctly refused the rebuilt caller;
emitting both the new member order and offsets fixed the actual contract.

Eight whole-graph publications and 112 source calls match a separate native
reference that runs the unmodified Linux algorithm on its original record.
The generated migration, inverse and cancellation execute as admitted eBPF;
partial copies/bindings and unavailable inverses preserve current active state.
The earlier tail layout also passes. This adds supported constant-offset source
relayout to the known private object domain, not arbitrary user discovery,
escaped-reference rebasing or a complete switching proof. The existing design
and switching obligations remain the rule location.


## Packed sample representation and local users, October 12

[RT's nested-field reorder](../archive/experiments/rt-component-runtime/packed-analysis.md)
swaps sample timestamp/value fields. Linux copies both as an `i64` and also
extracts the timestamp from its low half. Updating addresses alone would retain
the wrong register interpretation; splitting that access would change its width.
The compiler maps the physical word and converts bits in registers while keeping
the original load/store. The private helper's sample formal, two local samples
and eight debug fragments also change with the parent. All 51 source access
widths remain, including 29 packed words. Native reference calls use the original
Linux record/algorithm with named-field transfer, independently of this rewrite.

Eight publications and 112 calls match in separate KVM guests; cancellation and
prefix/tail regressions pass. A new host preparation first confused BTF model
byte sizes with debug/member bit sizes, then the runner passed a transform option
to the contract tool. Both failures are retained and repaired before guest claims.
This covers named integer fields and equal-size local construction, not arbitrary
allocation changes, escaped references, concurrent atomic transformations or a
complete type-user census. Existing design/switching obligations own the rule.


## Component data declarations were absent from BTF, October 12

[RT's separately emitted migration variants](../archive/experiments/rt-component-runtime/handover-analysis.md)
first refused callable linking: the read-only request definition used a byte
memory ABI while the external declaration retained a record pointer. A scalar
operation interface carries exactly the value that caller needs. Generated
migrators join the engine/caller closure so their physical memory ABI is prepared
together. This does not change any ordinary Linux function interface.

Linking then reached an actual shared global but refused because its external
symbol had no BTF variable record. The C++ ELF preparation pass now emits the
external variable from a retained complete source record whose by-value layout
matches the IR. It creates no definition or private storage. Standard libbpf
binds the matching actual global and refuses an equal-size declaration with
reordered member names. Four syscall roots admit and execute against that one
storage domain. Runtime publication compares the actual migration entry's BTF,
including the owned domain version, as well as typed caller links. This is scoped
to the supported source descriptions, not discovery of arbitrary global users.


## Changed sample capacity and construction, October 12

[RT's sample growth](../archive/experiments/rt-component-runtime/growth-analysis.md)
changes array stride as well as member offsets. Retained fields can occupy
unequal container extents: recursively matching their names and integer types
uses each layout's stride, while a whole-field byte copy requires equal size
and representation. The two source local samples also need new capacity and
matching lifetime extents. Rewriting only their field addresses would leave
construction and debug descriptions inconsistent with the changed helper type.
The pass keeps complete object bases and original memory widths, grows each
single static allocation, and changes its exact lifetime sizes. Unknown extents
or unsupported users refuse. Trailing padding carries no named source value;
the source closure does not observe it. This handles these private construction
sites, not escaping objects, general allocators or the full type-user census.
The design and switching obligations remain the rule location.
