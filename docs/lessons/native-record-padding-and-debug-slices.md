# Native record payload and allocation sizes differ

A source record's byte extent is not necessarily the allocation size of its
native register return coercion.

## What happened

The [fragment analysis and CSV](../../experiments/v-verifier/INTEGER-RECORD-FRAGMENTS-20261010.md)
retain WK `132432`'s real `arg_merge_offsets` and `__arg_track_join` inputs.
Both return `{i64,i16}`: ten payload bytes in a sixteen-byte allocated LLVM
aggregate. Their ten-byte source record contains a numeric union and two
byte fields. The earlier exact-allocation comparison left both aggregate
returns unsupported. Accepting the exact payload end, while retaining the
full private slot, emits both functions. Stock still rejects the first on
loop analysis; the second requires its actual callee linked. This is not
whole-image admission evidence.

Register parameter recovery also had to recognize actual entry copies and
complete SSA shift/truncate slices. The scalar-selection differential control
then exposed equivalent slices folded into `DW_OP_LLVM_convert` and
`DW_OP_shr` expressions. Its first form failed emission; exact unsigned
shift/truncate expression recovery completes it. Unsupported expressions
remain excluded. The final control has six independently accepted globals
in canonical stock KVM and 4,096 separately run native/eBPF pairs with zero
differences. Host controls reject changed extents, gaps, widths and encodings,
plus altered real entry stores and shifts. All failures and final output are
retained in `results/v-record-fragments-20261010.tar.gz`.

## Decision and trade-offs

The compiler preserves physical words and the logical source type separately.
Only exact trailing allocation padding is allowed; arbitrary undersized
source descriptions cannot establish a return layout. Complete fragment
coverage establishes which existing register bits belong to the source
record. Repacking fields by name could change union, padding or signed byte
values. Pointer payloads would need the held memory model. The private result
storage follows [the ABI idiom](../idioms/unions-bitfields.md); these integer
rules do not add a kernel memory contract.

## Notice it early

Compare source extent, physical payload end and physical allocation size.
Inspect debug expressions as well as SSA values and declarations. Keep a
separate-unit link control and compare every record byte in KVM; emission
alone does not establish admission.
