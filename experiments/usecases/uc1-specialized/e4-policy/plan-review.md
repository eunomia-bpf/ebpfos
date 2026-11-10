# Plan review

Fresh read-only reviewer e4_plan_review admits this as decisive with limits. Sparse prefetch may hide synchronous latency but need not reduce I/Os against FADV_RANDOM. Count sectors and requests separately and include speculative tail. Disable fio's implicit advice, run RANDOM explicitly, use a random peer to expose accidental global selection, and report guest device rather than physical-media counts. Existing force_page_cache_ra handles EOF/locking, so add no guard. Retained old support versus fresh O2 stock would not isolate support cost; use the matched requested driver-enabled configuration instead. Publisher receipts alone do not prove changed-body execution.

Implementation follow-up caught waitpid(-1) potentially reaping the publication owner and misattributing it to the peer. Before any boot, use explicit fio PIDs with WNOHANG and100us polling; fio's own runtime is reported separately. Fio source confirms the stride, advice and byte counts. Add an untimed support observation using existing native __x64_sys_pread64 function tracing and the existing readahead event, correlating sparse requests between demand calls by PID. Index sequences alone are insufficient because demand-only reads also visit the same indices. Timed boots remain untraced; an unavailable observation is a limitation, not an admission gate.

Stock storage preflight1 stopped before fio: olddefconfig dropped VIRTIO_PCI/BLK under the retained VIRTIO_MENU=n. Its raw boot is retained separately. A module-only repair was considered, but unmodified Linux makes VIRTIO_ANCHOR built-in and the existing core lacks those exports. Do not substitute a modified driver or call that image stock. Stop only this experiment's obsolete support build, retain its objects, enable the existing VIRTIO_MENU for both ordinary cached builds, then repeat preflight. This is a transport setup correction; no policy, metric or production rule changes.

Before any fio run, debugfs showed that mke2fs -d had represented the all-zero payload with zero allocated blocks. Replace the fixture with deterministic nonzero0x5a data and retain its inode/extents observation. No workload timing used the sparse fixture. The already-running setup may finish its original data preparation; rerun the committed assets phase after it terminates, before preflight2 or measurement. This changes the fixture to the intended allocated file, not a measured workload or acceptance condition.

Baseline correction before retaining a main matrix: both minimal kernels set CONFIG_ADVISE_SYSCALLS=n; fio did not propagate the unsupported advice as an IO error. Retain the interrupted advice-requested prefix as an invalid tuned-control setup. Replace the unavailable FADV_RANDOM arm with the existing vda read_ahead_kb=0 setting, discovered/restored against its original value. Keep vdb unchanged and disable fio advice in every arm. Repeat the full five-pair matrix on the same allocated file and fio binary. The claim is against the working tested stock knobs, not an exhaustive userspace explicit-prefetch baseline. No kernel or policy-body change is needed for this correction.

## Current compiled-image continuation review

Fresh read-only reviewer policy_current_review admits the node-local fixture,
five alternating stock/compiled boot pairs, and shared baseline build seeded
from existing Native products with independent inodes. Standard Kbuild owns
source/config/command changes. Keep every pair and measure peer latency.
Two implementation defects were repaired before execution: propagate actual
fio child and publication-owner restoration failures, and retain actual AOT
link, ordinary compilation and BPF optimization/codegen recipes separately.
The ordinary config uses -Os/full Clang LTO; BPF has its own default<O2> stage.
The current AOT image was produced by job224 (steps-isolation-final-20261109),
not the subsequently refreshed Native-only configuration timestamp. Preserve
its producer request/log references with the final build-conditions report.
The existing cgroup binding selects a process reading its file. Independent
selection between two files in the same process remains outside this cohort.

Stock setup attempt1 (job230) compiled the policy package but stopped before
any boot: git archive retained August source times, older than November's
seeded resolve_btfids/libbpf archive and installed headers. The stock main.c
therefore saw an inherited project libbpf header and failed compilation. Keep
the failed log. On adoption, timestamp only source files whose bytes differ
from the Native source used to seed the products. Equal source times remain;
ordinary Kbuild rebuilds the changed prerequisites, without cleaning outputs,
source edits, compiler flags or a kernel-admission check. Repeat setup and
both real preflight boots before collecting the fixed five-pair matrix.

Setup attempt2 (job233) built upstream stock in234s and ran its two fio cells.
Stock .config retains -Os/full Clang LTO. The generated diff drops project
BPF_STACK_SHIFT/EBPFOS options and records PAHOLE_VERSION125 versus131.
The compiled-image observer stopped before the controller because
FUNCTION_TRACER=n makes set_ftrace_filter unavailable. Keep that raw boot;
record optional trace setup status and continue the actual workload, as the
original plan already specifies for an unavailable observer.

The stock preflight exposed a correctness defect: the second cell read zero
device sectors. Both ordinary configs disable PROC_SYSCTL, so the existing
unchecked drop_caches write could not clear cache. Treat every timing in this
preflight as invalid for the cold workload. Replace the ineffective action
with sync and unmount/remount of both read-only ext4 mounts before each cell,
propagating syscall failures; mounted block devices and fio inputs stay the
same. This destroys the old file page caches without changing either kernel
configuration. Repeat both preflight boots and then the entire main matrix.
Keep separate timestamped preflight folders instead of overwriting attempts.
