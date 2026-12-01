# E4: scoped sparse readahead

Question: does a process-specific Linux readahead policy beat unmodified stock Linux on cold strided buffered reads while another process reads an unselected file?

This is a decisive scoped-policy experiment for the per-process-kernel story. It changes storage scheduling rather than fixing a scalar argument. Compare both stock default and a working existing knob; a gain over default alone cannot establish a benefit beyond tuning. A null or reversal remains a result. This handwritten policy is E4, not E2 automatic specialization.

Use fio3.36, sync buffered4KiB reads every64KiB through an allocated256MiB ext4 file,16MiB transferred per cell. A seeded random-reading peer transfers16MiB from a second device concurrently. Both guest devices use the same immutable, nonzero raw filesystem image, read-only with host cache=none. Before every cell, sync and unmount/remount both read-only ext4 filesystems, destroying their previous superblocks and file page caches; propagate mount errors. The current config disables PROC_SYSCTL, so the old drop_caches write cannot implement coldness. Physical-media cache coldness is not claimed.

The changed page_cache_sync_ra issues eight sparse extents through existing force_page_cache_ra and restores the input index. Existing callee EOF/locking behavior remains; no guard/check is added. Reuse E7's C frontend, source compiler/packager, normal-first image-link loading, cgroup A publication and owner detach. Record the actual loader tier; native callees remain trusted. The peer is in cgroup B. No verifier/ integration, effects refusal or new execution dispatcher is added.

Current continuation: use the existing isolation compiled image with its source configuration at -Os and full Clang18 LTO. Build upstream stock7.1.8 with that same ordinary configuration in the shared stock-isolation configuration tree, through unmodified Kbuild. Seed that shared build from existing Native products using independent inodes (copy-on-write where available); keep the Native tree intact and let make rebuild changed inputs without clean/deletion. Source is a git archive of the existing historical stock revision, fetched into the existing kernel object database if needed; no additional clone or development checkout is used. Preserve the resulting configuration diff and actual readahead compiler recipe. The actual AOT-producing job224 log, ordinary Native producer flags, AOT link command, BPF default<O2> optimization/codegen recipes and stock recipe are reported separately; ordinary -Os does not describe the BPF optimization stage. The existing compiled image with its default policy supplies the mechanism control.

Both minimal kernels have CONFIG_ADVISE_SYSCALLS=n. The attempted FADV_RANDOM matrix is retained as an invalid tuned-control setup and excluded. The final matrix uses default, vda read_ahead_kb=0, and scoped policy on support; stock uses default and read_ahead_kb=0. Discover and restore the original value each cell. Vdb remains unchanged, and fio advice is disabled in all arms. This compares working tested knobs, not every possible userspace explicit-prefetch strategy. Fio uses its upstream poll helper with timerfd feature detection disabled to match TIMERFD=n, identically on both kernels.

Run five stock/compiled boot pairs in alternating kernel order; rotate cell order across boots. Snapshot completed reads and512-byte sectors for each device before and after both fio processes, waiting for zero in-flight requests. Record process elapsed including fio startup, fio read runtime, bytes and errors, publisher/restoration receipts, and peer observations. Use medians, full ranges and per-boot paired ratios. Shared-host timing noise and neighbour resource contention remain limits. Zero fio errors are not a buffer-content oracle.

The preflight boots both stock and the compiled image outside the timed matrix. Its compiled boot uses existing native pread function tracing and readahead events. Sparse requests clustered before later demands support mechanism engagement; The current image disables FUNCTION_TRACER, so record failed optional function tracing and use available readahead events; exact syscall correlation remains limited. Optional observation failures do not skip the real workload. No timed boot enables tracing. No direct changed-body execution counter is claimed.

Reproduction uses the existing queued pipeline targets special-policy-prepare, special-policy-stock, special-policy-witness, then special-policy-measure and special-policy-summary, with one POLICY_RUN name. Inspect stock configuration/flags and the live preflight outcome before the full run. Current raw outputs are TREE/raw/e4/RUN; assets and policy products are TREE/inputs/workloads/e4 and TREE/inputs/usecases/e4. All timed boots read a byte copy of the same allocated filesystem fixture on node-local scratch, with QEMU cache=none. This replaces the earlier PVC-backed data path for every arm, to reduce distributed-storage timing variance; historical ratios are not pooled with this cohort. Scripts are committed before execution. The plan-review file retains setup failures, the baseline correction and the generic non-syscall lookup repair context.


## Maintainer direction, 2026-11-09

The main result is the maintainer's per-file/per-process policy use case, not an
automatic-generation requirement. Retain the separate private-chain result.
Use stock default and stock readahead-zero as the two stock controls. On the
compiled image, record default, readahead-zero and the scoped policy. Five
alternating boot pairs keep the fixed workload and seeded peer; no slow pair
is discarded to make the spread smaller. Device requests/sectors, transferred
bytes, actual fio statuses, policy tier and publication/restoration accompany
all timings. Compare peer latency and I/O under scoped/default on the same
compiled image as well as against stock. Target selection is the existing
cgroup binding for the worker reading the selected file; the other process's
file retains the original policy. This cohort does not infer independent
selection of two files opened by one process.

Primary elapsed ratio is scoped compiled / stock, with all five ratios,
median and full range. Values below1 show lower elapsed time. Preserve
contradictory results, actual peer costs and any unsupported scope. The old
0.269461 median is historical, with an actual stock reversal and neighbour
cost. A new matched -Os result must stand on its own. Once the result is in,
continue the real-agent self-change use case and seek a measured application
gain; the old metadata-agent run established the path but not application gain.
