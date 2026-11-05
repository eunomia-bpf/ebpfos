# E4: scoped sparse readahead

Question: does a process-specific Linux readahead policy beat unmodified stock Linux on cold strided buffered reads while another process reads an unselected file?

This is a decisive scoped-policy experiment for the per-process-kernel story. It changes storage scheduling rather than fixing a scalar argument. Compare both stock default and a working existing knob; a gain over default alone cannot establish a benefit beyond tuning. A null or reversal remains a result. This handwritten policy is E4, not E2 automatic specialization.

Use fio3.36, sync buffered4KiB reads every64KiB through an allocated256MiB ext4 file,16MiB transferred per cell. A seeded random-reading peer transfers16MiB from a second device concurrently. Both guest devices use the same immutable, nonzero raw filesystem image, read-only with host cache=none. Guest page cache is dropped before every cell. Physical-media cache coldness is not claimed.

The changed page_cache_sync_ra issues eight sparse extents through existing force_page_cache_ra and restores the input index. Existing callee EOF/locking behavior remains; no guard/check is added. Reuse E7's C frontend, source compiler/packager, normal-first image-link loading, cgroup A publication and owner detach. Record the actual loader tier; native callees remain trusted. The peer is in cgroup B. No verifier/ integration, effects refusal or new execution dispatcher is added.

Build ordinary stock Linux7.1.8 O2 full LTO and the same requested configuration with EBPFOS/PTVIEW support through existing Kbuild/native producer. Enable PCI/virtio through the existing menu. Preserve generated configurations. The support image is native except for the published policy; this does not measure a whole AOT image.

Both minimal kernels have CONFIG_ADVISE_SYSCALLS=n. The attempted FADV_RANDOM matrix is retained as an invalid tuned-control setup and excluded. The final matrix uses default, vda read_ahead_kb=0, and scoped policy on support; stock uses default and read_ahead_kb=0. Discover and restore the original value each cell. Vdb remains unchanged, and fio advice is disabled in all arms. This compares working tested knobs, not every possible userspace explicit-prefetch strategy. Fio uses its upstream poll helper with timerfd feature detection disabled to match TIMERFD=n, identically on both kernels.

Run five stock/support boot pairs in alternating kernel order; rotate cell order across boots. Snapshot completed reads and512-byte sectors for each device before and after both fio processes, waiting for zero in-flight requests. Record process elapsed including fio startup, fio read runtime, bytes and errors, publisher/restoration receipts, and peer observations. Use medians, full ranges and per-boot paired ratios. Shared-host timing noise and neighbour resource contention remain limits. Zero fio errors are not a buffer-content oracle.

One separate untimed support boot uses existing native pread function tracing and readahead events. Sparse requests clustered before later demands support mechanism engagement; missing selected-process pread tracing limits exact syscall correlation. No timed boot enables tracing. No direct changed-body execution counter is claimed.

Reproduction from this checkout: run run.py setup, fio-guest, package, witness, measure and summarize, in that order. Raw outputs are results/uc1-specialized/e4-policy; data is under /workspaces/uc1-inputs/e4-policy and temporary build data under /var/tmp/uc1-e4. Scripts are committed before execution. The plan-review file retains setup failures, the baseline correction and the generic non-syscall lookup repair context.
