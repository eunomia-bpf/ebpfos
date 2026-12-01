# An LLVM record spelling identified the wrong source field

A compiler can preserve a kernel store's byte address while losing the source
record that owns that field. Treating the remaining LLVM record name and
equal layout as BTF field identity can therefore grant the wrong function's
write authority. The actual hlist counterexample and the excluded candidate
population are retained in the [producer analysis](../experiments/proto/archive/typed-memory/list-tree-writer-phases/analysis.md).

## What happened

The [October 13 ID lookup prototype](../experiments/proto/archive/loops/serio-match-verified-steps/analysis.md)
finds a preparation recurrence: canonical `serio_match_port` uses a four-byte
`struct.anon.50` layout where source names `serio_device_id`. A literal LLVM
name query aborts before BPF emission; following the original GEPs supplies
private fixture offsets without asserting source/BTF identity. Completed
separate-native KVM then matches 4,480 lookup comparisons. This is a coordinate
repair, with no write authority, type permission or original WK admission
inferred. The preflight failure and actual source layouts remain compressed
with the prototype's attempt extract.

On 2026-10-10,
[407b44cd](https://github.com/eunomia-bpf/ebpfos/commit/407b44cd525d5910a39fe844f5041a4da6fc2b1d)
published the census, both native guests, original candidate counts and the
source-field counterexample. The [attempt CSV](../experiments/proto/archive/typed-memory/list-tree-writer-phases/attempts.csv)
keeps the two 36-case guests separate; their node-state checks do not validate
the discarded field attribution.

The [list/tree writer prototype](../experiments/proto/archive/typed-memory/list-tree-writer-phases/README.md)
tried a diagnostic fallback from LLVM's GEP record name and byte layout to BTF.
Canonical `__vector_schedule_cleanup` instruction 43 spells its destination
`struct.list_head`, element one. Source scope `hlist_add_head`, Linux list.h
line 1075, instead writes `hlist_node.pprev`. The lazy inspection also reports
that LLVM's `struct.hlist_node` is absent and `struct.list_head` is `{ptr, ptr}`.
[One-row counterexample](../experiments/proto/archive/typed-memory/list-tree-writer-phases/layout-counterexample.csv),
raw `results/proto-list-tree-writer-phases-20261010/layout-counterexample.gz`.

## Root cause

The [October 15 enclosing-lock comparison/CSVs](../archive/experiments/u-imports/native-forwarding-20261015/analysis.md)
finds two conservative stops when deriving an incoming allocation
requirement: the native lock sits in anonymous union storage, and BTF has
two typedef pointer spellings of the same exact enclosing record. Following
only pointer-free storage and comparing that actual record preserves source
identity without deriving active-arm or loaded-field facts. An initial
scalar-consumer-only condition incorrectly accepted a union pointer overlay;
the retained negative control now excludes every pointer-bearing alternative.
All17 complete source/machine bodies and writer tables remain equal. The
ownership group gains0 admissions: add_wait_queue clears its native lock
argument, then rejects a nullable list reload. An allocation precondition
does not establish the list's linked phase or authorize a write through it.
The rule lives with [checked global contracts](../history/idioms/memory-model.md).

The [October 13 VMA path/CSV](../../experiments/v-verifier/VMA-REAL-CALLERS-20261013.md)
finds the reverse attribution loss: the prepared source records an enclosing
VMA at member offset 136, but the collector uses the native `rb_node` prototype
and reports both stores at offset 24 as outside that type. Consume the source
container view only after its original record/displacement and complete native
layout match. Both stores then name `shared.rb_subtree_last` at VMA offset 160.
Wrong layouts/stale offsets refuse; negative member-relative stores rebase
correctly. Thirty-six existing field controls pass. Scoped KVM with the repaired
row still rejects all three original objects at their earlier caller/scalar
stops; correct write coordinates supply no pointee or lifetime proof.

Opaque-pointer record layout sharing preserves address computation while
losing the original source record name. Both nodes occupy two pointer words,
but `list_head.prev` and `hlist_node.pprev` have different BTF pointee types
and write permissions. Equal offset/size and an LLVM spelling cannot restore
that source identity. This is field attribution, separate from proving the
value non-null, live or a legal write destination.

## Options and trade-offs

Using the name/shape fallback increases reported coverage cheaply but assigns
the wrong field in this actual case. Original BTF argument/global provenance
retains identity for more restricted paths. Recovering further identities
from source/debug/value flow needs ambiguity handling and more analysis;
scope names alone are not a general proof. Layout-only candidates can still
guide investigation if kept separate from permissions and invariants.

Retaining the 2,294 candidates for investigation preserves useful coverage
without treating it as permission. Recovering source identity from actual
arguments, globals and checked value flow costs compiler work and can leave
more writes unresolved; guessing from the shape is cheaper but fails this
observed Linux store. A blanket trusted-field fallback would bypass the
approved verifier's exact function/field obligation. No runtime overhead or
admission delta was measured by the census. Source-exact field authority fits
[Design Verification](../../docs/design.md#verification); its published field facts
exclude these candidates. These are inferred engineering trade-offs, rather
than additional measured compiler alternatives.
[Final coverage and exclusions](../experiments/proto/archive/typed-memory/list-tree-writer-phases/analysis.md).

## Decision and rule location

The prototype retains 2,294 layout-only candidates separately and excludes
them from its BTF-identified field facts. It introduces no product rule,
annotation or read promotion. [Design](../../docs/design.md#verification) and
[memory model](../history/idioms/memory-model.md) own exact source write authority.
The [analysis and CSVs](../experiments/proto/archive/typed-memory/list-tree-writer-phases/analysis.md)
also retain unresolved writers and legitimate NULL/poison states. Its 36-case
native KVM control is separate evidence about node states, not this fallback's
safety or a whole-image proof. Two native guests retain the same 36 cases:
sorting temporarily makes both circular-list fields NULL in some nodes,
so construction alone cannot support either permanent non-null fact.

## Notice it early

Compare source field identity with LLVM layout at structurally equal records,
including a pointer versus pointer-to-pointer member. Keep a resolved layout
candidate distinct from a BTF-identified writer; never grant permissions from
a GEP type name. The actual hlist store is a counterexample to that shortcut.

## Related lessons

[Nullable destinations](nullable-reload-is-not-a-valid-write-destination.md),
[function/type authority](function-type-safety-units.md),
[debug type comparison](cloned-debug-prototype-identity.md).

## October 11: retained source values recover some merged identities

The [focused follow-up](../../experiments/proto/archive/typed-memory/debug-list-tree-field-identity/analysis.md)
analyzes 208 direct stores in twenty selected canonical functions. Dominating
source `dbg.value` descriptions in the store's active inline frames, constant
GEP offsets and BTF member-layout/type comparisons recover 170 target-field
candidates, including 155 of 192 layout-only candidates. Six apparent
`list_head.prev` stores instead name `hlist_node.pprev`, with pointer-to-pointer
type. Another apparent list field is `hlist_bl_node.pprev`, outside the four
target records. Thirty-seven identities remain unavailable; no conflicting
matched identity occurs in this selection.

This is host compiler evidence, not a guest execution, global invariant or
permission proof. One existing BTF pointer-chain control (`list_sort` instruction
17) remains unavailable to the debug-only walker, so retained source descriptions
cannot replace original BTF roots and typed load paths. Other inline frames,
non-dominating descriptions, unhandled embedded layouts and missing value
descriptions remain gaps. Source field identity still does not prove a stored
value live, non-null or authorized. Workstream U owns the product decision.

Raw: `results/proto-debug-list-tree-field-identity-20261010/`; complete and partial
attempts are preserved separately, with adjacent nine CSV extracts totalling
209,812 bytes. No whole-image compile/load batch or product change was made.

[BTF member numbers and offsets](llvm-btf-member-index-mismatch.md).

The [U writer-table correction](../archive/experiments/u-imports/pointer-field-identity-20261011.md)
also distinguishes a field declaration from its enclosing object view.
`outer.embedded.pointer` and `embedded.pointer` name one BTF pointer member;
separate nullability records can omit another view's NULL writer. The compiler
now combines embedded/array instances by the declaring member while retaining
the original destination view for authority. Five new host counterexamples
and five scoped ring/zone source checks pass. These are accounting checks,
with no read promotion, admission credit or new KVM execution; publication
phases and complete writer coverage remain required.

The [debug-type follow-up](../history/data/proto-debug-list-tree-field-identity-20261010.md) retains interrupted host attempts separately. Partial dominating source-debug claims recover some hlist identities where equal-layout LLVM names differ, and identify an out-of-target hlist_bl_node. One analyzer is explicitly stopped; another session disappears without an exit record. Those candidate rows neither complete selected coverage nor grant pointer validity or write authority. Source-debug recovery must preserve inline-frame scope, ambiguous/unavailable identities and incomplete execution separately from byte layout.

The [callback-result follow-up/CSV](../archive/experiments/sc-static-calls/CALLBACK-RESULTS-20261013.md)
recovers the namespace ops field from a source callback's BTF result and an
exact embedded-record displacement. The initial full-parent-layout check
refuses `user_namespace` despite equal 832-byte extents, while the selected
`ns_common` record matches. A zero instance index and
constant displacement can instead follow the independently typed parent's
BTF members, requiring the selected record's complete storage match. Union
paths, ambiguous records, changed offsets and missing callback signatures
refuse. Two actual namespace bodies recover `proc_ns_operations.owner`, but
its unknown writers remain; typing does not close its target set or grant
return/write authority. Thirteen controls and 102 existing callback controls
pass, with unchanged source IR and no new KVM admission. Raw includes the
initial layout refusal and failed controls; the first assertion incorrectly
treated a known immutable initializer's target as unknown, then retained a
mutable source slot to check the actual open-set obligation.

The [October 14 native-parent effect comparison/CSV](../archive/experiments/sc-static-calls/PARENT-EFFECT-SPANS-20261014.md)
finds a redundant fallback after every complete parent and additional native
view has already been checked. For an erased origin, choosing its smaller
contained child again rejects a valid parent span. The scoped 431-body scan
removes 40 unattributed writes in five executed bodies, retaining callback
producers and scoped unknown effects. Sixteen controls keep conflicting,
missing/non-dominating parents, callback overlays and overruns open. This is
source-effect attribution, with no pointer authority or admission gain.

The [October 14 key-span check/CSV](../archive/experiments/sc-static-calls/KEY-SPAN-DOMAINS-20261014.md)
finds erased non-key addresses placing two SRCU callbacks into every static
key's candidate set. Reuse all complete storage domains and parent views
before assigning a write to key function cells. A generic data-span shortcut
is insufficient here: Linux declares those cells as `void *`. Exact domain
visits retain key overlaps, overruns and missing source identities. The
100-producer paired query removes 748 false edges, with all sets still open
and operands/attributes unchanged; five new and 86 existing host controls pass.
Raw: `results/sc-key-span-domains-20261014/`. No KVM or admission follows.


The same [promoted-field composition/CSVs](../experiments/p-asm-files/promoted-fields-20261017/analysis.md) finds reassociated rq GEPs addressing cfs_rq fields directly from their parent. Match the exact complete embedded source subobject and fixed displacement for every real caller;unknown layouts,unions,overlap,volatile/atomic observations and conflicting callers still refuse. This recovers representation only,never trust,lifetime or write authority.31 controls and24,576 complete KVM userspace C return/store pairs pass,including aliased/NULL values and embedded callers. One negative initially changed no metadata,and a reorder changed only the first caller;the assertions catch both,with final mutations and every caller retained in raw.
