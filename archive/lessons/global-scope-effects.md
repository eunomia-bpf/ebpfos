# Global helpers lost caller-held preemption and RCU state

A helper that opens a preemption or RCU scope for its caller cannot be treated as independently interchangeable solely by its BTF value signature.

## What happened

The 2026-10-05 [LK STATUS archive](../history/toolchain-before-end-state/lk-native-routes/STATUS.md) records a helper opening one scope on either branch: the resolver reported zero joins and left it global, so later enable/unlock was unmatched. The same experiments records scope placement applied only when `--scope-joins` reporting was requested. The fix retained caller-held members as static regardless of reporting. These native-route experiments are retired; the stock verification-context fact remains.

## Root cause

Inference: a reporting option controlled semantic placement, and global prototype verification erased the caller’s abstract scope transition.

## Options and trade-offs

Global helpers reduce duplicated verification and support reuse, but do not carry arbitrary caller-held verifier state. Static or inlined helpers retain caller context with larger checks/code. Generic balanced-path effect analysis needs branch/return/cycle handling and must leave unknown summaries unresolved. It preserves Linux ordering and fits P3/P7; placement and inlining costs need measurement rather than native-service assumptions.

## Decision and rule location

[Design Loading and linking](../../docs/design.md) keeps static caller-context members where necessary; [locking and RCU idioms](../history/idioms/locking.md) state actual scope obligations.

## Notice it early

Test branch-equivalent scope openers and disable reporting options. Admission behavior must not depend on whether a diagnostic table was requested.

## Related lessons

[execution context](../../docs/dev/lessons/execution-context.md), [global verification attribution](global-verification-attribution.md), [optimizer attributes effects](optimizer-attributes-effects.md).
