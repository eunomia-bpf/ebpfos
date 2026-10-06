# LLVM entry cleanup, 2026-10-03

Entry inlining now enables LLVM's standard `default<O2>` pipeline after
component ABI lowering; `--no-optimize-entry` retains the paired control path.
If the BPF backend cannot emit the optimized module, codegen retries the
original lowered module and its existing assembly path. Both paths retain the
source operations and are loaded
through the stock verifier.

The paired matching-image 993-function BusyBox set compiled **231 → 234** BPF
objects and admitted **76 → 85** with the stock verifier: **+3 compiled, +9
admitted**. Four objects newly compile (`kick_process`,
`ktime_get_with_offset`, `ktime_get`, `uprobe_munmap`); `_raw_read_lock` is the
one compile loss, where the optimized and original backend paths both reject
inline assembly. The nine new admissions are `pid_child_should_wake`,
`in_group_p`, `kick_process`, `choose_idle_cpu`, `mmap_action_prepare`,
`reusable_anon_vma`, `find_filesystem`, `xattr_resolve_name`, and `name_to_int`.
No previous admission was lost.

Control and candidate used the same linked IR, KOperation table, plugins, and
Linux 7.1.8 image, SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
Clang/LLVM was Ubuntu 18.1.3. Six real 4-vCPU, 3-GiB KVM guest batches ended
with `F_GUEST_END`. Compact raw coverage, compiler logs, guest output, and
exact input hashes are in `results/r-entry-optimize-20261003/full/`.

These are standalone synthetic-entry load admissions. The composed BusyBox
pipe-write path has not executed these optimized functions as replacements.
