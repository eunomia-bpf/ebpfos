# Cold CPU entry was invoked on CPUs already online

A cold boot routine’s calling arguments and lifecycle assumptions cannot be replaced with zero defaults or replayed onto an already initialized CPU.

## What happened

On 2026-09-21 [commit dae6397c](https://github.com/eunomia-bpf/ebpfos/commit/dae6397c) found cpu_startup_entry receiving an all-zero invocation: cpuhp_online_idle returned early instead of reaching the intended idle operation. The fix bound CPUHP_AP_ONLINE_IDLE from matching DWARF. [commit 76c266a6](https://github.com/eunomia-bpf/ebpfos/commit/76c266a6) then kept already-online CPUs out of cold CPUHP reentry. The first commit explicitly distinguishes stale images that failed earlier during initializer extraction. This sequence is historical bootstrap evidence, not a complete takeover.

## Root cause

The executor supplied neither the real source entry argument nor the source routine’s cold-versus-online lifecycle (the latter is inferred from the reentry fix).

## Options and trade-offs

Zero defaults simplify an executor but choose a different Linux branch. Replaying cold initialization can duplicate state transitions. A phase-correct compiled boot path preserves actual arguments and online state at greater bootstrap effort; retaining native bring-up is a diagnostic donor dependency. Stock admission and performance must be measured separately.

## Decision and rule location

[Design Bootstrap/P8](../design.md) owns a one-time handoff and compiled runtime dependencies; [AGENTS.md](../../AGENTS.md) excludes the old executor. Complete boot remains open.

## Notice it early

At each entry record the actual arguments, CPU online state and initialization phase. Distinguish an early return from reaching the hardware operation.
