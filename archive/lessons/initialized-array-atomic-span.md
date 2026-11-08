# An integer union appeared as an initialized byte array

A compiler rule that recognizes only explicit 32/64-bit integer cells can miss an equally initialized scalar span represented by LLVM as a small-integer array. Extending the representation rule requires actual layout and initialization evidence, not a guess that adjacent bytes are usable.

## What happened

On 2026-10-10 [77b3d16a](https://github.com/eunomia-bpf/ebpfos/commit/77b3d16a) found `boot_cpu_data`'s capability union represented as `{ i64, [88 x i8] }`. The MC locked-byte update rule now recognizes initialized, padding-free byte/short arrays as containing scalar spans, retaining alignment, neighboring bits and byte SF/ZF. Undefined/poison elements and unsupported spans remain excluded.

The scoped replay compiled 21 of 23 previously failed units. Three original bodies independently admitted: `native_calibrate_tsc` (80 instructions), `rfds_apply_mitigation` (19) and `tsa_apply_mitigation` (41). Eighteen loads stopped at unresolved callees; two units still needed a pointer span. A sequential array-family differential matched 1,024 separate native/eBPF KVM pairs, including all bytes, surrounding guards and SF/ZF. Seven host controls passed. Evidence: [P batch](../../experiments/p-asm-files/BATCH.md), `results/p-bitword-20261010.tar.gz`. WK full-image attribution remained pending; the differential is not a concurrency proof.

## Root cause

The old matcher associated initialized scalar storage with an explicit integer cell type. LLVM's union representation instead used a byte array, hiding the same relevant initialized span from that matcher.

## Options and trade-offs

Keeping the narrow type test is conservative but misses supported representations. Accepting every aggregate would invent padding or undefined neighboring bytes. Recognizing exact initialized small-integer arrays costs generic layout analysis and allows the tested word-based lowering without source storage relocation. Alignment, complete initialization, source effects and concurrency semantics remain obligations. Word operations can change contention and proof cost; no performance gain or general memory-model proof was measured. This fits [Design MC lifting and P2/P3/P4](../../docs/design.md), with unchanged stock limits.

## Decision and rule location

`plan/mc_narrow_locked_bits.h` recognizes the supported array span. [Design Compilation/P4](../../docs/design.md) owns faithful instruction and source-memory semantics. Unresolved pointer spans and complete callee closures remain open.

## Notice it early

Inspect actual LLVM aggregate types and DataLayout offsets for unions. Test array tails, misalignment, undef/poison elements, neighboring bytes and flags; distinguish scoped codegen, own-body admission and full closure.

## Related lessons

[Machine flags and atomicity](machine-flags-and-atomicity.md), [source load alignment](source-load-width-and-alignment.md), [padding-control DataLayout](padding-control-target-layout.md), [typed memory model](typed-memory-model.md).

## Whole-aggregate storage recurrence, 2026-10-11

The same `{i64, [88 x i8]}` capability union inside canonical `cpu_info`
passed complete source debug layout matching but failed whole-object
`matchesStorage`: the union rule required one full-sized alternative. The
[focused storage rule and CSV](../archive/experiments/u-imports/percpu-union-storage-20261011.md)
retain its exact 336-byte object/96-byte union, a real alternative at offset
zero and one contiguous byte tail. Every native alternative must recursively
be scalar storage; pointer-bearing padded alternatives still refuse. Two
scalar layouts and seven refusals pass; an existing exact pointer array stays
valid. This matcher describes storage, not pointer/nullability authority.
The canonical APIC body newly compiles but its KVM open stops at the missing
clock-event callee. The unchanged GS read family matches 3,072 separate-native
records; it does not execute the canonical union/APIC body. WK admission remains
pending. Raw: `results/u-percpu-union-storage-20261011/`.
