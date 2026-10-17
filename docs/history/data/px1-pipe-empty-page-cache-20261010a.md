# Empty pipe queues retain page ownership in their reuse caches

Recorded from `results/px1-pipe-empty-page-cache-20261010a/`. GCC/G++ 13.3.0/GNU ld 2.42 build a native observer/client. QEMU 8.2.2 runs four-vCPU/512-MiB KVM on Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC. This is native execution, with no BPF program or verifier result.

Fresh ordinary pipes receive small/full-page anonymous seed writes, optionally tee-duplicated. Different consumption orders leave the original page queued in an alias or cached in the pipe that consumed its final reference. An actual RCU grace period precedes later writes and complete drains. Mutex-held observations examine queues and both cache slots without adding a page reference; the original address is retained only as an integer for comparison with live owned pages. Read descriptors remain open through final observations.

The [cases, snapshots, histories and timings](px1-pipe-empty-page-cache-20261010a.cases.csv) show a shared release dropping its reference without caching, then the final consumer caching the page when a slot is available. Empty queues keep that owned storage across grace. Later writes reuse it only from the owning pipe and install fresh buffer lengths/flags; an earlier tee flag does not become the rewrite flag. Held alias seeds and all later histories/EOFs match. Cache pointers own storage independently of queued operation pointers.

Current assessment: the [producer analysis](../../../experiments/proto/archive/process-versions/pipe-empty-page-cache/analysis.md) and [empty-cache lesson](../../lessons/px1-empty-pipe-page-cache.md) identify reachable migration state omitted by queue traversal alone. No cache migration, concurrent user, eviction/full-cache pressure, file-backed case, code unload or compiled replacement executes. Grace/write timings include scheduling, allocation, instrumentation and retained watchdog/outliers; they establish no general pause bound, isolated reuse cost or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Young raw remains retained. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
