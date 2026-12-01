# Entry replay duplicates effects of a sleeping pipe write

The recorded failure or scope limit shows why entry replay duplicates effects of a sleeping pipe write.

## What happened

On 2026-10-10 the prototype/archive workstream recorded the following evidence. These are its reported observations; this lessons workstream did not rerun the experiment.

A native Linux 8,192-byte write to a 4,096-byte pipe published half its bytes
before sleeping. SIGUSR1 made it return 4,096; replaying the full entry with
a second compiled function produced 12,288 bytes, duplicating 4,096 bytes.
Retaining the short-write progress produced the exact baseline sequence.
Evidence: `results/px1-sleep-restart-20261010a/console.log.gz`.

The baseline retained the old call for 150.72 ms; interruption and join took
0.229 ms in the naive case. This exposes a missing semantic obligation for
entry-level waits in `docs/design.md` Safety: restarting needs preserved
progress or reversible effects. It is a concrete counterexample to blind
replay, not an implementation or proof of the end-state switching protocol.

## Root cause

The sleeping write had already published part of its source effect before interruption.

## Options and trade-offs

Blind replay is simple and duplicates output. Saving actual partial progress costs continuation/state work but preserves Linux short-write and signal behavior. Undo is only possible for effects with justified inverses. P4/P5 requires faithful restart points, compiled stock-admitted continuation and real concurrent tests; faster interruption is not correctness.

## Decision and rule location

The existing rule remains in [CONTRIBUTING.md](../../CONTRIBUTING.md) (honest evidence and prototype scope) and [design.md](../../docs/design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../../docs/implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Interrupt after partial publication and compare the complete byte sequence after restart.

## Related lessons

[loop caps short io](loop-caps-short-io.md), [switching rollback state](switching-rollback-state.md).

The [RT interruptible-apply step](../archive/experiments/pp-process-versions/interruptible-analysis.md) arms the existing inverse/argument/old-view journal before enabling deferred cancellation in apply. Two accepted native/compiled KVM boots run96 aliased-graph cases:32 cancelled blocked applies,32 explicit thread exits and32 disabled-cancellation controls. Surviving callers resume cleanup/progress through alias,migration-domain and selector-restoration refusals;all480 consumer bytes remain exact AuvBC,with no apply replay. Borrowed membership,lifetimes and cancellation-safe callback points remain source supplied;the owner is native bootstrap code,not a general sleeping compiled-frame repair. Three failed native diagnostics and a common cold cancellation-mode restoration fix remain separate from accepted execution.
