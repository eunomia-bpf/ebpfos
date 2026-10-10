# Retaining field values does not retain pointers into relocated objects

Scalar migration left 100,000 aliases updating the old storage. BTF-offset
translation of explicitly registered aliases redirected every update to the
new objects; its planning cost was 1.77 ms versus 4.06 ms scalar copying.
Evidence: `results/px1-interior-pointers-20261010a/console.log.gz`.

Aliases to removed or widened fields required rejection; failed preflight
kept every published alias intact. BTF supplied offsets, not the closed
alias registry. `docs/design.md` Components/data/versions and Safety own
migration correctness; field-value equality alone does not establish its
abstract-state or pointer-preservation obligation.
