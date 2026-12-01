# Excluding an access changed an expected open binding

A reduced unknown-write count can coexist with an unresolved semantic conflict
in a target-set control. The saved candidate and test must agree on the
source access domain before that reduction can receive admission credit.

## What happened

The [2026-10-09 indexed-field record](../history/data/sc-indexed-field-effects-20261009.tar.gz.md)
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

## Later storage-declaration comparison

The [saved source-pointer storage candidate](../history/data/sc-source-pointer-storage-20261009.tar.gz.md) repeats the danger of crediting fewer unknown writes without preserving their source coverage. Both compiler suites pass, yet its scoped-effect and binding-writer comparisons fail: `acpi_ns_root_initialize` stores move from scoped rows to global unknowns while three field bindings lose that writer. The candidate is deferred with unchanged product C++, no closed leading target set and no admission or differential credit. The linked inspection CSV preserves every lost/added site and the saved decision. This recurrence concerns where an effect is represented, so a successful positive control or net reduction cannot establish complete binding coverage.

## Root cause

The inferred disagreement is over which source accesses contribute unknown
callback effects, rather than whether an analysis produced fewer unknowns.
A declared allocation extent alone cannot settle every access/use chain.

## Options and trade-offs

Treating every excluded access as permission to close targets risks hiding
an effect; retaining every effect blocks some potentially provable cases.
Resolving this requires the actual source-domain argument and a control that
exercises it. The archived alternative decisions and failed controls remain
separate, with zero credited admissions. Complete source-use analysis takes
more compiler effort and can conservatively retain unknown effects. It adds
no runtime fallback or verifier permission; no runtime cost was measured.
The [saved decisions](../history/data/sc-indexed-field-effects-20261009.tar.gz.md)
also retain candidates that added more opaque effects than they removed.

## Decision and rule location

[Design P4 and function-pointer calls](../../docs/design.md) require faithful effects
and complete target sets; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest failed-test
and execution reporting. This records a deferred host-analysis attempt,
not a new verifier rule, runtime check or condemnation of later array rules.

## Notice it early

Run the original open-binding control as well as positive bounded cases.
Inspect which exact source access was excluded and whether its address,
width and subsequent uses justify doing so. Report removed and added unknown
effects together; a net reduction cannot overrule the saved failing control.
[Evidence](../history/data/sc-indexed-field-effects-20261009.tar.gz.md).

## Related lessons

[Array member bounds](array-member-bounds-versus-allocation.md), [fixed-array
access domains](fixed-array-access-domain-before-refinement.md), [negative
controls with dead arms](negative-control-used-a-proven-dead-arm.md).
