# Recursive file-method closure, 2026-10-02

The generic file package builder now retains reachable same-unit definitions when probing each callback. For final arch-port packages with multiple callbacks, it lowers their union once and links one extracted IR module. This avoids duplicate definitions from shared callbacks while keeping the method probes independent.

For unchanged `drivers/char/virtio_console.c`, `port_debugfs_fops` still cannot be packaged. The earlier `seq_read_iter`, `init_sync_kiocb`, and `traverse` unresolved names were extraction artifacts: they are defined in `fs/seq_file.c` and are now included. The real remaining imports are `__kvmalloc_node_noprof`, `kvfree`, `mutex_lock`, `mutex_unlock` for `seq_lseek`, plus `_copy_to_iter`, `ebpfos_current_task`, and `iov_iter_init` for `seq_read`; `single_release` still lacks a release frame adapter. No verifier load or takeover was attempted for this table.

The unchanged `mem.c` package rebuilt with 13 methods and mask `0xce`. Against the coherent `f22125085` kernel image and its BTF, the stock verifier admitted the package and live `/dev/null`, `/dev/zero`, and `/dev/full` all passed fault fallback, first-publication rollback, source takeover, and return to native in KVM. An initial run used an older shared image (`08c4599`) and failed at first-publication quiesce before provider load; rebuilding the image resolved that unrelated runtime mismatch. Raw logs: `results/m3-recursive-file-20261002/` (successful guest: `char-f221-kvm/guest.log`).

Incremental cost: zero new effects, zero arch headers, zero driver-specific code. The live batch count remains 6/19; arena compat execution supplies isolation, not verification.
