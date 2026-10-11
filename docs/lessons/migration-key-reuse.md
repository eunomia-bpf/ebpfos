# A migration undo key can name a different object

## What happened

The [migration-key reuse prototype](../../experiments/proto/migration-key-reuse/README.md)
migrates one hash-map record, deletes it and constructs another at the same
key, then aborts after an actual stock map-capacity error. Undo by key alone
swaps the fresh record's fields in all 16 trials per separate native/stock-JIT
KVM guest. All 16 controls checking the recorded allocation identity skip
the unrelated record and preserve its counter/return history. All 16 controls
delaying reuse until undo finishes restore the original record and preserve
the new record's history. Native/JIT match 128 combined cases and 1,152 phase
rows; 64 loads admit, with zero unexpected errors.
[Analysis and raw path](../../experiments/proto/migration-key-reuse/analysis.md)
and [summary](../../experiments/proto/migration-key-reuse/summary.csv) retain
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

[Design Safety](../design.md) already requires state preservation and rollback
before epoch commit. No product check or verifier rule is added. Replace an
object at its recorded key before recovery, retain its independent initial
values, and observe both state and old-code returns afterward. Merely checking
that lookup succeeds or that the old code still runs misses wrong-object undo.

[Partial migration storage](px1-migration-rollback-storage.md) covers writes
made before abort. [Live-object enumeration](px1-btf-migration-quiescence.md)
and [offline per-CPU slots](percpu-layout-population.md) cover population
coverage. This control covers the identity of an inverse operation's target
after that population changes.
