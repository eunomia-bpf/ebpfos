# A valid user mapping still failed a nofault read

User-address validity does not imply success without resolving a page fault. Choosing nofault access for a valid mapping can change the source’s result and execution-context requirement.

## What happened

On 2026-10-10 [910a0618](https://github.com/eunomia-bpf/ebpfos/commit/910a0618) reset anonymous pages with MADV_DONTNEED and checked mincore in four-vCPU repository-test KVM. Native copy_from_user and a compiled sleepable helper returned zero successfully and made the page resident; native/BPF nofault reads returned EFAULT and left it nonresident. Both helper components admitted as sleepable SYSCALL programs. Direct dereference of their scalar address rejected; faulting helper use in raw tracepoint rejected as non-sleepable. Evidence: [the report](../../experiments/proto/archive/native-abi/syscall-user-memory/analysis.md), `results/px3-syscall-user-memory-20261010-03/`. The native carrier used the kernel’s bounded sleepable entry wrapper; it supplies no actual task-register typing or compiled syscall-entry result.

## Root cause

Nofault operations do not service the missing page, while faulting access can sleep to resolve it. Helper acceptance of address bits as ARG_ANYTHING does not turn them into directly dereferenceable kernel pointers.

## Options and trade-offs

Nofault access avoids resolving faults and can suit source operations with that contract, but is not a faithful replacement for general faulting Linux copies. Sleepable access preserves this valid-page result at context/scheduling cost and still has the separate partial-prefix mismatch. Compiling the actual copy and entry context costs more work but fits P3/P4/P7. Neither helper route grants pointer authority, changes stock rules or demonstrates kernel-wide performance.

## Decision and rule location

[Design P4/P7](../../docs/design.md) and [user-copy idiom](../history/idioms/user-copies.md) own faithful access/context semantics. The native carrier remains diagnostic.

## Notice it early

Test untouched-but-mapped pages separately from resident and invalid pages. Record residency and helper context; check direct dereference independently from helper acceptance.

## Related lessons

[user copy partial prefix](user-copy-partial-prefix.md), [execution context](../../docs/dev/lessons/execution-context.md), [pointer roundtrip origin](pointer-roundtrip-origin.md).
