# Rebinding a pipe buffer does not rebind an earlier duplicate

The [native KVM prototype](../../experiments/proto/tee-operations-rebind/README.md)
installed two resident operations tables that count method entries and
delegate to the original Linux methods. It used actual `tee` and actual
pipe reads. Rebinding only the original after duplication left the copy's
old table unchanged in all 24 cases. After native `synchronize_rcu` returned
and a 3 ms hold completed, reads entered 40 old confirm wrappers and 24 old
release wrappers. Old release entry occurred 3.09317–3.19881 ms after grace
completion. Both drain orders exhibit the result.

Rebinding both queues, or rebinding before duplication, routed every later
confirm/release to the new table in the 48 control cases. All 144 pipe
histories matched and all 196,992 seeded bytes returned. File-backed
duplicates observed the source byte mutation; anonymous seeds did not.
Both variants delegate to the same original methods, and wrapper confirms
on anonymous buffers return zero when native Linux has no confirm method.

Linux copies the buffer structure, including its `ops` value, into the
other queue. Page sharing is not sharing of the storage holding that pointer.
A later assignment to one field leaves the other field as a future old-code
call target. A completed grace period accounts for preexisting RCU readers;
it does not overwrite the stored target or prevent a later read from using
it. Effect ownership and rebinding must follow duplication of objects that
carry methods, alongside the original registration.

[Analysis and adjacent CSV](../../experiments/proto/tee-operations-rebind/analysis.md)
cover `results/px1-tee-operations-rebind-20261010a/`, 72 cases and 672 control
calls, with compressed raw retained. Tables were edited without concurrent
pipe users and all code remained resident. The control does not establish
atomic publication, compiled eBPF replacement, safe unloading or a general
reclamation protocol; the safety obligations remain in
[the design](../design.md).
