# A source integer record was already one machine argument

A small source struct, union or bitfield record can already be represented by one LLVM integer argument. Rejecting it because its debug type is a record prevents exact scalar transport; treating it as an unrelated integer loses the source layout used for linking. The compiler needs both the existing bits and their logical description. [Recorded pgprot_t blocker and control](../../experiments/v-verifier/ALLOCATION-ABI-20261010.md).

## What happened

On 2026-10-10 [ab5f03a2](https://github.com/eunomia-bpf/ebpfos/commit/ab5f03a211d4eda79aafee452e81ccf7b6faa658) extended scalar-source width recovery to complete integer-only records of at most 64 bits, with exact source/physical width agreement. It retains the original logical prototype on definitions and extracted declarations, carries the existing value through the scalar buffer, and rejects incompatible bitfield layouts. Pointer/float, incomplete, annotated and multiword record payloads remain outside this rule. [Actual C++ width/type analysis](https://github.com/eunomia-bpf/ebpfos/blob/ab5f03a211d4eda79aafee452e81ccf7b6faa658/tools/componentizer/idioms/scalar_source_bits.h), [idiom design](../history/idioms/unions-bitfields.md).

The [analysis and CSV](../../experiments/v-verifier/ALLOCATION-ABI-20261010.md) report 1,105 host record/value/effect comparisons, extracted-type and incompatible-bitfield controls, unchanged native lowering and repeated-pass checks. Three generic named bodies independently verify; 4,096 separate native/eBPF KVM pairs match six output words and 810 distinct returns. LLVM 18.1.3/BPF v3, canonical native Linux and test-run image #108 are identified in the extract. Real vmalloc callers still fail assembly/backend checks; no new Linux-function admission is claimed. Raw `results/v-allocation-abi-20261010.tar.gz` retains failed `generic/` and revised `generic-published/` controls.

## Root cause

The width recovery understood basic integers/enums but not source records already coerced to integers by Clang. The physical width alone also did not encode field layout or logical call compatibility. This is a transport/type-description gap, not permission to guess a union's active pointer alternative. [Previous and new width analysis](https://github.com/eunomia-bpf/ebpfos/commit/ab5f03a211d4eda79aafee452e81ccf7b6faa658).

## Options and trade-offs

Rejecting every record reduces analysis effort and blocks valid source calls. Using physical integer width alone is easy but can link incompatible record layouts. Carrying exact preexisting bits, including padding, while retaining logical fields preserves this source subset at recursive type/extraction effort and ordinary buffer-load cost. Field-by-field repacking would need more layout, endian and effect arguments and is unnecessary for an already scalarized value. Extending the rule to pointer unions would require separate provenance, discriminator and lifetime proofs. No extra stock pointer authority is created, and no universal performance gain follows. [Design Compilation/Types/P4](../../docs/design.md), [supported subset](../history/idioms/unions-bitfields.md).

## Decision and rule location

`scalarSourceWidth` and `sourceScalarRecordABI` own eligibility and retained logical signatures; [union/bitfield idiom](../history/idioms/unions-bitfields.md) owns the transport argument. [Design](../../docs/design.md) still requires exact Linux layouts and typed component linking. The integer-record subset is implemented; heap behavior, pointer reads and whole-image gains remain outside the control. [Current evidence](../../experiments/v-verifier/ALLOCATION-ABI-20261010.md).

## Notice it early

The [split-record control/CSV](../../experiments/v-verifier/FRAGMENT-ABI-20261010.md)
found an ordinary unused formal between anchored source inputs: its debug
value was poison, so requiring every formal to reference an LLVM argument
blocked the whole projection. A complete source-ordered projection can recover
that slot when it has no executable uses and its original type matches.
Extraction must retain both the logical signature and projected declaration;
otherwise separately compiled copies fail source-type linking. Direct BPF
Clang used an aggregate register array in this control, while the kernel's
x86 frontend used separate pointer/scalar arguments. Test the actual input ABI;
the failed direct-BPF run and successful native-ABI KVM run are retained.

The subsequent [whole-register BTF control/CSV](../../experiments/v-verifier/REGISTER-RECORDS-20261010.md)
also describes whole-word BTF scalars with retained logical linking records.
The distinct [shortcut annotation defect](record-shortcut-lost-annotation-exclusions.md)
has its own evidence and alternatives. Sharing record eligibility requires retaining the existing
malformed-offset controls: padding is legal, but ordinary field overlap,
out-of-word fields and inconsistent member widths are not. The control keeps
logical bitfield layouts for linking and demonstrates byte-identical
executable sections and 4,096 separate KVM comparisons. An aligned eight-byte
record may still have only an `i8` physical argument; exact whole-word width
agreement leaves that case unchanged. The frozen WK extractor predates logical
record preservation; reusing the published record-aware extractor repairs the
diagnostic link. Shared mutable control state must have one definition, with
the other extracted units importing it explicitly.

Compare the source debug type, physical argument type, packet bytes and extracted callee signature together. Vary padding and bitfield layouts, then test an equal-width incompatible record and a pointer/float payload. Count host transport checks, generic independent admissions and real Linux outcomes separately. [Recorded positive and exclusion controls](../../experiments/v-verifier/ALLOCATION-ABI-20261010.csv).

## Related lessons

[BPF call ABI](bpf-call-abi.md), [debug type recovery](debug-type-recovery.md), [source-width index transport](truncated-index-check-copy.md), [union source views](union-embedding-type-walk.md).
