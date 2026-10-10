# A specialized static call retained its source pointer prototype in BTF

The BTF debug prototype alone did not describe the physical argument list of
this optimized private call.

## What happened

In the [one-visit pointer prototype](../../experiments/proto/bpf-record-pointer-nonnull/README.md),
LLVM 18.1.3 specialized `static_record` for the caller's constant record-zero
address. Optimized IR has `static_record()` with zero physical parameters,
and BPF reads that record through its own global-data relocation. The emitted
BTF still has one pointer parameter to const/volatile 24-byte `Input`.
[Signature CSV](../../experiments/proto/bpf-record-pointer-nonnull/optimized-signature.csv)
retains both descriptions, and code/BTF extracts sit beside the analysis.
Canonical stock Linux 7.1.8 #10 in one-vCPU KVM admitted the static program at
3,936 processed instructions; its 32 bounded execution cases match the oracle.
Raw: `results/proto-bpf-record-pointer-nonnull-20261010/`, compressed.

## Cause and limits

The source/debug signature survived constant-argument specialization of the
private IR function. The caller has 13 slots and callee 29, versus 15/28 in
both global pointer forms. Consequently static admission cannot isolate the
same physical pointer interface merely because BTF names the same pointee.
This fixture performs no BTF correction or global promotion of the static body.
No failure caused by this retained prototype is claimed.

## Notice it early and rule location

Inspect optimized definitions, call operands, executable relocations and BTF
separately before claiming equivalent callable interfaces. Constant-input
specialization can change the interface and move address calculation, even
with noinline source attributes. Source equality and compiler/linker type
obligations remain in [design](../design.md) and [AGENTS.md](../../AGENTS.md).
Related: [constant scalar specialization](px2-global-loop-caller-bounds.md),
[unused pointers still impose global checks](unused-pointer-prototype-checks.md),
[physical void results](physical-void-result-btf.md).
