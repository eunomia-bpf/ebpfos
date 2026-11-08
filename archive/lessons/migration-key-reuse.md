# A migration undo key can name a different object

## What happened

The [migration-key reuse prototype](../../experiments/proto/archive/runtime/migration-key-reuse/README.md)
migrates one hash-map record, deletes it and constructs another at the same
key, then aborts after an actual stock map-capacity error. Undo by key alone
swaps the fresh record's fields in all 16 trials per separate native/stock-JIT
KVM guest. All 16 controls checking the recorded allocation identity skip
the unrelated record and preserve its counter/return history. All 16 controls
delaying reuse until undo finishes restore the original record and preserve
the new record's history. Native/JIT match 128 combined cases and 1,152 phase
rows; 64 loads admit, with zero unexpected errors.
[Analysis and raw path](../../experiments/proto/archive/runtime/migration-key-reuse/analysis.md)
and [summary](../../experiments/proto/archive/runtime/migration-key-reuse/summary.csv) retain
the real -7 insertion errors and bounded native allocation model.

## Cause and choices

The undo log remembers a key, while deletion and reinsertion change the
object that key reaches. The inverse transform is valid for the migrated
record, but applying it to the unmigrated replacement corrupts its values.
The lookup yields valid bounded memory, so stock admission does not establish
that this is the object whose state the earlier operation changed.

Distinct allocation identities permit the fixture to skip an obsolete log
entry; retaining a stable population through undo permits its inverse to
reach the original object. The first choice needs reliable identity and
coordination over comparison and modification. The second delays population
changes. This test orders complete steps and supplies unique IDs explicitly;
it establishes neither general identity generation nor exclusion from
replacement during an undo step.

## Existing rule and early observation

[Design Safety](../../docs/design.md) already requires state preservation and rollback
before epoch commit. No product check or verifier rule is added. Replace an
object at its recorded key before recovery, retain its independent initial
values, and observe both state and old-code returns afterward. Merely checking
that lookup succeeds or that the old code still runs misses wrong-object undo.

[Partial migration storage](px1-migration-rollback-storage.md) covers writes
made before abort. [Live-object enumeration](px1-btf-migration-quiescence.md)
and [offline per-CPU slots](percpu-layout-population.md) cover population
coverage. This control covers the identity of an inverse operation's target
after that population changes.

## A successful comparison saved across re-entry, 2026-10-11

The [undo-check re-entry prototype](../../experiments/proto/archive/runtime/undo-check-reentry/README.md)
separates comparison and application into two invocations of an admitted
program. All 16 saved-comparison trials per separate native/stock-JIT KVM
guest first match original identity A, then apply the inverse to new object
B at the same key. The scalar permit remains true while its target changes.
All 16 controls re-checking in the applying invocation skip B; all 16
delayed-reuse controls restore A before creating B. Both preserve the actual
no-migration history of the fresh record. Native/JIT match 128 combined
trials and 1,280 phase rows; each guest executes 624 source entries, 128
counter calls and 48 successful comparisons. All 64 loads admit and the 64
expected insertion failures per guest remain in the extract; unexpected
errors are zero. [Analysis and raw path](../../experiments/proto/archive/runtime/undo-check-reentry/analysis.md)
and [summary](../../experiments/proto/archive/runtime/undo-check-reentry/summary.csv) retain
the check identity, applying identity, permit and bounded native allocation model.

An earlier comparison supplies no continuing object ownership. A scalar
continuation must not turn a successful match into authority over whichever
object a later lookup selects. This recurrence narrows the original identity
control's scope: it compared and wrote in one invocation; splitting those
operations creates a new interval for key reuse. The checked control here
allows mutation only between invocations and proves no exclusion during the
applying invocation. No pointer crosses re-entry, physical address reuse is
unmeasured, and IDs are distinct fixture values. Design Safety remains the
rule location; no product or verifier check is added.

## A delayed entry claimed a recycled operation, October 12

[RT's accounting dispatch/CSVs](../archive/experiments/rt-component-runtime/vm-dispatch-analysis.md)
retain the same identity loss before source execution. A delayed entry carries
an old accepted-operation token but the entry reads the record's current token
at its reused index. Both KVM guests then claim and complete seven new
operations through those stale entries; the rightful entries get `EALREADY`.
Source values and total call counts still match, so they miss the wrong owner.
The compiled entry now carries its original acceptance into one writer interval
that validates it, reserves the bound pending segment and claims that exact
operation. Seven stale refusals leave the record, execution slot and source
counts unchanged; the proper entries still complete all 24 accepted requests.
This is scalar-operation ownership in a supplied stable inventory, not object
discovery, pointer authority, generic continuation transfer or kernel routing.
