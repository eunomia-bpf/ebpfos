# Context conversion remains part of a compiled entry's ABI

The recorded failure or scope limit shows why context conversion remains part of a compiled entry's ABI.

## What happened

On 2026-10-10 the prototype/archive workstream recorded the following evidence. These are its reported observations; this lessons workstream did not rerun the experiment.

The syscall prototype's Clang BPF component read `__sk_buff.len`; the test
kernel's socket-filter verifier converted that access to `sk_buff.len`.
Its native syscall carrier therefore supplies a real `sk_buff`, not the BPF
source layout. It matched native results over 4,096 inputs; invalid context
and scalar-pointer reads were rejected. Local invocation added 9.790 ns in
this run, while shared-host noise reversed end-to-end syscall medians.

This demonstrates a small scalar entry only. It does not establish general
syscall task/register types or user-pointer authority. Context rules live in
`docs/design.md` P7/P8; the carrier lives only in the prototype.
Evidence: `archive/experiments/proto/archive/native-abi/syscall-component/README.md`,
`results/px3-syscall-20261010-07/` (compressed raw output and verifier logs).

## Root cause

The verifier rewrote source context accesses to the socket-filter runtime context layout.

## Options and trade-offs

A tiny existing context provides low-effort scalar execution, but is not a general syscall register/task/user-memory contract. Supplying the actual converted context preserves the tested semantics; general compiled entries need typed contexts and more proof work under P7/P8. No invented pointer trust is permitted; noisy timings are diagnostic only.

## Decision and rule location

The existing rule remains in [CONTRIBUTING.md](../../CONTRIBUTING.md) (honest evidence and prototype scope) and [design.md](../../docs/design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../../docs/implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Inspect verifier/JIT context conversion and construct the actual runtime object.

## Related lessons

[execution context](../../docs/dev/lessons/execution-context.md), [typed memory model](typed-memory-model.md).
