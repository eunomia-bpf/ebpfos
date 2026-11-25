# Quiet stock/Native/AOT timing preparation (RQ6/RQ2)

Coordinator2026-11-24 17:02 requests matching quiet windows after case3.
The earlier1395 stock cohort is a first look: it overlaps AOT census1331
and retains its load1 peak14.8. Its measurements stay in stock-linux-20261124/
results-1395 and are not renamed quiet. Earlier pair-only preparation stays
in pair-preparation.json and its original dry-run captures.

## Cohort and shared runner

Config.json contains four actual commands for nginx,PostgreSQL,Redis and
libbpf. Each runs ten stock→Native→AOT cycles,30 arms per command,120 arms
over the table. No unrelated will job runs during these windows. The groups
holding stream discovery and retirement work stay paused, and only the
selected table job is started after the actual case3 qualifications and40
clean timed arms. No automatic queue gate or host-load threshold is added.

The existing applications.py and compilation.py implement the triple order;
the same execute/guest/pinning/observer paths stage and run every arm. The
old default Native/AOT pair mode and single-image mode remain available.
Workloads,2GiB/four vCPUs,CPU0–3 pinning,5s service warmup,30s wrk/pgbench
windows,one million Redis SET/GET requests,ten cycles and compiler-j4 remain
as before. The separate ext4 Native within-boot command remains eleven30s
segments/ten updates with held references; it is not included in the120-arm
three-kernel application table.

Every arm retains actual kernel path/size/mtime,command/export/serial/output,
pinning,host load stream,vCPU schedstat wait deltas,guest CPU counters,
metrics and system release/cmdline/modules/mitigations/read errors. System
description runs outside the workload window for all three kernels. A
failed read,failed arm or partial cycle stays in the raw record; a completed
triple's ratios never replace any arm's absolute values. Requested c642
config metadata is distinguished from actual stock release/boot path.

Applications record the direct value ratios AOT/stock,Native/stock,AOT/Native
for every metric and cycle,with their medians/minima/maxima. Thus a throughput
ratio above1 means greater throughput,a latency/wall-time ratio above1 means
longer time. The historical cost_ratio column retains its original meaning
for the Native/AOT pair; the three explicitly named value ratios carry the
requested comparison. The compiler reader similarly joins the three wall
times by cycle. All arms remain in raw/cycle directories and output CSVs.

## A neighbour guest inside the item 26 window

The item 26 plan assumes no unrelated will job runs during the window
("No unrelated will job runs during these windows", above), and
`shared_lane_protocol` says USECASE starts no guest while `quiet.lock` exists.
One did: USECASE job 1638, its own kvm guest (`application_cases.py
--build-workload libbpf --scope-from-start`, 4 GiB), started 2026-11-25 05:06
and was still running through 1627's tail and 1628 Redis. Both jobs share the
kvm group's two slots.

The damage is measurable, not a caution:

| cohort | host window per arm | per-vCPU runqueue wait |
|---|---|---|
| nginx, clean cycle 5 | 36.1 s | 2,574 ms total |
| PostgreSQL, clean cycle 6 | 38.6 s | 2,408 ms total |
| Redis, cycle 0 stock | **542.5 s** | **1,053,355 ms total** (263 s per vCPU) |

So Redis's window stretched fifteenfold and each vCPU spent about 263 s of it
in runqueue wait, against roughly 2.5 s in the clean cohorts. Its cycle-0
numbers are therefore starving, not slow: `redis.set` 4,062.56 and
`redis.get` 3,479.11 requests/s on stock, against the published 1952 cohort's
34,658–111,000 on our own kernels, with the same command.

Consequences recorded:

- nginx (1626, 04:21-04:42) finished before 1638 started; unaffected.
- PostgreSQL (1627, 04:43-05:05) overlapped 1638 only near its end; its
  six-clean-cycle restriction (all three arms under 4 s of vCPU wait, windows
  ~36-39 s) removes those cycles from the restricted read.
- Redis (1628, from 05:06) overlaps 1638 throughout and must be re-run once
  1638 has ended, with the same command and the same 2 GiB/four-vCPU
  settings. Its current numbers are retained raw, not reported as a ratio.
  Measured on its first completed cycle: every arm ran a 543-607 s window
  with 1,053-1,199 s of vCPU wait, and the three arms' `redis.set` rates fell
  together to 3,699-4,199 against the published cohort's 34,658-111,000.
  One cycle took about 24 minutes, so ten cycles would need four hours.

  Once 1638 ended at ~05:44 the same cohort recovered on its own: cycle 2
  ran 70.6-72.3 s windows with 5.1-5.2 s of wait and 27,725 `redis.set`
  requests/s on stock. Note that a Redis arm is legitimately longer than an
  nginx one: it issues one million SET and one million GET with
  `redis-benchmark`, where nginx is a 30 s timer, so a 70 s window is normal
  for Redis and only the wait column distinguishes a quiet arm from a
  starved one. USECASE 1638 ran 05:06:30-05:40:26, so cycle 1 is mixed
  (stock starved at 340 s during the neighbour, native/AoT already clean at
  75 s after it) and cycle 2, whose stock arm finished after the kill, is the
  first clean one. Each arm's own wait value decides, not its cycle number.
- The libbpf compilation (1629) will also overlap 1638. Its reference
  behaviour is a 6.2 s median wall time with a 5.94-6.43 s spread over ten
  native arms in the retained stock-compilation run, so an arm stretched by
  host contention is visible directly in `wall_ns`; that column decides
  whether each cycle counts.

Nothing here changes a frozen setting; the neighbour is a scheduling fact, not
a configuration choice.

## Configuration difference behind the item 26 table

The item 26 triples compare three configured systems, not three builds of one.
`stock.config` is the configuration member of the same Ubuntu mainline
v7.1.8-070108 package whose `stock.vmlinuz` the stock arms boot; the c642
column is `inputs/kernel.config`, the config the realtime runner records and
both images boot. 724 options are recorded in both configs and every one of
them differs; 9,622 more exist in only one config and stay `absent`, never
converted to `n`. The table below lists the options that can move an
application measurement.


### Tick and preemption

| option | c642 Native/AOT | stock 7.1.8-070108 |
|---|---|---|
| `CONFIG_HZ` | 1000 | 1000 |
| `CONFIG_HZ_PERIODIC` | y | n |
| `CONFIG_NO_HZ` | n | y |
| `CONFIG_NO_HZ_FULL` | n | y |
| `CONFIG_PREEMPT` | n | n |
| `CONFIG_PREEMPT_DYNAMIC` | n | y |
| `CONFIG_PREEMPT_LAZY` | y | y |

### CPU count, topology, scheduler

| option | c642 Native/AOT | stock 7.1.8-070108 |
|---|---|---|
| `CONFIG_NR_CPUS` | 8 | 8192 |
| `CONFIG_MAXSMP` | n | y |
| `CONFIG_NUMA` | n | y |
| `CONFIG_SCHED_CLASS_EXT` | n | y |
| `CONFIG_SCHEDSTATS` | n | y |
| `CONFIG_SCHED_AUTOGROUP` | n | y |
| `CONFIG_CGROUP_SCHED` | n | y |

### Hypervisor and mitigations

| option | c642 Native/AOT | stock 7.1.8-070108 |
|---|---|---|
| `CONFIG_HYPERVISOR_GUEST` | n | y |
| `CONFIG_CPU_MITIGATIONS` | n | y |
| `CONFIG_TRANSPARENT_HUGEPAGE` | n | y |

### Memory management

| option | c642 Native/AOT | stock 7.1.8-070108 |
|---|---|---|
| `CONFIG_COMPACTION` | n | y |
| `CONFIG_SLUB_TINY` | y | n |

### Container and cgroup facilities

| option | c642 Native/AOT | stock 7.1.8-070108 |
|---|---|---|
| `CONFIG_CGROUP_BPF` | n | y |
| `CONFIG_CGROUP_CPUACCT` | n | y |
| `CONFIG_BLK_CGROUP` | n | y |

### Networking

| option | c642 Native/AOT | stock 7.1.8-070108 |
|---|---|---|
| `CONFIG_NET_SCHED` | n | y |
| `CONFIG_BQL` | n | y |
| `CONFIG_BRIDGE` | n | m |

### Virtio and filesystems

| option | c642 Native/AOT | stock 7.1.8-070108 |
|---|---|---|
| `CONFIG_VIRTIO_PCI_LEGACY` | n | y |
| `CONFIG_VIRTIO_BALLOON` | n | y |
| `CONFIG_VIRTIO_MMIO` | n | y |
| `CONFIG_OVERLAY_FS` | y | m |
| `CONFIG_FUSE_FS` | n | y |

### Tracing, BPF and modules

| option | c642 Native/AOT | stock 7.1.8-070108 |
|---|---|---|
| `CONFIG_FUNCTION_TRACER` | n | y |
| `CONFIG_UPROBE_EVENTS` | n | y |
| `CONFIG_BPF_LSM` | n | y |
| `CONFIG_MODULE_UNLOAD` | n | y |
| `CONFIG_MODULE_SIG` | n | y |

### Toolchain

| option | c642 Native/AOT | stock 7.1.8-070108 |
|---|---|---|
| `CONFIG_CC_VERSION_TEXT` | Ubuntu clang version 18.1.3 (1ubuntu1) | x86_64-linux-gnu-gcc-15 (Ubuntu 15.2.0-12ubuntu1) 15.2.0 |
| `CONFIG_DEBUG_INFO_DWARF5` | n | y |

Reading the table: stock is a general distribution kernel (8,192 possible
CPUs, NUMA, scheduler statistics, cgroups, network shaping, tracing, module
signature checks, paravirtual guest support, mitigations on), ours is a
minimal one (8 CPUs, `SLUB_TINY`, `HZ_PERIODIC`, paravirtual support compiled
out). The compiler differs too (Clang 18.1.3 against GCC 15.2.0).

Two consequences are already visible in the triples and are recorded with the
numbers rather than hidden:

- Native reports zero steal time because `PARAVIRT_TIME_ACCOUNTING` is gated
  off by `HYPERVISOR_GUEST=n`, not because no vCPU time was stolen. A steal
  figure compares only within one hypervisor block.
- The stock kernel is a slightly different upstream revision with different
  timer and scheduler machinery, so a stock/Native ratio mixes "our compiled
  image costs X" with "an Ubuntu distribution kernel configured differently
  costs Y". No ratio here is an isolated compiler or verifier cost.

Source files: `experiments/eval/stock-linux-20261124/stock.config`,
`paravirt-config-differences.{csv,md}` and this table's selections; the full
724-row difference is `config-differences.csv` beside them.

## Separate stock input, unchanged c642 outputs

Job1407 returns0,reading the same pinned official Ubuntu mainline package
as1395 and retaining only its17,478,144B boot member as inputs/stock.vmlinuz.
The matching519,169B overlay.ko already exists under inputs/stock-modules;
only stock compilation arms load it, before their unchanged data-disk setup.
No stock source/build tree is created,no kernel/module is compiled,and the
Native/AOT c642 slots are not swapped. Stock-input-1407 records the actual
four input paths and the official package member. This follows the17:02
clarification: the stock binary is a baseline input,beside the one c642
Native/AOT built set. It supersedes the historical single-slot run plan for
future measurements. Earlier slot restoration receipts remain unchanged.

## Focused preparation evidence and limits

All four triple command previews return0,including application Bash syntax.
Host control1406 passes the existing measurement test node in3.807s,including
stock input staging without modifying the Native slot,stock-only module/
boot selection,the six-arm/two-cycle order fixture,and the three ratio
fields. No new test node is added. Misnamed invocation1405 fails before any
test runs; its error and corrected1406 result are both retained in controls/.
These host fixtures and previews establish no KVM timing result.

Current new triple guests0,image CC/LD/AR0/0/0,producer0. The old config
comparison and actual per-arm runtime state remain part of the stock
comparison's interpretation. No quietness or isolated compiler cost is
inferred from this preparation. Next: read actual case3 results,then execute
the120-arm table alone and publish all three requested ratios per metric.
Frozen settings,paper and design files stay unchanged.

Final source control1408 on244974a177 returns0 in3.373s after adding the
stock error-counter summary control. It repeats the same existing test node,
adds no node,and retains the earlier1406 pass and1405 invocation error.
All evidence is under controls/1408. Triple KVM arms remain0; this is host
preparation,not a result for any kernel or application.

## Two will lanes and the requested quiet marker

Coordinator19:32 assigns case2 agent loop,case5 and W2/W3 to USECASE.
VERIFY keeps case3 timed arms,item26 triples,retirement,W1 and item21.
The planned timed commands now pass --quiet-lock with the shared path
/workspaces/.agent-state/coordinator/quiet.lock. The common CLI wrapper
creates the marker exclusively on entry,records its owner PID/program,
and removes it on normal return,exception or handled SIGTERM. Dry-run/help
creates no marker. The guest compilation payload remains independent of
host tools and does not acquire another marker. No image pipeline or
queue dispatch policy changes.

Host node1424 passes in3.740s,testing normal/exception removal and dry-run
absence; four triple command/shell previews return0. Actual timed guests
remain0. The case3 complete-command preview records missing
raw/final-real-components/loop/candidate/files.json while producer1400
still runs; no placeholder package supplies that missing input.

Before actual timing,finish already active functional guests and heavy host
work,then own the marker for the whole timed invocation. USECASE starts no
new guest/heavy host work during VERIFY's quiet window. A SIGKILL cannot
run cleanup; an orphaned marker's PID identifies the stopped owner for
manual recovery. No host-load threshold or new compiled-function gate is
introduced. Workload parameters and the frozen paper remain unchanged.

Priority after case3 is USECASE's case2 agent loop,then this item26 table,
as specified19:15 and the19:32 task split. Release the marker after case3
and publish its actual result/handoff before starting the triple table.
VERIFY's remaining functional repetitions or source preparation may run
outside another lane's timed window. No case2 or case5 guest is duplicated.
