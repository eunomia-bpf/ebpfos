# Real applications: use case 1 (report CS4)

The current approved task is nginx, Redis and PostgreSQL switching mid-run
per file, request and process. `application_cases.py prepare-switches` maps
the existing application bundle, exports the established workload launches
and records their actual selection boundaries. It runs no guest or transaction.
CORE supplies the per-object/per-task publication mechanism. Capability and
application integrity come first; performance is reported as measured.

The nginx baseline enables sendfile and serves tmpfs, so its expected file
operation is `shmem_file_operations.splice_read`, rather than the read_iter
used by the earlier pread experiment. Its master PID differs from the worker
tasks. Redis command scope needs command boundaries inside a connection;
PostgreSQL process scope needs the actual backend or WAL writer. Client PIDs
do not select server syscall paths. The preparation manifest records these
limits and the required same-process or same-filesystem peers explicitly.

The same driver now offers `switch-prepare` and `switch-run`. These use the
existing five-second warmups, thirty-second wrk/pgbench runs and one million
requests per Redis SET/GET test unchanged, with all three applications in one guest. Server
creation runs in a separate cgroup for each application; client PIDs stay
outside those groups. Independent warmups run in parallel, and a common
barrier starts clients after all warmups finish. PostgreSQL retains its
standard pg_amcheck before shutdown. Preparation and execution use distinct
run names so their input receipts remain immutable.

Without `--switch-package`, this is a concurrent control. With an existing
prepared package, the controller invokes the existing image-link after
clients start, holds the publication, then detaches while those clients
continue. `--switch-application` identifies the server cgroup. Snapshots
record client completion, process identities, server cgroup membership and
open descriptor targets around every transition; the existing loader reports
actual publication and restoration. Independent HTTP body and Redis retained
value probes run in parallel before, during and after publication; their raw
bytes and return codes stay. HTTP samples cover the unchanged zero-filled
benchmark index and a distinct nonzero peer file on the same filesystem.
They do not identify which nginx worker served each connection. These are sampled integrity controls, not byte
validation of every benchmark response. These controls add no binding mechanism.
The standard application metrics are diagnostic co-run observations, not the
frozen paired workload ratios. The existing CPU pinning and plain contention
recorder are reused, with host tracing and instruction sampling disabled.

File/socket creation choices persist on retained handles through detach.
The current isolation image disables the PLT prototype, whose io_uring control
exposes process/file-descriptor request context. Neither that control nor a
socket choice establishes a Redis command or HTTP request boundary here.
Per-file coexistence, request-boundary handoff, exercised version identity,
complete HTTP/Redis response-byte integrity and a real invariant-specialized body
remain separate evidence to complete. This controller must not promote its
cgroup lifecycle into those claims. The approved capability and target
numbers remain unchanged.

`perf-case-switch-original-control` reuses the existing original-body witness
producer after the shared image rebuild, then runs the concurrent control
and the same workload with a mid-run nginx cgroup publication. Its initial
input is the retained `shmem_file_splice_read` body, matching the prepared
sendfile/tmpfs path. This is an integration control with the unchanged source
body, not an invariant specialization or performance gain. Preparation waits
for the rebuilt image so its target bindings and constant-pool namespace
belong to that image. Actual engagement and the per-file/request claims still
require their own observations.

The policy experiments below are historical diagnostics. Their raw data,
commands and measured results stay; their candidate policies and an arbitrary
10% gain threshold do not define or block the approved function-body case.

## Database policy with a Redis peer

This earlier investigation sought a Native database policy gain with a Redis
peer. It supplies feasibility observations with their original limits, rather
than a prerequisite for the current case. The internal q2/q3 command names
select co-run and file-witness workloads; they are not the report's case numbers.

Use the same Native base, dataset and resource budgets for default, applicable
stock tuning and proposed-policy comparisons. A common hot component for
both applications and opposing global policies are no longer required by the
revised task. Preserve losing results and peer regressions.

The 2-million-record Native calibration uses 2 GiB guest RAM, 4 vCPUs,
64 MiB LevelDB cache and uncompressed 1,000-byte values. It completes
2 million successful reads in 280.73 s at 7,124.22 operations/s; actual YCSB
p99 is 5,517.31 us. Redis completes 12,041,482 requests at 200,690.86
operations/s and p99 0.391 ms, with zero terminal/connection errors.
The 60.23 s overlap covers 99.98% of Redis but 21.45% of the database run.
The database aggregate therefore mixes co-located and solo periods. At its
reported 60-second status, YCSB has 161,400 successful reads and cumulative
p99 13,959.17 us (2,690 reads per reported second). These are initial-window
diagnostics, not a paired policy comparison. This run calibrates duration
and cache pressure.
Database integrity scans report zero failed tables before and after.
An opt-in kernel profile will identify exercised shared paths during the
initial concurrent interval; QMP snapshots have no task attribution.

The result extract uses the whitespace-delimited YCSB histogram token
`99=` for p99. The previous word-boundary expression could match the suffix
of `99.99=`; all thirteen previously published database/peer p99 values are
re-extracted from retained logs. Derived historical baseline/diagnostic CSVs
predating this parser correction carry the old percentile; use the corrected
tracked extract or re-summarize the raw logs with the current driver.

Each completed run also extracts upstream application-series.csv. YCSB
status rows retain cumulative successful reads and cumulative p99; duplicate
reported seconds are retained with separate sample numbers. Redis JSON
Time-Serie rows retain each one-second bucket's count and p99. Application
elapsed clocks are separate, and must be aligned using process timing before
a phase comparison. A percentile of a later interval cannot be obtained by
subtracting cumulative percentiles, and bucket p99s cannot be averaged to
obtain a phase p99. Raw histograms/logs remain authoritative.

The first real overlap profile collects 2,368 RIPs over 60.1125 s:
917 default_idle, 387 user/unresolved, and 1,064 resolved non-idle kernel
samples. Leading resolved non-idle symbols are ___slab_alloc (57),
_raw_spin_lock_irqsave (54), __default_send_IPI_dest_field (43), and
tcp_recvmsg_locked (29). These are aggregate vCPU observations; they cannot
attribute either allocator/locking work to both applications or establish a
scoped scheduling policy. Reuse the existing off-path RSP task witness if a
selected component needs caller attribution. The host sampler consumes
0.16564 CPU seconds, excluding QEMU-side work and total workload perturbation.
All profiled throughput/latency remains diagnostic.

The current feasibility matrix runs Native default, Native 16 KiB device
readahead, the compiled image without a loaded proposal, and original/candidate
compiled proposals for the database cgroup. Each uses 2 million records and
2 million reads under the same 60-second Redis burst, host CPU mode, four
vCPUs and 2 GiB RAM. A database completion rate spanning the burst and later
solo work is a finite-workload metric, not a steady co-run rate. The per-application
series preserves the initial active interval separately.

For that fixed-read workload, let T_N, T_16, T_I, T_O, and T_C be database
completion times for those five arms. The candidate must speed up the loaded
original by more than T_O/T_N to beat default Native, and by more than T_O/T_16
to beat the existing tuning control. T_O/T_I measures the extra cost of the
original read-component replacement on the same compiled image; T_I/T_N
includes the rest of the compiled configuration. The policy effect is T_O/T_C.
These are distinct comparisons. One feasibility observation per arm cannot
establish their uncertainty or attribute a before/after change to one compiler
optimization. A final co-run comparison needs a common fully active measurement
window and repeated alternating pairs; if a fast arm ends before 60 seconds,
calibrate its fixed work budget before that cohort.

The matched Native feasibility observations use identical image/base artifact
attributes, database properties and worker script; launch differs only by the
device readahead write. Default 8192 KiB completes the database at 5,603.99
operations/s, p99 6,176.77 us and runtime 356.888 s; 16 KiB reaches 28,500.4
operations/s, p99 1,168.38 us and runtime 70.1744 s. Both remain active for the
whole initial 60-second Redis burst. At the reported 60-second status they have
164,578 versus 1,576,153 successful reads, with cumulative p99 12,787.71 versus
1,276.93 us. Redis also improves from 197,473.17 to 212,392.1 operations/s
and p99 0.415 to 0.319 ms. Errors/unanswered requests and failed integrity
tables are zero in both. This single pair demonstrates a strong existing
tuning alternative; it neither establishes uncertainty nor conflicting tenant
requirements. Independent loads produce slightly different SST layouts, retained
in raw disks and integrity logs. Candidate results must exceed this control,
not claim its approximately 5.09-fold completion-rate improvement as new code.

The compiled feasibility arms complete: original 5,550.94 operations/s
(p99 6,107.14 us), candidate 29,185.9 (p99 1,753.09 us), and image without a
proposal 5,995.57 (p99 5,894.14 us). Original/candidate each load one trusted
program, publish/restore one entry, and complete all 2 million reads with
zero errors and zero failed integrity tables. The candidate's completion
rate is 2.4% above Native 16 KiB, but its p99 is about 50% higher. In the
reported initial 60 seconds, candidate reads 1,608,898 keys (p99 2,004.99 us)
versus Native 16 KiB's 1,576,153 (p99 1,276.93 us). No stable all-metric gain
is established by this single observation. The original replacement costs
about 8.0% completion time against the unpublished compiled image; that
estimate also needs repetition. Candidate timed pgpgin is 13,760,056 KiB
versus Native 16 KiB's 6,526,092 KiB: the retained large asynchronous
read-ahead windows remain a concrete policy/tail-latency target. Any followup
must preserve Linux's existing writeback/locking handling and rollback state.

The first Native per-process pair clears the requested preliminary target:
original 5,811.8 operations/s and p99 6,025.22 us; candidate 31,338.7 and
1,699.84 us, with zero errors and failed integrity tables. Redis improves
from 203,457.72 to 211,727.99 operations/s and p99 0.359 to 0.335 ms.
The Native base and workload attributes match. Both programs execute in
the trusted tier. These are single observations, pending repeated pairs.
Against the stronger pre-open Native 16 KiB tuning, the candidate rate is
about 10% higher but its p99 remains higher (1,699.84 versus 1,168.38 us);
the existing tuning alternative and this tradeoff remain part of the result.

## Per-file database publication

Use LevelDB with upstream YCSB C, four client threads, on an ext4 data disk.
LevelDB 1.23's default 64-bit POSIX environment maps up to 1,000 SST files
and reads those mappings directly; a read_iter-only version will not cover
those reads. Preserve that application behavior and establish whether the
existing file-mapping/fault operations can carry the per-file policy. Record
vmstat and diskstats around the baseline to characterize page faults and I/O.
The optional --observe-files run captures the existing filemap-fault and
readahead tracepoints filtered to the data device, plus file inode names and
per-CPU trace loss statistics. It also saves Linux trace PID-to-TGID identities
and file inode/path snapshots before and after the run, so same-process file
activity can be distinguished from the separate peer process. Its rates go into
diagnostic.csv and include
observer overhead; they are excluded from the throughput/p99 comparison.
Check trace loss before interpreting an absent event.
The first candidate narrows ordinary mmap read-around to four pages (two
behind the fault, async mark at one page). It retains Linux's random/sequential
advice branches, huge-page handling, adaptive mmap-miss cutoff, demand-fault
path, error handling and locking. Only three policy expressions change; the
compiled original is the control. The retained adaptive cutoff could erase a
steady-state benefit; that outcome bounds this candidate rather than proving
that scope cannot help.

Compare with Native's existing device readahead setting of 16 KiB, applied
before files open, as the runnable tuning alternative; record the actual
setting in every guest. The tracked metrics also extract actual device readahead
and timed pgpgin, major-fault and file-refault deltas before integrity scans.
The device control also changes pread readahead, whereas this candidate changes
only the mapped-file normal read-around branch and retains asynchronous policy.
A benefit over default that the device control matches
is a policy benefit with file scope, not a new readahead algorithm. This kernel's
process_madvise_remote_valid accepts COLD, PAGEOUT, WILLNEED and COLLAPSE, so
remote MADV_RANDOM on an already-running unmodified database is not a supported
numerical baseline here. Any later application-assisted madvise comparison
must be labelled as an application change. Candidate compilation is dependency
work inside this case, with zero independent paper value. Once the shared
YCSB/memtier bundle is available, the witness action reuses the same LevelDB
runner for original/candidate load, cgroup publication and detach, with the
same-file-system peer and LevelDB integrity checks. Publication precedes client
startup in this dependency run. Per-file selection and updates while the
database stays open remain the case-study work.
The --cpu input records the runtime CPU mode; matched Native/compiled
comparisons use the same setting. The shared image's captured host mode is the
default. Disabled-PCID original/candidate trials both failed during kernel
initialization, before the loader; retain them as CPU-mode boot failures.
The current ptview header's four-level/no-PCID/one-mm-user prototype statement
is a runtime-owner question, not proof of multi-threaded per-file support.
The loader comes from tools.toolchain.path, the shared current-source builder;
old tree/toolchain folders may retain deleted pipeline/kernel paths.
The proposal compiler binds KOperations to Native BTF. For a compiled-image
load, prepare re-emits retained LLVM with tools.aot.bind_koperations and the
shared koperation-ids table for that target, preserving each arm's original
source-invariant options. Numeric Native IDs cannot be reused as AOT IDs.

Change a per-file readahead version while the database remains open and busy;
keep a second database's files on that SAME filesystem on the original
version. Compare throughput, YCSB READ p99, actual block I/O, errors and the
peer against Native and working fadvise/device controls. The runner calls sync and drops the guest page cache AFTER load and the
pre-run integrity scan, before starting the timed applications. This is one
cold start followed by normal warming, not an assertion that every operation
is cold; all arms use the same sequence and memory pressure. The dataset must
exceed the available page cache while LevelDB's own cache is fixed. Use the
same dataset, operation mix and budgets in every arm. Retain every run's logs, samples, results and integrity verdicts. The database
working disk is disposable scratch, recreated in place under the tree's
scratch/usecase-database directory and serialized across concurrent users.
Existing per-run raw disks remain preserved for the coordinator's um760 archive.

The required mechanism is a file-specific version and a live update of
already-open objects, with rollback; a cgroup-only helper replacement or
future-open-only factory rule does not establish this. Reuse CORE's existing
object/table version and transaction APIs. The shared tree currently configures
AUTOBIND and disables the legacy file_view_open implementation. Its table
changes feed page views (bpf_operations_visit_changes), and rule_tasks resolves
the outer task context with object=0 before binding a view. Thus the legacy
owner->bound cache and direct operations-map mutation are not evidence of a
supported file-specific mmap update in this configuration. The page-view
preparer copies the entire 4 KiB backing page; shadowing a mutable VMA would
snapshot its other fields and neighboring objects. The supported immutable
callback-page mechanism therefore does not establish per-VMA selection.
CORE owns the cold shared-data publication/lifetime route, including draining
in-flight callbacks and retaining old code. Its mmap write lock/TLB update
alone does not prove that a thread already in the old body has drained.
No new hot-path inode guard is proposed. Native default/advice, generic
compiled replacement and specialized replacement distinguish policy benefit
from compilation overhead. A failed load/publication remains incomplete,
not a measured zero cost or a speedup. An untimed witness must show the new
body on the already-open files used by timed operations and the old body on
peer files. Use object identity and a same-filesystem peer to distinguish
file selection
from cgroup selection. A selected/unselected pair in one process is one possible
untimed witness; choose the witness supported by the existing interface. Timing
runs close the observer. Throughput and p99 are independent-boot paired
results, including all reversals, not ratios of pooled medians.

Before and after the read-only run, `leveldb_integrity.cc` opens LevelDB with
its own paranoid checks and verifies every SST data block with LevelDB's
checksum-enabled iterator, across four workers. This uses LevelDB checksums,
not a project digest. YCSB must also report the requested successful INSERT and READ histogram
counts with no nonzero *-FAILED count. Its aggregate operations number
counts attempts, so that number alone cannot establish zero errors.
These are storage/application checks, not a proof of arbitrary kernel
correctness or a crash-durability claim. The checker can perform LevelDB's
ordinary recovery on open; retain its status and the disk. Separate images
for stock Linux are not created: the currently available matched Native
base must be labelled accurately, and CONFIGS owns any later stock-base run.

The database case executes its unchanged static YCSB binary from /data/ycsb,
on the same ext4 filesystem as /data/database. This supplies an unselected
executable file in the SAME process, with real file-backed faults through the
same callback family. The existing same-filesystem peer database remains a
separate control. Copying the application binary changes no kernel image or
application code. A cgroup-wide function replacement also reaches that
executable and therefore cannot pass this control as per-file publication.

The first cold publication witness can bind only already-open database
mappings, retain both versions through process exit, and report later mappings
that keep the original. General future-constructor coverage is a stated limit.
For an untimed mid-run witness, stock process_madvise(MADV_PAGEOUT) can request
eviction of the executable mapping so it faults again after publication; target a file-backed read-only data
segment without VM_EXEC for the normal read-around policy, because the
candidate retains Linux's separate VM_EXEC branch. Entry/binding identities
are still needed to establish code-version scope;
success and subsequent file-specific trace events must be observed. This
observer stays out of performance runs. The kernel owner supplies actual cold
publication/rollback and the existing per-VMA write-lock protocol; no in-body
file-identity test or mutable page shadow is introduced.

Execution tiers come from the loader's accepted bpf_prog_info output, kept
separate from the receipt's verdict labels. The current image loader requests
BPF_F_TRUSTED_KERNEL for every ordinary load; only its verify-only path asks
for a fresh proof. Earlier lifecycle extracts incorrectly reported the
receipt's verified label as a verified execution load. Retained logs show
trusted execution, flags 3072 and zero processed instructions for both Native
and compiled-image proposals. Corrected extracts report verified=0/trusted=1.
A fresh ordinary safety proof for these proposals remains unestablished;
publication, workload success and integrity checks are separate evidence.

## Reused sources and the deciding evidence

[Theseus section 7.1](https://www.yecl.org/publications/boos2020osdi.pdf)
selects live evolution from concrete historical needs and reports its stages.
The case must resolve an application requirement, not merely demonstrate a
swap. [cache_ext section 6.2](https://www.asafcidon.com/uploads/5/9/7/0/59701649/cache_ext.pdf)
already demonstrates tailored per-cgroup cache policies on LevelDB/YCSB C
and ripgrep. That is high overlap for a claim that per-cgroup policies alone
are new. Our evidence must identify the ordinary Linux component changed
without that policy-specific extension interface. cache_ext's separate
modified kernel is citation evidence here, not an unexecuted numerical
baseline on our different kernel.

[YCSB-cpp](https://github.com/ls4154/YCSB-cpp/tree/6c94fdb52350de66321ef5a8b529cf1b685e2338)
provides the LevelDB binding and HDR tail latency (microseconds).
[Redis memtier](https://github.com/redis/memtier_benchmark) provides the
multithreaded Redis workload and its own error/latency output. CORE owns the
shared static application build; no benchmark is reimplemented. The existing
fio result in `e4-policy/analysis.md` is process-scoped and uses separate
peer devices; its 0.269461 ratio does not answer Q3 or show an unaffected
same-filesystem peer.

The pinned memtier default SET/GET JSON omits the Errors field unless retry
statistics are enabled. Keep retries disabled and use its official
--failed-keys-file CSV for terminal reply failures, plus Connection Errors from
JSON; capture the warmup log too. A missing log is incomplete evidence, not zero
failures. Historical short-run metrics in application-results.csv have role
dependency_smoke; they establish workload execution and are excluded from the
paired performance claim.

The independent normal-verifier attempt rejects both current proposals:
the original reports an invalid variable offset on ptr_cpumask; the
candidate reports an untrusted_ptr_or_null memory access. Exporter exit zero
means the diagnostic attempt completed, not a proof admission. Both execution
experiments remain trusted. The Native same-process file witness captures
four executable-file faults and 45 database-file faults for one TGID, with
zero trace losses; publication to one file is still pending.

The next Native-only variant keeps four-page normal synchronous readaround,
sets its asynchronous mark size to zero, and skips the optional mmap async
continuation. It retains mmap_miss accounting and Linux's demand-fault,
locking, error, random/sequential advice and huge-page paths. It does not
clear readahead/writeback flags or change persistent ra_pages, so reverting
the function does not leave a changed base window behind. This addresses the
measured large async I/O and tail penalty without introducing a runtime test.
It uses the same proposal compiler in the same tree; separate policy inputs
keep queued readaround runs on their original version.

The live requirement is adjustment of already-open mappings. file_ra_state_init
(mm/readahead.c) copies the backing device's ra_pages into each file; the sysfs
read_ahead_kb store (mm/backing-dev.c) changes the backing device value. Thus a
late global setting reaches future opens, and does not itself replace the
stored state of an existing mapping. LevelDB's mmap environment closes its
original SST descriptor. Remote process_madvise accepts COLD, PAGEOUT,
WILLNEED and COLLAPSE here, excluding RANDOM. A before-open Native tuning is
therefore an offline alternative, while a real live comparison must observe
which existing and newly opened mappings change. Application-assisted advice
or ptrace is a separate alternative, not evidence that no alternative exists.
CORE's per-object publication is the route for applying ordinary function
versions to the active files without a new per-fault identity test.

Working-disk policy (coordinator, 2026-11-14 19:30 UTC): future runs use one
recreated working disk outside raw; it is scratch, not a retained result.
The prior per-run database.ext4 files remain untouched until the coordinator
moves published runs to the um760 archive. No kernel image or base is copied.
