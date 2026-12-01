# RCU protection does not make repeated binding loads one version

RCU protected both versions while repeated loads still selected a mixed callback.

## What happened

On 2026-10-10 the prototype workstream recorded:

A real native timer callback ran old phase `1` and new phase `2` when it
reloaded a rebound operations bundle midway, even inside one RCU section.
Eight callbacks retaining their entry snapshot instead ran `1/1`; all later
firings ran `2/2`. No callback remained active immediately after grace.
Evidence: `results/px1-timer-rebind-20261010d/console.log.gz`.

Lifetime protection and whole-call version selection are separate obligations.
The entry snapshot carries the chosen bundle through this two-phase native
test; both bundles remain allocated. Publication was 30–150 ns; retirement
wait was 14.14–28.79 ms. This is bounded evidence, not a switching proof.
`docs/design.md` Safety owns whole-call epochs and effect rebinding.

This lessons workstream did not rerun its reported KVM experiment.

## Root cause

Lifetime protection did not constrain repeated loads to the same entry version.

## Options and trade-offs

Reloading a binding is simple and can mix source phases. Retaining an entry snapshot preserves whole-call version with state/lifetime effort; direct bound product calls still require complete quiescence and publication. The native timer is a bounded counterexample, not stock-compiled switching proof or zero-cost performance. This fits P4/P5.

## Decision and rule location

[Design Safety and P4/P7](../../docs/design.md) owns the context, whole-call and independent-progress requirements; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest bounded evidence. This native diagnostic adds no product path or verifier rule.

## Notice it early

Rebind between two phases of one active callback and compare its version markers.

## Related lessons

[effect ledger retirement](effect-ledger-retirement.md), [switching proof scope](switching-proof-scope.md).
