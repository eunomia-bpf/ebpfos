# An LLVM record spelling identified the wrong source field

## What happened

The [list/tree writer prototype](../../experiments/proto/list-tree-writer-phases/README.md)
tried a diagnostic fallback from LLVM's GEP record name and byte layout to BTF.
Canonical `__vector_schedule_cleanup` instruction 43 spells its destination
`struct.list_head`, element one. Source scope `hlist_add_head`, Linux list.h
line 1075, instead writes `hlist_node.pprev`. The lazy inspection also reports
that LLVM's `struct.hlist_node` is absent and `struct.list_head` is `{ptr, ptr}`.
[One-row counterexample](../../experiments/proto/list-tree-writer-phases/layout-counterexample.csv),
raw `results/proto-list-tree-writer-phases-20261010/layout-counterexample.gz`.

## Root cause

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

## Decision and rule location

The prototype retains 2,294 layout-only candidates separately and excludes
them from its BTF-identified field facts. It introduces no product rule,
annotation or read promotion. [Design](../design.md#verification) and
[memory model](../idioms/memory-model.md) own exact source write authority.
The [analysis and CSVs](../../experiments/proto/list-tree-writer-phases/analysis.md)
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
