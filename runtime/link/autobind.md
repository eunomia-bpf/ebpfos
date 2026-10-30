# Automatic binding (L9, in progress)

The shared reader in `tools/componentizer/btf/binding_points.cpp` records BTF
function entries, callback fields and pointers to method-bearing records.
Contained arrays, unions, source-only shapes and surviving inline holders use
its existing traversal. Discovery supplies no verifier contract and does not
refuse compilation. Its arguments are `--btf IMAGE --source MODULE --out FILE`;
`--source` may be repeated for the configured inputs.

`btf_slots.h` resolves storage paths against the actual provider BTF for the
component loader and focused controls. The kernel operations-map path retains
programs through the same derived callback leaves. See the [storage PoC](../../experiments/v-linking/l9/storage/analysis.md)
and [discovery PoC](../../experiments/v-linking/l9/discovery/analysis.md).

The component loader keeps table-callable programs separate from native text
targets. Explicit `entry_bindings` lists are complete; methods absent from them
need no independent patchable entry. See the [table-entry PoC](../../experiments/v-linking/l9/table-entries/analysis.md).
The [source-image table PoC](../../experiments/v-linking/l9/image-tables/analysis.md)
connects these bindings to the existing image transaction with verified eBPF
callbacks and no owner handoff. The [automatic table-holder PoC](../../experiments/v-linking/l9/automatic-tables/analysis.md)
now derives initialized nested-table methods and their private storage holders
through the same compiler and image transaction. Dynamic bindings and complete
republishing of all holders remain unfinished. The [dynamic-holder PoC](../../experiments/v-linking/l9/dynamic-holders/analysis.md)
executes private callbacks installed by a holder's original stores in the
trusted tier. Detached source-module leases are separate from the conservatively
retained callback graph; complete object-based reclamation remains open.

The [native-entry binding PoC](../../experiments/v-linking/l9/native-bindings/analysis.md)
preserves every discovered native definition in the source-image transaction,
including renamed entries. Their shared callable loads once; target checks,
publication and rollback still cover the complete binding set.

The [renamed-table PoC](../../experiments/v-linking/l9/renamed-tables/analysis.md)
reuses source-storage recovery for initialized static table bindings. Their
native names survive module BTF encoding for relocatable ELF inputs; the
verified methods publish through the same per-view path without owner handoff.

The [callable-name PoC](../../experiments/v-linking/l9/callable-names/analysis.md)
keeps native callable identities independently of text entries. Renamed and
permuted callback names load through one shared provider-BTF resolver in the
image and component-version paths, with verified eBPF table methods.

The [callable-context PoC](../../experiments/v-linking/l9/callable-contexts/analysis.md)
keeps each table method's source identity when preparation rewrites native
names or supplies cached IDs. Real KVM checks actual attach prototypes;
matching return values alone did not detect the baseline context error.

The [field-prototype PoC](../../experiments/v-linking/l9/field-prototypes/analysis.md)
loads table callbacks from their actual field prototypes when native FUNC
records are absent. Both loaders retain the shared provider-BTF path resolver;
the kernel retains the shared callable contract and resolves the exact export
from the original callback address. A missing function record cannot discharge extra argument or context
requirements. Field prototypes cannot create
text trampolines. No instructions are added to ordinary calls.

The [union-context PoC](../../experiments/v-linking/l9/union-contexts/analysis.md)
preserves verified loading when incompatible union views precede a matching
field. Both loaders and source ABI planning reuse the kernel's existing
layout comparison. The preference selects a load context for an already
named function; it selects no export and refuses no function.

The [NULL-method PoC](../../experiments/v-linking/l9/null-methods/analysis.md)
binds empty callback fields using the exact source callable retained on each
load root. The same cold callable contract checks publication. Missing source
identity publishes nothing; populated fields still accept older objects.

The [active-preparation PoC](../../experiments/v-linking/l9/active-preparation/analysis.md)
prepares a fresh component while another view is selected. Cold table and
callback reads use the original kernel mapping, then restore the calling view
even on a failed copy. Ordinary method dispatch is unchanged.

The current [mapping experiment](../../experiments/v-linking/l9/mapping/analysis.md)
remains uncommitted in the kernel. Synchronous real-path selection, composition,
rollback and release pass KVM. The full acceptance arm fails deferred origin
inheritance. Its compiler-inserted callback protocol and tests have been set
aside outside the repository. Complete holder publication and L9 acceptance
remain open.
