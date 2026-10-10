# Pointer-return functions could not be BTF-global

A function that returns a pointer cannot simply be promoted to a BTF-global unit in the recorded stock verification path. Its safety facts may have to come from its caller.

## What happened

The original index cites the first `memcpy_orig` and `memset_orig` loads. The [assembly batch archive](../history/2026-10-08-assembly-batch-before-short-report.md) and [WK history](../history/2026-10-10-wk-whole-kernel-rounds.md) distinguish global checks from static caller-context helpers; [BPF ABI history](../history/2026-10-10-v-verifier-rounds.md) records pointer-result barriers. These are historical verifier facts, not execution by this documentation lane.

The 2026-10-10 [scalar-record ABI control](../../experiments/v-verifier/ALLOCATION-ABI-20261010.md)
exposed a separate static-helper limitation. At a source-valid caller's stack
packet, stock checking followed the compiler-generated null-packet exit,
which returns zero, then rejected the caller's result dereference with
`R0 invalid mem access 'scalar'`. Zero eBPF cases executed. The revised control
observes return nullness through a compiled export and argument effects;
4,096 pairs match, but heap behavior and pointer reads are unproved. Both
controls remain under `results/v-allocation-abi-20261010/` (`generic/` and
`generic-published/`); this step adds no pointer contract or verifier rule.

## Root cause

Inference: making every function external was treated as enough for independent verification, while pointer-return contracts require context the global rule does not accept.

## Options and trade-offs

Keeping the function static preserves caller-derived pointer provenance but couples admission to callers and can duplicate checks. Inlining removes that boundary with code-size cost. A generic offset/result ABI may preserve values for a closed source protocol, but must prove origin and lifetime rather than converting arbitrary scalars into pointers. It adds compiler effort and possible loads; stock acceptance and native differential behavior remain required by P3/P4.

## Decision and rule location

[Design Loading and linking](../design.md) uses global members where independently verifiable and static members otherwise. [WK protocol](../history/2026-10-10-wk-whole-kernel-rounds.md) excludes static checks from claimed global admission.

## Notice it early

Inspect return kinds before selecting global linkage. Keep caller-context evidence separate from named independent checks.

## Related lessons

[bpf call abi](bpf-call-abi.md), [global verification attribution](global-verification-attribution.md), [loaded pointer is scalar](loaded-pointer-is-scalar.md).
