# Upstream virtio-net under continuous HTTP and Redis: ten pairs per image

Question: measure the image driver against the retained different upstream
implementation while the same real applications keep running across
publication and rollback. This replaces the earlier before-only timing
interpretation of jobs2294/2295.

Setup: frozen c6426300d8 Native/AOT images; the existing v7.2-rc1 per-file
driver selection, image headers and data; two actual virtio NICs; four HTTP
clients on each NIC and four Redis writers plus replication; four vCPUs,
host pool0–3,2048MiB,30s per measured window. Jobs2324/2325 run sequentially,
each alternating image/upstream boot order across ten pairs. The image arm
uses the image driver. The upstream arm starts measuring after live; traffic
starts before cold loading and continues beyond rollback. Late completions
of every request issued in the window remain included. No pair was removed.

| Metric: median paired upstream/image ratio | Native | AOT |
| --- | ---: | ---: |
| Selected HTTP throughput | 0.982530 | 0.994968 |
| Peer HTTP throughput | 0.984988 | 0.991474 |
| Redis SET throughput | 0.984461 | 0.989753 |
| Selected HTTP p99 latency | 1.030183 | 0.992977 |
| Peer HTTP p99 latency | 1.025237 | 1.006332 |
| Redis p99 latency | 1.022590 | 1.003032 |

All40 arms and all20 pairs complete cleanly. Each upstream arm loads101
trusted programs, publishes/restores96 entries and6 operation maps, with
zero publication/restoration errors or pipeline findings. All measured
upstream timelines contain90 live bins (30s across three workload series),
plus the retained late-completion bins. Every upstream arm records positive
HTTP/Redis progress after rollback. Each of the40 arms checks4000 Redis
keys against both master and replica with zero mismatch; HTTP byte and
connection checks report zero errors. receipts.csv contains the20 full
upstream transaction projections, and their exact tx files are exported.

| Operational timing, median across10 upstream windows | Native | AOT |
| --- | ---: | ---: |
| Publication link-create syscall wall time | 17,765.3215ms | 52.595ms |
| Link-close syscall wall time | 0.006ms | 0.007ms |
| Selected HTTP maximum completion gap over full switching window | 237.8863ms | 219.3717ms |

These are separate observations. Publication includes entry preparation and
native stack scanning while other tasks continue;17.8s is not an all-CPU
stop duration. The response gap includes warmup, cold preparation, the live
window and rollback; it is not an isolated switching-only pause. strace
observes only the publisher's bpf/close calls and its wall times include
tracing and guest scheduling. Raw per-request timestamps and syscall logs
remain in the40 run directories. No isolated all-CPU pause was measured.

The throughput ratios show a small median cost on Native and near-image
throughput on AOT. Pair ranges in comparisons.csv include1; these data do
not establish a throughput improvement or isolate an upstream algorithm
effect from publication/JIT/dispatch costs. Host maximum load1 spans
5.82–9.58 Native and8.41–14.21 AOT; all per-arm observations and guest memory
are retained in host.csv/memory.csv. Run-queue wait was not recorded by this
driver runner and remains unknown.

Call-surface limit: three resident CPU-hotplug callbacks (virtnet_cpu_dead,
virtnet_cpu_online, virtnet_cpu_down_prep) have empty catalog entry bindings
and are marked table-only, so binding was not attempted. The other two are
virtio_net_driver_init and its init stub. Their Native ELF/BTF facts are in
../virtio-paired-20261123/binding-surface.csv. The packet-path replacement
does not establish replacement of the entire CPU-hotplug/initialization
surface or execution of every compiled helper.

All commands had successful CLI dry runs and invoke no make or compiler;
worker CC/LD/AR counts are0/0/0. Source24df2a0361 implements the windows;
19b59b108c only enables retirement of completed regenerable launch caches,
after raw serial/export/guest records were retained outside them. Full
objects were losslessly gzip-retained without changing decoded ELF bytes.
Kernel, Native, AOT, backend, verifier, JIT and application binaries were not
rebuilt or tuned. Report reader2329 consumes all40 arms. No paper edits.

The measured comparison is complete for this package and its declared
surface. Next is the upstream ext4 runtime under compilation and services,
followed by simultaneous image/upstream ext4 compositions on two cgroups.
