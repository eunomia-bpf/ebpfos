# Replacing an empty pipe ring preserves separately owned cached pages

Recorded from `results/px1-pipe-ring-resize-cache-20261010a/`. GCC/G++ 13.3.0/GNU ld 2.42 builds a native module/C++ client; QEMU 8.2.2 runs four-vCPU/512-MiB KVM on Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC. No BPF program or verifier load executes.

Fresh ordinary pipes consume one/two full anonymous pages, then resize their empty buffer ring to the same size, shrink it, grow it, or shrink then grow. Mutex-held snapshots observe live ring addresses, queue/operations fields, both page-cache slots and reference ownership. Native `synchronize_rcu` precedes a later write and complete drain. The observer retains integer page IDs without adding references or dereferencing saved addresses; original pages remain owned by queue/cache/reuse throughout comparisons.

The [cases, snapshots, histories and timing](px1-pipe-ring-resize-cache-20261010a.cases.csv) show every measured resize replacing the ring, including same-size requests, while preserving cached-page identity, order and ownership. A one-slot ring can coexist with both cache slots populated. Grace changes neither; the next write consumes the first cached page into a fresh buffer while leaving any second cached page intact. Every returned history and EOF agrees. Current ring slots with null operations do not establish absence of owned pages or callback targets elsewhere.

Exact serial reassembly records retain mouse/keyboard/watchdog and TSC-instability insertions; raw remains unchanged. See the [serial lesson](../../lessons/interleaved-serial-records.md). Measurements use kernel/user monotonic clocks, but ordered timestamps and retained clock notices establish no timing accuracy or general latency bound.

Current assessment: the [producer analysis](../../../experiments/proto/archive/process-versions/pipe-ring-resize-cache/analysis.md) and [ring/cache lesson](../../lessons/px1-pipe-ring-resize-preserves-cache.md) distinguish child-array replacement from all state reachable through the parent object. This sequential native control tests no occupied/failed resize, resource pressure, concurrent users, BTF layout migration, compiled switch or code retirement. There is no isolated resize cost or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Young raw remains retained. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
