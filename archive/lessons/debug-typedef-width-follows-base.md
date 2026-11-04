# A debug typedef's width comes from its underlying type

Clang 18 debug metadata can omit a typedef's own size while its underlying
integer has a complete width. Comparing a record member's size directly
with that alias node therefore rejects a valid integer field.

## What happened

On 2026-10-10, [05f8da2a](https://github.com/eunomia-bpf/ebpfos/commit/05f8da2aa3f0adf9cc0283e2976ae81742e8e004) published the failed host preparation and permitted alias-resolution repair.

The [integer-field control/CSV](../../experiments/v-verifier/INTEGER-FIELD-OBSERVATIONS-20261010.md)
retains the failed `record_bits` preparation and metadata in
`results/v-integer-observations-20261010.tar.gz: host-typedef-failure/`.
The member occupies 64 bits; its `word` alias has no explicit size. Resolving
allowed typedef/volatile/restrict wrappers before the width comparison fixes
that diagnostic. Const and annotated wrappers remain excluded; size alone
does not authorize a pointer field, padding, partial field or union view.

The final host checks retain six positive profiles, 15 exclusions and 480
matching field/effect observations, including unchanged pointer bits and
one producer evaluation. Separate native/eBPF KVM executions match 4,096
cases. These scopes validate the representation rule, not a whole-image
admission count. [Compiler helper](../../tools/componentizer/idioms/integer_field_observations.h)
uses the underlying type for width and still checks the complete source
field graph. Stripping every qualifier would erase real source contracts;
keeping the alias's missing size would reject ordinary Linux typedefs.

## Root cause

The check compared a complete member width with an alias node that does not independently specify its size. The underlying integer carries that fact; source qualifiers and annotations remain separate contracts. The retained metadata explains the concrete refusal, without implying an actual stock rejection of a correctly classified field. [Diagnostic and final data](../../experiments/v-verifier/INTEGER-FIELD-OBSERVATIONS-20261010.md).

## Options and trade-offs

Resolving only supported typedef/volatile/restrict wrappers costs a bounded metadata walk and preserves the underlying width. Rejecting every size-less alias is conservative but loses ordinary Linux fields. Stripping all wrappers is cheaper than checking contracts but would erase const/annotation exclusions; trusting matching byte widths alone could accept padding, pointers, bitfields or overlapping unions. Exact member traversal preserves Linux bits and destination obligations under [Design P2/P3/P4](../../docs/design.md). The selected rule changes no stock semantics and supplies no measured runtime cost or containing WK gain.

## Decision and rule location

[integerObservationWidth and integerObservationField](../../tools/componentizer/idioms/integer_field_observations.h) own alias-width and exact-field checks. The [tagged-pointer idiom](../history/idioms/tagged-pointers.md) owns numeric argument transport; alias recovery grants no pointer capability or write authority.

## Notice it early

Inspect both the member's width and its referenced base graph. Include ordinary typedefs and nested arrays, then pair them with const, annotations, partial fields and pointer overlays. Recheck extracted bodies rather than relying on a previously prepared numeric descriptor.

## Related lessons

[Integer-field value transport](integer-field-address-bits-versus-pointer-authority.md), [DWARF references](dwarf-child-tree-omitted-referenced-types.md), [debug fragments](debug-fragment-whole-variable.md), [mixed-plugin helpers](mixed-plugin-inline-helper-interposition.md).
