# Whole-image field-write build output

```sh
sh tools/componentizer/idioms/build-field-write-table.sh \
  .build/u-field-write-table/field-write-table .build/u-clean-libbpf/libbpf.a
.build/u-field-write-table/field-write-table \
  --input /workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc \
  --btf /workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf \
  --table .build/u-field-write-table/fields.tsv --report writes.tsv
```

The C++ tool reads the entire module once. `fields.tsv` groups exact
`btf_id, offset, size` triples by source function for the existing
`bpf_program__set_ebpfos_field_accesses` interface. Set `reserved=0` and
`BPF_F_EBPFOS_COMPONENT` in the consuming loader. IDs belong to the supplied
BTF; use the BTF of the loading image, without deduplicating/renumbering it.
The existing L1 hook delegates type, size and bounds checks to the stock walker.
Its permissions are per program, however: merging declarations of linked
functions would grant each member another member's write authority. Keep the
per-function output separate; this interface cannot enforce the design's
per-function authority for a linked program. WK does not consume this output
yet. Plain stock global-function pointer arguments are nullable memory pointers;
field declarations cannot make them trusted BTF pointers or remove nullability.

Direct argument fields and exact loaded pointer-field chains are supported.
No pointer trust, nullability, ownership or lifetime is invented. Pointer
representations, unions, bitfields, padding, dynamic offsets, erased addresses
and missing/changed prototypes remain unresolved. Partial scalar accesses
retain precisely the source access width; the stock checker decides whether
that width/alignment is legal. Global writes are reported separately with
exact LLVM/BTF allocation layouts; they grant no typed-pointer permission.
All source instructions, volatility and atomic ordering remain unchanged.

`writes.tsv` includes every scalar/atomic store and memory intrinsic, including
unresolved sites. Run after instruction lifting/memory lowering to include
stores those rules expose. This output alone proves no admission; WK must
consume it and report the before/after whole-image count and representative
KVM differential result.

## Pointer authority and all-writer candidates

Add `--pointer-table pointers.tsv --nullability facts.tsv` to analyze original
pointer writes across the same complete input module. Pointer authority stays
grouped by source function and includes the stored value's proof obligation.
Both normal and atomic writers are included. Initializers (including implicit
aggregate zero), partial writes, unknown aliases, bulk operations and unresolved
assembly/external writers affect the nullability candidates. A poison integer
address is not a non-null pointee proof.

`candidate_nonnull` is source evidence only. `effective_nullable` remains true
until L1 has checked every reached writer and construction/publication state;
this output cannot promote read types or serve as a per-program non-null
promise. Missing fields default nullable. Run on the whole image after lifting
to expose assembly writes; the original-image analysis reports its unresolved
writers honestly. [Control and whole-image analysis](../../../experiments/u-imports/pointer-field-facts-20261010.md).
