# SA_RESTART did not restart this handled futex interruption

A generic restart flag does not determine every Linux syscall's handled-signal behavior. Silently retrying an operation that should return EINTR changes observable semantics even if its address and deadline are preserved.

## What happened

In the 2026-10-10 [bf6c82f2 control](https://github.com/eunomia-bpf/ebpfos/commit/bf6c82f2), handled `SIGUSR1` with `SA_RESTART` returned `EINTR` in all 24 handled shared-futex cases. The eight without explicit retry finished at 80.30–80.46 ms and left no waiter. Explicit new-address/original-deadline retries continued to timeout near 200 ms, preserving those two fields but changing the handled-only API outcome. Evidence: [report](../../experiments/proto/archive/process-versions/futex-signal-restart/README.md), `results/px1-futex-signal-restart-20261010a/console.log.gz`, and its x86 signal-source analysis. All 64 reference/candidate children were reaped; this native process test admitted no eBPF function.

## Root cause

The tested timed futex interruption uses `ERESTART_RESTARTBLOCK`. With a delivered handler, x86 signal handling converts that path to `EINTR`; it does not use the same `SA_RESTART` decision as `ERESTARTSYS`. Stop/continue without that delivered handler follows a different observed restart path.

## Options and trade-offs

Propagating the native handled interruption preserves the tested API outcome. Explicit retry can be an application policy, with deadline and address handling effort, but cannot be hidden as transparent kernel equivalence. A compiled restart point must preserve the applicable syscall/signal contract and prior effects; ignoring the distinction is cheaper and wrong. These choices fit [Design P4/P7 and Safety](../design.md), without changing stock verification. This control isolates neither per-call switching overhead nor arbitrary signal sequences.

## Decision and rule location

[Design P4 and Safety](../design.md) owns source-visible interruption and restart behavior. No general retry or suppression rule is adopted; private/PI waits, repeated signals and compiled code retirement remain open.

## Notice it early

Test stop/continue and a delivered handler separately. Observe actual errno and restart syscall path before applying generic retry policy, then compare the untouched native outcome rather than only eventual completion.

## Related lessons

[Restarted futex key](px1-futex-restart-address-deadline.md), [relative timeout replay](futex-relative-timeout-replay.md), [entry restart effects](px1-entry-restart-partial-effects.md), [execution context](execution-context.md).
