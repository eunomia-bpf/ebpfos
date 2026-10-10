# Partial migrations require unpublished storage or undo

Four injected failures after 0, 1, 33,333 and 99,999 staged objects preserved
all bytes of 100,000 old objects and the old call binding; 17,689,313 old
calls followed. An in-place negative control changed 33,333 objects.
Evidence: `results/px1-rollback-20261010a/console.log.gz`.

A reader-favoring shared access lock took up to 509.27 ms to acquire despite
exclusive work taking at most 17.59 ms. This is a liveness concern for
migration, separate from rollback correctness. `docs/design.md` Safety owns
the rollback requirement; this checks unpublished local state, not external
effects or pointer relocation.
