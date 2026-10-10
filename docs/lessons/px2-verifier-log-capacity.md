# Verbose verifier logs can fail a valid timing load

The recorded failure or scope limit shows why verbose verifier logs can fail a valid timing load.

## What happened

On 2026-10-10 the prototype/archive lane recorded the following evidence. These are its reported observations; this lessons lane did not rerun the experiment.

The 4,096-call `hex_to_bin` timing entry printed its global-function success and
40,990 processed instructions, but an 8 MB level-2 log filled and the load
returned `ENOSPC`. Level 1 admitted the same entry without changing verifier
limits. Raw: `results/proto-code-quality-20261010/failed-verbose-log/` and `kvm/`.
Trade-off: level 2 preserves every earlier function check, but instruction and
precision traces can exceed a small buffer. For this one-function performance
control level 1 retains the named success; it is not a substitute for WK's
per-function attribution. Admission still requires the actual syscall result.

## Root cause

The output buffer filled during verbose verification, independently of the instruction/state budgets.

## Options and trade-offs

Verbose logs preserve attribution but cost memory and can cause ENOSPC. A larger buffer or narrower log can suit a one-root performance control with setup effort; WK still requires all named global evidence. Do not raise verifier budgets or infer full load success from an earlier global success. Source semantics/performance measurements remain separate.

## Decision and rule location

The existing rule remains in [AGENTS.md](../../AGENTS.md) (honest evidence and prototype scope) and [design.md](../design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Record load errno and log capacity; distinguish buffer exhaustion from verifier rejection.

## Related lessons

[global verification attribution](global-verification-attribution.md), [guest output attribution](guest-output-attribution.md).
