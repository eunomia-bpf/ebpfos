# Kernel module flags misaligned the separate userspace oracle

Extracting kernel LLVM IR into a userspace differential wrapper also carries module-wide ABI choices. The wrapper can crash before reaching the source function even when the extracted function is correct.

## What happened

On 2026-10-10 [84fbdb97](https://github.com/eunomia-bpf/ebpfos/commit/84fbdb97) retained a native oracle SIGSEGV before its first output: `override-stack-alignment=8` from kernel IR misaligned a libc call. The separate userspace preparation removes only that module flag, preserving source function instructions and layouts. The corrected four-vCPU KVM controls matched all 64 valid-object outputs. See [the typed-memory report](../../tests/typed-kernel-memory/README.md), [preparation source](../../tests/typed-kernel-memory/prepare.cpp) and failed/corrected logs in `results/u-typed-memory-20261010.tar.gz`.

## Root cause

The [October20 scalar overhead cohort](../experiments/eval/hook-free-scalars-20261020/analysis.md)
recurs in generated wrappers linked directly into selected kernel IR. Its
first native KVM boot faults at the timer's aligned `movaps`, before pricing.
The test-driver generator sets the separate userspace module boundary to16
bytes; source instructions stay unchanged. The failed boot and corrected
comparison remain in the cohort's CSV and compressed raw roots.

The kernel and userspace wrapper have different stack ABI requirements. A kernel-wide eight-byte override was applied to a wrapper using the sixteen-byte SysV call ABI.

The October 31 [native function-entry controls](../archive/experiments/verifier-call-boundary/analysis.md)
reproduce the same eight-versus-sixteen-byte distinction inside the x86 BPF
JIT. Rounding only the frame size repairs one caller path, but a kernel C or
BPF syscall entry can still arrive with only eight-byte alignment. The native
prologue now keeps the original incoming frame for stack arguments, saves its
separate local-frame register, and aligns the outgoing area itself. KVM checks
a native callee's actual frame alignment through native, component and callx
paths. The incoming ABI and source bodies receive no adapter or runtime check.

## Options and trade-offs

Keeping the kernel override preserves its original environment but makes this libc wrapper invalid. Removing it for the separate wrapper is small orchestration/compiler-API work; a kernel-native oracle could retain the original ABI with more harness effort. Neither choice authorizes changing product calling conventions. Correct wrapper alignment preserves the intended P4 comparison, changes no stock verifier semantics, and supplies no performance gain.

## Decision and rule location

The separate oracle preparation owns its host ABI adjustment. [Design P4](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) own faithful source comparison and honest failed setup.

## Notice it early

Inspect target triples, data layout, module flags and function attributes when extracting a body. If the first libc call faults before any source result, diagnose the wrapper ABI before the lowering.

## Related lessons

[btf layout versus call alignment](btf-layout-versus-call-alignment.md), [workload oracle boundaries](workload-oracle-boundaries.md), [measurement identity drift](measurement-identity-drift.md).
