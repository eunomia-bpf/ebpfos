# Real applications: Q2 and Q3

These are two separate hypotheses under the existing per-process/per-file
kernel question. They retain the whole-OS composition story. Application
startup and baseline integration are dependency work, with no independent
scientific result. `application_cases.py` currently runs this dependency;
it publishes no policy and cannot establish a scoped gain.

## Q2: conflicting tenant requirements

Run Redis under memtier and LevelDB under YCSB C concurrently, in separate
cgroups, on the one isolation image and its Native base. The hypothesis is
that two application-specific versions of the SAME exercised component can
improve their respective throughput/p99 tradeoff beyond one global version.
The matrix is Native default, Native with the applicable existing controls,
global version A, global version B, and simultaneous scoped A/B. Keep resource
budgets, requests, persistent data, CPU placement and client settings equal.
Compare each application separately; no weighted combined score. Retain a
version that loses, and all reversals. If both globally applied versions help
both applications equally, that does not establish the proposed conflict.

Component selection remains OPEN until the real baseline shows a shared hot
path and an actual conflict. Redis memory-only GET/SET does not establish
readahead engagement. Scheduler candidates additionally need caller/task
scope evidence: the waker's current cgroup cannot stand in for the scheduled
application. Existing nice/affinity/cgroup controls must be compared where
available, so replacing a knob does not become a novelty claim. Application
availability alone does not admit a scientifically empty policy swap.

## Q3: database files with a different read policy

Use LevelDB with upstream YCSB C, four client threads, on an ext4 data disk.
Change a per-file readahead version while the database remains open and busy;
keep a second database's files on that SAME filesystem on the original
version. Compare throughput, YCSB READ p99, actual block I/O, errors and the
peer against Native and working fadvise/device controls. The runner calls sync and drops the guest page cache AFTER load and the
pre-run integrity scan, before starting the timed applications. This is one
cold start followed by normal warming, not an assertion that every operation
is cold; all arms use the same sequence and memory pressure. The dataset must
exceed the available page cache while LevelDB's own cache is fixed. Use the
same dataset, operation mix and budgets in every arm. Preserve all raw disks.

The required mechanism is a file-specific version and a live update of
already-open objects, with rollback; a cgroup-only helper replacement or
future-open-only factory rule does not establish this. Reuse CORE's existing
object/table version and transaction APIs. CORE has the exact API question;
no new runtime selection check is proposed. Native default/advice, generic
compiled replacement and specialized replacement distinguish policy benefit
from compilation overhead. A failed load/publication remains incomplete,
not a measured zero cost or a speedup. An untimed witness must show the new
body on the already-open files used by timed operations and the old body on
peer files. Include a selected/unselected pair in the same process on the
same filesystem, so cgroup selection alone cannot impersonate file scope; timing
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
