# Removing the last rule still needs a mapping resolver

The L6 task cache restored the original syscall table when its last rule
link disappeared. That was sufficient while the table itself represented
the choice. L9 also changes the task's kernel mappings. Returning directly
to the original syscall table bypassed the only resolver which restored
those mappings.

The real KVM run `results/autobind-l9/bindings-kvm-7/` passes the Native
control. Its view arm reaches the selected ext4 file, inode and page-cache
methods, Unix protocol entry, scheduler class and inherited work/timer
bodies. After the last link closes, `rollback_method` fails: later operations
still enter selected methods. This is an executed rollback failure, not a
verifier result or a whole-image measurement.

With automatic mappings enabled, task invalidation now rearms the cold
resolver even when no rule links remain. Its first entry resolves the empty
choice and restores the original mappings before caching the ordinary task
table. Queued work retains its separate snapshot. The repair's KVM retest
is pending in the same experiment; the failure does not establish a general
lifetime or paging proof. Repository work and evidence rules remain in
[CONTRIBUTING.md](../../CONTRIBUTING.md).
