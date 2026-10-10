# A debug typedef's width comes from its underlying type

Clang 18 debug metadata can omit a typedef's own size while its underlying
integer has a complete width. Comparing a record member's size directly
with that alias node therefore rejects a valid integer field.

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
