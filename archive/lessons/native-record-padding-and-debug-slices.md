# Native record payload and allocation sizes differ

A source record's byte extent is not necessarily the allocation size of its
native register return coercion.

## What happened

On 2026-10-10, [2f4a6c4d](https://github.com/eunomia-bpf/ebpfos/commit/2f4a6c4d94ccb9ac95eb5d0cc478c9c3b55b5d21)
published the [fragment analysis and CSV](../../experiments/v-verifier/INTEGER-RECORD-FRAGMENTS-20261010.md), which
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

## Root cause

The source description ends at the last payload byte, while the native LLVM
aggregate includes trailing allocation padding. Register fragments also retain
their full physical widths after source fields become SSA or debug slices.
Inference: equating these different extents rejects a complete integer ABI
description; accepting any smaller description would conceal missing payload.
The preceding report retains both original failure and repaired controls.

## Options and trade-offs

The compiler preserves physical words and the logical source type separately.
Only exact trailing allocation padding is allowed; arbitrary undersized
source descriptions cannot establish a return layout. Complete fragment
coverage establishes which existing register bits belong to the source
record. Repacking fields by name could change union, padding or signed byte
values. Pointer payloads would need the held memory model. The private result
storage follows [the ABI idiom](../history/idioms/unions-bitfields.md); these integer
rules do not add a kernel memory contract.

Keeping the exact-allocation restriction is simpler and conservative but leaves
the two observed Linux returns unsupported. Exact payload-end recognition costs
layout and fragment analysis while preserving the allocated private slot. Blind
repacking could reduce storage but changes native field/union observations.
Pointer-bearing extensions require a separate safety argument. More accepted
ABI shapes do not predict runtime speed or whole-image verifier gains; P2–P4
in [design](../../docs/design.md) require generic faithful lowering and actual admission.

## Decision and rule location

The C++ integer-result lowering retains physical allocation and complete logical
link types; [unions/bitfields](../history/idioms/unions-bitfields.md) states the exact
padding and fragment rule. The containing WK admission comparison remains
pending in the cited report. No source-object write authority follows.

## Notice it early

The [scoped core follow-up/CSV](../../experiments/v-verifier/INTEGER-ABI-CORE-20261010.md)
also checks the reader, rather than only the lowering plugin. The frozen
reader omitted `inode_set_ctime_current`'s ordinary aggregate-result
declaration in `bpf_get_inode`; the current reader retains it, so both
endpoints lower to the same sixteen-byte private result layout. Four affected
original bodies change from reproduced aggregate-return emission failures to
BPF objects. This is compilation evidence for already pushed rules, with no
new admission or Linux execution; the containing WK comparison is pending.

Compare source extent, physical payload end and physical allocation size.
Inspect debug expressions as well as SSA values and declarations. Keep a
separate-unit link control and compare every record byte in KVM; emission
alone does not establish admission.

## Related lessons

[Complete debug descriptions](debug-fragment-whole-variable.md),
[integer record arguments](scalarized-integer-record-arguments.md),
[source versus physical signatures](signature-btf-records.md).


The October16 [native bitfield-result replay](../../experiments/p-asm-files/native-bitfield-results-20261016/analysis.md) finds a complete scalar return register rejected solely because its source record contains integer bitfields. Keeping that whole register requires no field reconstruction: check bounded, disjoint integer spans and their underlying widths; preserve padding in the original instructions and retain annotation/pointer exclusions. The complete6,795-body boundary pass exports one eligible body, advancing three actual calls. One KVM userspace family compares every defined signed/unsigned field and complete stores in32,768 pairs; it does not compare unspecified padding as a source value. Original instructions, all prior graphs and per-CPU layout remain unchanged.

On October30, SECTION found the same distinction in native argument frames: a packed record's object size does not include the padding of its final stack slot. The kernel ABI planner rounds each memory argument to native stack words. Ordinary verification still checks agreement between its BTF plan and compiler frame; trusted preparation uses the compiler's physical frame because BTF can omit calling convention and alignment information. Packed records and records following stacked arguments pass real JIT export and final native comparison. See [SECTION results](../../experiments/aot/section/results.csv).
