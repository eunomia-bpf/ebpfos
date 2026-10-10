# Robust notifier compensation does not imply complete rollback

The [64-case native KVM prototype](../../experiments/proto/notifier-robust-rollback/README.md)
used three callbacks that changed independent fields. Of 48 deliberately
failed forward calls, 30 kept state changes and 18 restored all fields.
Native robust notifier calls excluded the failing callback from compensation.
Its own field stayed changed in all 24 cases without local cleanup; cleaning
that callback's partial change was necessary for a fully restored outcome.

The compensation pass visited earlier callbacks in forward priority order,
not reverse order. Twelve compensation callbacks failed before undoing their
fields; four stopped a remaining compensator from being called. The outer
API still returned the original -EIO, while the actual failed compensator
returned -EBUSY. Six calls retained prior changes even though the failing
forward callback had correctly cleaned itself up.

See [analysis](../../experiments/proto/notifier-robust-rollback/analysis.md) and
[CSV](../../experiments/proto/notifier-robust-rollback/measurements.csv), citing
`results/px1-notifier-robust-rollback-20261010a/`. Blocking and caller-locked raw
chains matched all 32 paired combinations. All checks passed, including actual
callback before/after fields, return values, snapshots and final memory.

This is Linux's compensation protocol; its name and original failure result
do not certify that state returned to its old value. Compilation must preserve
that protocol, while stronger component-switch rollback needs reasoning about
partial effects and the inverses that actually succeed. These finite native
observations kept text/storage resident and used independent fields. They do
not establish inverse-order requirements for dependent effects or implement
an eBPF runtime, migration fix or generic rollback proof.
