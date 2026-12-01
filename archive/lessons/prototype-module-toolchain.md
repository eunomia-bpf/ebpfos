# Private ioctl numbers must not collide with VFS commands

The recorded failure or scope limit shows why private ioctl numbers must not collide with VFS commands.

## What happened

On 2026-10-10 the prototype/archive workstream recorded the following evidence. These are its reported observations; this lessons workstream did not rerun the experiment.

On 2026-10-10, literal ioctl command 2 collided with Linux FIGETBSZ before reaching the module and returned EFAULT for the scalar request. Private _IO(0xf5, ...) commands reached the test handler. Evidence: `results/px3-syscall-20261010-01/`, `-02/`, `-04/`, corrected KVM `-07/`; [syscall prototype](../experiments/proto/archive/native-abi/syscall-component/README.md). The same setup also hit module-toolchain and license-symbol failures, now recorded separately in the related lessons. The earlier combined note remains in Git history.

## Root cause

The literal ioctl command collided with a common VFS ioctl handled before the private module.

## Options and trade-offs

Literal small numbers are convenient but can select existing Linux behavior. A private _IO command costs little setup work and reaches the intended handler without changing Linux or the stock verifier. Module ABI and timing still need matching-toolchain controls; this is prototype setup rather than product lowering.

## Decision and rule location

The existing rule remains in [CONTRIBUTING.md](../../CONTRIBUTING.md) (honest evidence and prototype scope) and [design.md](../../docs/design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../../docs/implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Inspect the actual ioctl return and dispatch path before interpreting it as component output.

## Related lessons

[px1 module compiler](px1-module-compiler.md), [px2 bpf license symbol](px2-bpf-license-symbol.md), [syscall prototype context](syscall-prototype-context.md).

The [entry-slot family/CSVs](../archive/experiments/sc-static-calls/NATIVE-ENTRY-SLOTS-20261017.md) repeats this on October 17: literal command 2 returns success through FIGETBSZ and leaves the diagnostic result untouched. The separate native boot stops after 2 comparisons, with 1 mismatch. Private `_IOWR(0xe7,n,unsigned long long[6])` commands reach the intended handler; the final native boot completes 9,216 matching results. Raw `results/sc-slot-consumer-20261017/native/` retains the failure; the preparation extract distinguishes it from entry publication.

The October 24 [object-revocation run/CSV](../archive/experiments/rt-linking/object-revocation-20261024/analysis.md) repeats the same literal-command-2 collision: FIGETBSZ consumes the request, the worker never enters, and the ready handshake fails. One shared `tests/object-views/commands.h` now defines private `_IO('R', n)` commands for the module and both clients. The corrected KVM run reaches the queued callback, revokes future dispatch after an explicit trial failure, retains its code through the final file reference, and then observes its program ID disappear. Raw `results/rt-object-revoke-20261024-01/check/` retains the failure and `-02/check/` the corrected run; no verifier change repairs this dispatch error.
