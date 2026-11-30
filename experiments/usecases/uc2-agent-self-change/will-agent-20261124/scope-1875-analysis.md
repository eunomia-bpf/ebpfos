# Proposal 1875 per scope in one boot

Question: can the Linux and LLVM builds use proposal 1875 while the npm
suite uses the original kernel function in the same boot?

Setup: kernel c6426300d8, existing Native image and original 1875 package;
no kernel/image/Native compilation. Existing Linux 7.1.8 tinyconfig plus
make -j4 vmlinux, LLVM 23.1.6 Release LLVMCore with four jobs, and npm
9.2.0 tests under node 18.19.1 (--no-coverage --jobs=4). The same three
read-only workload disks serve both phases. All three workloads start
together in each phase, first original and then split, with fresh writable
overlays and the same cgroup paths. Split publishes only for Linux and
LLVM; npm stays in its sibling cgroup on the original. Each publisher
holds the version through its child's completion and records restoration.

One boot, one original/split pair, four vCPUs, 12288 MiB (the sum of the
prior individual 2048/6144/4096 MiB guest allocations), ordinary shared host
load. This is a concurrent-workload comparison; the earlier separate
workload medians (-1.573127 s Linux, -40.947779 s LLVM, +19.159 s npm)
remain separate. Phase order and warmed caches may affect this one pair.
Every measured value and status will be reported; no decision predicate.

Host preparation on 8621168d9b: all seven generated shells parse; staged
files and three retained workload disks are present. This preparation
starts no guest and compiles nothing. Actual execution results pending.


Queued execution: 2923/trial1796036598558005871, actual kvm/VERIFY
request and live queue command checked. Start 2026-11-30 11:03:19 UTC;
16 GiB memory reference and prlimit AS 24 GiB. At selection there is one
actual QEMU process, recorded pinning and a growing host-contention trace;
no terminal receipt or exported workload timing yet. The original/split
pair is a new concurrent setup, not a repeat of the prior separate-workload
cohorts. Request and selection records are adjacent to this report.


## Next scheduler use case: source-grounded preparation

The [disable commit](https://linux.googlesource.com/linux/kernel/git/torvalds/linux/+/4f70f106bca1a56bd66d00830ac91680bd754974%5E%21/)
turns NEXT_BUDDY off globally. The [upstream regression thread](https://lore-kernel.gnuweeb.org/lkml/176339661525.498.7070393041762616565.tip-bot2@tip-bot2/T/)
reports nginx at 200/1000 connections improving 17.54%/20.41%, while
pgbench scale 1 with 1000 read-only clients loses 11.37% versus 6.18;
disabling both original patches gives +0.48% for that pgbench row. These
are upstream Arm measurements, not predictions for this Workspace.
Nginx and PostgreSQL are both already available here, so they provide the
first real-application pair after 2923: global off, global on, and nginx-on
with PostgreSQL-default in one boot, each reported independently.

Frozen source has NEXT_BUDDY=false, with its deciding predicate inside
wakeup_preempt_fair (fair.c:9149). Its feature-on replacement can change
that predicate through the existing single-component producer, preserving
the remaining function and helpers. Scope follows the executing task;
server and client membership must be recorded with the runtime publication.
No scheduler component has been compiled or measured in this preparation.

The [Red Hat report](https://developers.redhat.com/articles/2026/08/04/mitigate-newidle-linux-kernel-scheduler-regression)
identifies NI_RANDOM-dependent CockroachDB throughput loss up to 93% on
large multi-NUMA systems. Small single-NUMA systems were mostly unaffected.
Frozen source has NI_RANDOM=true in sched_balance_newidle (fair.c:13257),
so this is a separate feature-off specialization; the reported multi-NUMA
failure is not asserted for our four-vCPU KVM setup. No local NI_RANDOM
performance measurement exists yet.
