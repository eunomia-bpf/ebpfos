# Restore the shared type-pass build

The current source type pass failed to build because `btf_storage_types.h` was first included inside `x86_effects`, then its guarded include inside the pass namespace was skipped. The actual compiler reported twenty unresolved helper-name errors. The repair explicitly includes the existing per-CPU symbol header and imports its four existing helper names. No helper algorithm or argument/storage contract changes.

Raw commands and failures: `results/sch-stack-reference-20261016-10/build-headers-before.json.gz`; successful namespace-only rebuild: `build-fixed-before.json.gz`. Both use the same complete frozen source/header tree and LLVM18.1.3, with matching libbpf headers. Thirteen existing array-storage controls pass (`storage-controls.log`); they call the same existing helper through its actual namespace. [Small result table](namespace-build.csv).

This is a host compiler build repair, with no kernel execution or new admission/link claim. The latest independent RT KVM publication remains **239/827 scheduler functions linked in place**, including `set_next_task_idle`; see [RT execution evidence](../../../../experiments/rt-live/busybox8459-analysis.md). Core92/331, fair27/87, rt5/42, deadline17/76. Subsequent late CPU-comparison reconciliation is a separate, currently uncommitted step and is not part of this repair.
