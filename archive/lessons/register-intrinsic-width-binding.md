# Narrow and wide register intrinsics were labeled as a 64-bit move

A register name alone does not define an LLVM register intrinsic's width. Assigning a MOV64 encoding to i32 or i128 reads and writes misdescribes the operation before lowering.

## What happened

On 2026-10-05, 7f9356dc reproduced four incorrect mixed-width records. The C++ inventory began reading the actual result/value type and kept unsupported widths visible as register_width_requires_binding without an encoding or descriptor. Six host tests passed; all fourteen canonical outputs, including 4,615 all-i64 intrinsic sites, remained byte-identical. No fresh KVM or full canonical load ran and no root gained. Raw: results/q-kop-register-width-20261005/. [Whole width-binding record](https://github.com/eunomia-bpf/ebpfos/blob/7f9356dc/archive/experiments/p-planner/kop-opcodes/STATUS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/7f9356dc).

## Root cause

The report identifies a whole-register encoding assigned without checking LLVM value width. Inference: a reviewed register spelling was treated as a complete operation contract. [Whole width-binding record](https://github.com/eunomia-bpf/ebpfos/blob/7f9356dc/archive/experiments/p-planner/kop-opcodes/STATUS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/7f9356dc).

## Options and trade-offs

Reading actual value widths is small compiler effort and preserves source meaning. Supporting further widths requires explicit architectural/subregister semantics; truncating or extending without that contract is unsound. Leaving unsupported forms unresolved reduces coverage while keeping stock load claims honest. This fits today's generic operand-aware MC lifting and exact KOperations, with no measured runtime cost change. [Whole width-binding record](https://github.com/eunomia-bpf/ebpfos/blob/7f9356dc/archive/experiments/p-planner/kop-opcodes/STATUS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/7f9356dc).

## Decision and rule location

Only the reviewed i64 ABI received that encoding; other widths remained unbound. [Design Compilation and KOperations](../../docs/design.md) owns exact widths, and [register-intrinsic metadata](register-intrinsic-metadata.md) records the separate metadata-shape crash. Broader width support remains **open**. [Whole width-binding record](https://github.com/eunomia-bpf/ebpfos/blob/7f9356dc/archive/experiments/p-planner/kop-opcodes/STATUS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/7f9356dc).

## Notice it early

Use mixed i32/i64/i128 read and write intrinsic fixtures. Inspect actual LLVM result/value types and retain unresolved records instead of assigning a plausible whole-register opcode. [Whole width-binding record](https://github.com/eunomia-bpf/ebpfos/blob/7f9356dc/archive/experiments/p-planner/kop-opcodes/STATUS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/7f9356dc).

## Signed status through a wide shift, 2026-10-13

The [BusyBox native caller status conversion/CSV](../../experiments/p-asm-files/native-status-shifts-20261013.md)
finds that LLVM represents `(long)(int)status` in original `do_arch_prctl_64`
as an i64 PHI followed by `shl 32; ashr exact 32`. Its checked register macro
only defines the low 32 status bits. The existing truncation/masking observer
refused this equivalent representation. A fixed left shift discarding every
bit above bit 31 makes later observations independent of those upper bits;
`nuw`/`nsw`, status-as-count, smaller shifts and out-of-width shifts still refuse.
All 39 write and 14 read controls pass in each expected baseline/candidate arm.
Two original user-store calls now use checked native prototypes; CPU storage
and preemption call ABI remain. This host/compiler check runs no source body,
KVM guest or native-entry differential. Raw:
`results/p-native-segment-callers-20261013/`.
