# UC1: source-generated specializations on the per-scope AOT image

Status: source generation, scoped preflight and AOTDEMO regression complete; paired image measurements still running. No completed performance conclusion is asserted here.

## Question

Can unchanged ordinary Linux implementation bodies be specialized automatically under stated stable arguments, admitted statically, bound per process over shared objects, and improve CPU-bound repeated operations without adding a choice/guard to ordinary calls?

This tests the remaining distinction in [the use-case analysis](../analysis.md). Synthesis and Synthetix already specialize file/process operations; Morpheus specializes packet programs. Specialization itself, cgroup selection, and adding an agent are not new capabilities. The intended difference is automatic source generation plus static admission of ordinary Linux internals and scoped execution over shared objects.

## Setup and generation

The experiment starts with the retained AOTDEMO image, not a new whole-kernel build. `/workspaces/AOTDEMO-inputs/component-aot-fixed.bzImage` already runs original `ovl_fsync` as AOT eBPF and has working scope rules, per-view mappings and retained handles. Its matched native control is `native.bzImage`. The recorded support-kernel revision is `69d81c4f186ef361df0bd9c1e1663b56e9d6c0e0`; the original report records its contemporary source overlay. This native control has the eBPFOS support patches and is not a pristine stock upstream kernel. All four source files containing the five selected implementations compare unchanged between that recorded revision and Linux `v7.1.8`: `fs/read_write.c`, `fs/stat.c`, `fs/overlayfs/file.c`, and `net/unix/af_unix.c`.

The existing source extractor selects all five bodies from retained `native-opt.bc`. The existing `version_object.cpp` LLVM transformation substitutes the stated scalar argument uses without changing the entry ABI. Ordinary LLVM optimization folds the result; the shared source compiler, AOT packager, BPF backend and `image-link` perform the rest. No kernel C replacement is handwritten. The transformation adds no guard, dispatch, call, lock removal or user-copy shortcut. This producer property plus the existing mapping mechanism does not establish zero whole-call overhead.

| Workload | Original Linux body | Stable argument promise |
|---|---|---|
| 64-byte hot-cache reads on a retained descriptor | `vfs_read` | count = 64 |
| 64-byte hot-cache writes on a retained descriptor | `vfs_write` | count = 64 |
| Fixed-format local Unix stream request/reply | `unix_stream_sendmsg` | send length = 64 |
| Repeated metadata operations on a stable ext4 mount | `vfs_fstatat` | flags = 0 |
| Repeated lower-file overlay data sync | `ovl_fsync` | datasync = 1 |

The promises cover every same-target call in the selected cgroup, including the version owner's 64-byte hold-pipe calls. Workers initialize descriptors/mappings before selection; the unselected controller moves workers externally and exchanges commands/results through shared atomic memory. No worker reporting I/O enters the timed interval. These are controlled, externally maintained promises, not automatically inferred invariants or static proofs over arbitrary application behavior. Foreign flag/mount/credential mutators are not covered by this experiment.

Both worker processes retain the same open file and observe the same inode/device and `uc1work` page frame. They alternate timed windows; this is coexistence over shared objects, not simultaneous contending mutations. The original timing CSV PFNs concern `uc1work`; sync uses a separate inherited overlay descriptor; the functional diagnostic independently observes that actual descriptor's equal inode/device/PFN in both workers. The controller detaches the existing rule before asking workers to use 4096-byte operations or `fsync`, changes shared open flags, and transfers the retained descriptor with `SCM_RIGHTS`. This tests controlled restoration at a mutation boundary, not automatic discovery of every relevant mutator.

## Admission and execution preflight

All five generic and specialized source bodies compile, package and execute in real KVM. Their normal verifier loads all reject with `-13`; the existing loader then uses the **trusted** tier. The normal rejection and trusted logs remain in each transaction receipt. No verified-source specialization claim follows from these results.

| Specialized body | Normal verifier | Executed tier | Independent selected-body witness |
|---|---|---|---|
| `vfs_read` | reject | trusted | selected 65-byte diagnostic returns 64; peer returns 65 |
| `vfs_write` | reject | trusted | selected 65-byte diagnostic returns 64; peer returns 65 |
| `unix_stream_sendmsg` | reject | trusted | selected 65-byte diagnostic returns 64; peer returns 65 |
| `vfs_fstatat` | reject | trusted | selected no-follow diagnostic follows the symlink; peer observes the symlink |
| `ovl_fsync` | reject | trusted | output alone does not distinguish the selected lower-file early return |

The witness calls deliberately violate the producer's argument promise, use sufficiently large buffers, and occur after all timed windows. They establish dispatch engagement for four bodies and are excluded from correctness/performance samples. Correctness within the promise uses original byte/return/identity checks; the separate functional diagnostic confirms selected writes change bytes to v and the unselected peer reads them before restoring u. The lower-file sync path is an optimization-opportunity negative control: original Linux returns before the datasync-dependent upper-file work. It is not evidence of universal no-benefit behavior.

The existing AOTDEMO function check passes after the hold-protocol change (`1 passed`, raw `results/uc1-specialized/aotdemo-regression.log`). Compiler host controls retain the ABI and shared volatile effects across 2048 differential values; conflicting argument promises diagnose instead of silently retaining a prior value. The final compiler emits byte-identical specialization IR for all five KVM-tested bodies.

Preflight raw: `results/uc1-specialized/preflight-native/`, `preflight-aot/`, `preflight-matrix/`. Compact extracts: [compilation.csv](compilation.csv), [preflight.csv](preflight.csv). Immediate enumeration can retain program IDs after detach. The separate functional diagnostic retains one at its one-second observation and none at five seconds; observed retirement is by five seconds, not an exact five-second latency. The separate AOTDEMO regression with its existing one-second wait also returns to its original object set.

## Paired measurement protocol

Same KVM host and application binary across arms; four vCPUs, 2048 MiB, host CPU with PCID/LA57 hidden, PTI off. The existing guest module checks TSC before/after. Seven native/AOT image pairs rotate boot order. AOT boots rotate plain-AOT, unchanged generated/loaded, and specialized generated/loaded order for every workload. Each cell retains seven alternating worker trial pairs of 20,000 complete operations. Report boot medians and spread across independent boot/load groups; within-boot trials are not independent image repetitions.

The matched native support kernel is the native baseline. Plain AOT contains AOT `ovl_fsync`, while the other targets may remain native; therefore generic-loaded versus specialized-loaded is the necessary specialization ablation. Timings are full application operation wall ns/op, including the application's byte checks and RPC scheduling. They are not pure function CPU cycles. The host remains shared and loaded. KVM waits for the repository's existing available-memory requirement rather than interrupting other work; waits are outside workload timing.

No cheap native PGO/BOLT control is available: `perf` and LLVM BOLT are absent from PATH, the retained native ELF has no relocation sections, and profile-use kernel preparation would require an additional kernel build. Superiority over optimized pristine native Linux is untested. Recorded source-compilation intervals and publish/detach intervals are preparation components; unmeasured cold extraction/packaging work must not be assigned zero cost.

## Results, limits and conclusion

The complete paired result table and fresh result review are pending. The separate selected-write/shared-sync/error diagnostic and settled-retirement observations are complete. The current result establishes trusted-tier automatic source specialization and finite scoped/restoration controls for the tested bodies. It does not establish verified static admission, static proof of the producer promises, unrestricted assumption invalidation, whole-image coverage, pristine-stock/PGO/BOLT superiority, or zero whole-operation overhead.

## Workspace interruption and recovery

At 2026-11-03 05:10:37 UTC the existing Workspace container was OOMKilled and automatically restarted at 05:10:39. UC1 did not restart the Workspace or host. Completed paired cycles 00, 01 and 02 retain complete exported results. Cycle 03 AOT was interrupted; its unexported timing prefix is excluded and its serial evidence is retained under `results/uc1-specialized/interruption-20261103T051037Z/`. The originating allocation is not established. The shared PVC, main checkout, pushed commits, frozen performance binary, images and prepared programs remain available. Missing labels are resumed with fresh guest staging, without replaying completed cycles. The pre/post-container epochs remain visible; no interrupted prefix becomes a complete sample. Coder SSH agent startup was still underway, so diagnostic access used kubectl-home exec into the same existing owning Workspace, not a new environment.

## Independent functional checks

`results/uc1-specialized/functional/checks/` uses the separate `probe-checks` binary with no timed trials. All generic/specialized cases pass real KVM. Selected writes change the shared file to v; the unselected peer reads v and restores u. Read/write preserve EFAULT and EBADF, local RPC preserves EFAULT and EPIPE, and metadata operations preserve ENOENT and EFAULT on both workers. The actual sync descriptor observes the same inode/device/PFN. The diagnostic retains TSC, reports no kernel fault markers, and returns to the original BPF object set by its five-second observation. [functional.csv](functional.csv) and [retirement.csv](retirement.csv) retain the extracts. These checks leave the frozen performance probe from `434615cd48` unchanged and do not add timed instrumentation.

## Completed matched-support control cohort

This cohort is complete: seven paired native-support/AOT boots, with the interrupted prefix retained separately. It is not the pristine-stock comparison. Each numeric latency below is the median of seven boot medians for worker a; the final column is the median of seven within-cycle specialized/generic ratios. Marginal medians cannot be divided to obtain that paired statistic under the observed host/load variation.

| Operation | Support-native ns/op | Plain AOT-image ns/op | Generic-loaded ns/op | Specialized-loaded ns/op | Paired specialized/generic [range] | Faster pairs |
|---|---:|---:|---:|---:|---:|---:|
| read | 287.35 | 383.05 | 435.88 | 274.99 | 0.9936 [0.6137, 2.0657] | 4/7 |
| write | 304.96 | 271.05 | 254.74 | 252.78 | 0.9967 [0.7036, 2.3519] | 4/7 |
| rpc | 121028.21 | 111490.23 | 129746.52 | 112285.81 | 0.8346 [0.3046, 1.2396] | 4/7 |
| stat | 388.80 | 387.79 | 387.69 | 386.93 | 1.0061 [0.9260, 1.0182] | 3/7 |
| sync | 87.40 | 86.74 | 86.62 | 86.03 | 0.9923 [0.9603, 1.4264] | 5/7 |

Full boot-median IQR/extrema and both workers are in [support-summary.csv](support-summary.csv); all paired ratios and pre/post-OOM strata are in [support-comparisons.csv](support-comparisons.csv). [support-results.csv](support-results.csv) retains each timed window and the excluded interruption row. [support-controls.csv](support-controls.csv) retains actual publish/detach intervals. The shared-host variation prevents interpreting marginal medians or isolated favorable pairs as a robust causal speedup. The stock comparison remains pending.

The normal verifier rejection is a native-instruction sequence for read/write/RPC/sync, and an incomplete native memory contract for do_getname in stat. Trusted logs additionally name incomplete rw_verify_area, put_pid and ovl_path_type contracts. These are compiler/contract boundaries, not scope-selection failures.
