# Macro-generated file table, 2026-10-02

The generic package planner can now resolve an operations table produced by a C macro from the compiled source IR and kernel BTF. `drivers/char/virtio_console.c` is unchanged: its `DEFINE_SHOW_ATTRIBUTE(port_debugfs)` expands to `port_debugfs_fops`. The plan finds `seq_lseek`, `seq_read`, and `single_release` in the compiled initializer. The package builder compiles their shared owner, `fs/seq_file.c`, once and extracts the three callbacks together; this removes the duplicate-global LLVM link failure.

The build reaches method isolation but does not produce an admitted package: `seq_lseek` needs `mutex_lock`, `mutex_unlock`, and `traverse`; `seq_read` needs `init_sync_kiocb`, `iov_iter_init`, and `seq_read_iter`; `single_release` has no file release frame adapter. These are the first observed remaining boundaries. No verifier load or KVM takeover was attempted, so live coverage remains 6/19 and no new effect, arch header, or driver-specific code was added.

The existing unchanged `mem.c` grouped package (`null_fops`, `zero_fops`, `full_fops`) still builds with 13 methods and mask `0xce`. Python compilation and `git diff --check` passed. Raw plans, compile/link logs, per-method failures, and regression output: `results/m3-macro-table-20261002/`.
