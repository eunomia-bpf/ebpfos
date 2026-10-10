# Excluding an access changed an expected open binding

A reduced unknown-write count can coexist with an unresolved semantic conflict
in a target-set control. The saved candidate and test must agree on the
source access domain before that reduction can receive admission credit.

## Observed result

The [October 9 indexed-field record](../history/data/sc-indexed-field-effects-20261009.tar.gz.md)
compares fixed baseline `ca619493` with strided scalar accesses to complete
global allocations. Its final candidate removes 328 global unknown writes
and adds 98, with no canonical target set or static binding closed. Guarded
controls and static-call tests pass; the indirect-call suite exits 1.
[Saved decision fields](source-domain-exclusion-closed-open-binding.csv).

The failing `bounded_overrun_write` control expects an open binding. The
candidate closes that fixture binding by excluding out-of-allocation accesses.
The saved decision calls this an unresolved semantic conflict, defers the
candidate and applies no product code. No KVM differential or subsequent
whole-image acceptance was run for it. The evidence does not decide whether
the candidate or the existing control has the correct source-domain argument.

## Cause, trade-off and current rule

The inferred disagreement is over which source accesses contribute unknown
callback effects, rather than whether an analysis produced fewer unknowns.
A declared allocation extent alone cannot settle every access/use chain.
Treating every excluded access as permission to close targets risks hiding
an effect; retaining every effect blocks some potentially provable cases.
Resolving this requires the actual source-domain argument and a control that
exercises it. The archived alternative decisions and failed controls remain
separate, with zero credited admissions.

[Design P4 and function-pointer calls](../design.md) require faithful effects
and complete target sets; [AGENTS.md](../../AGENTS.md) owns honest failed-test
and execution reporting. This records a deferred host-analysis attempt,
not a new verifier rule, runtime check or condemnation of later array rules.
