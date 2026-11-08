# Ops-table closure test

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**Stock KVM admission succeeds; 7,168 separate native/eBPF cases match with
zero differences.** This synthetic source closure adds zero configured-image
admissions. No pipe subsystem closure or live component switch is claimed.

The source defines `struct operations.run`, two compatible `long (long)`
methods, immutable tables for either method and NULL, a mutable table and a
stack initializer. The caller preserves its source NULL guard and multiplies
the method result by three. A source helper passes either method or NULL to
a private callback constructor, which stores it in the mutable table before
calling it. A second source export passes the same choices through two
private helpers to another callback call. Two more source fields copy
callbacks to one another, forming a cycle seeded by both methods and NULL.
The caller exercises the copied value after both source copies.
Another private helper copies from one named object into a different source
field. Two objects of its input type hold the two methods; this copy reads
only the add object. Its destination set is the add method alone and its
call lowers directly to that method. The original source field retains both
methods. Source and destination fields use consistent entry identities.
Discovery includes those global
initializers, the helper store and Clang's full-width pointer-to-integer
stack store. Its closed set is exactly both methods plus NULL; a different
record with the same prototype remains separate.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/sc-object-effects-kvm-20261007`, `results/sc-object-effects-kvm-20261007/`, `results/sc-object-effects-20261007/`, `results/sc-field-effects-kvm-final-20261007/`.

[Full technical record and rounds](../../history/2026-10-10-sc-static-calls-rounds.md#ops-closure-test).
