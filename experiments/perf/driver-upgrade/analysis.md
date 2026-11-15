# CS2 driver live upgrade: workload readiness

## Question and current result

Can the existing isolation image sustain continuing application traffic over
actual virtio devices, with an application oracle suitable for a later
per-device driver transaction? Yes for the network baseline. The three queued
KVM runs below completed with zero worker errors, zero HTTP connection identity
changes, zero replication resynchronizations and 4,000 exact Redis key/value
checks each. **No driver upgrade or rollback was executed.** Pause, throughput
dip across a switch, ring-state carry and per-device version isolation remain
unmeasured. These are preparation results, not the completed CS2 case study.

## Setup and execution

[network.py](network.py) uses the shared guest/input recorder and the existing
static nginx/Redis applications. The CLI and recorded launch file are the
configuration: four guest vCPUs, 2 GiB RAM, 30 seconds after a 13-party start
barrier, two virtio-net-pci devices, eight persistent HTTP connections (four per
device), four persistent Redis SET writers, and a host Redis replica whose
replication connection crosses the selected NIC. QEMU, the host replica and
Python clients inherit the shared host CPU pool 0-3; this is not exclusive CPU
reservation or one pinned host core per vCPU. HTTP serves a checked 4 KiB body.
Each writer retains the last value for 1,000 private keys and performs WAIT on
its own connection before master/replica data comparison.

The selected NIC is PCI 0000:00:03.0/virtio0, MAC 52:54:00:71:00:01; the peer
is PCI 0000:00:04.0/virtio1, MAC 52:54:00:72:00:01. Both resolve to virtio_net.
Before/after device identities match, RX/TX packet deltas are positive, and all
RX/TX dropped/error deltas are zero. Each guest reports TSC before and after.
Kernel pin is 0c66f6c822; the existing Native image is 5,006,336 bytes and AOT
6,255,616 bytes, unchanged from the completed Q5 cohort. Per-run inputs.json
records artifact paths, sizes and mtimes; guest-command.json.gz records QEMU.
No kernel, image or base was copied or rebuilt.

Jobs 906 and 907 used af4d11d4f6. Independent source review led to 49036f4d76:
require complete MGET array cardinality and retain each worker's timings/errors
and expected values before final validation. Job 908 exercised that revision;
all twelve compressed worker records agree with completion totals. Jobs 906/907
retain the earlier oracle, which did not explicitly check MGET array cardinality.
Job 908 executed the stronger oracle. Final MGET reply values were not separately
archived: exact equality was checked during execution, while offline review can
recompute worker/timing summaries and inspect receipts, not replay every final
master/replica byte comparison. The workload and guest launch are unchanged. Every run used the official committed tree
pipeline, kvm group, 8 GiB budget, with a dry-run first and sequential dependencies.

## Results

Rates count completions inside the 30-second measurement interval. Each run
also retains twelve requests completing in the drain interval. Maximum gap is
between responses on one continuing client, including host scheduling; it is
not a measured driver-upgrade pause.

| Job / image | Selected HTTP ops/s | Peer HTTP ops/s | Redis SET ops/s | Largest response gap, ms |
|---|---:|---:|---:|---:|
| 906 / Native | 3368.27 | 3332.83 | 4121.43 | 8.88 |
| 907 / AOT | 3240.23 | 3209.80 | 3991.43 | 9.15 |
| 908 / AOT, durable worker records | 3103.33 | 3122.07 | 3946.80 | 43.50 |

The full nine rows are in [results.csv](results.csv). Raw data remains at
`/workspaces/store/trees/edit-loop-native/raw/driver-upgrade/20261114-cs2-net-{native-v1,aot-v1,aot-v2}/`.
The first Native/AOT observations give throughput-cost ratios 1.040, 1.038 and
1.033 respectively, but are a single preparation pair with host client work in
the same CPU pool. They establish neither a repeatable overhead estimate nor a
compiler effect. The ten-pair Q5 results remain the steady-state comparison.
The 43.50 ms peer gap in job 908 is retained; no switch occurred in that run.

## Runtime integration boundary

Jobs 964/965 repeated the existing readiness workload with `pcid=off` on the
restored isolation configuration, as a CPU-feature-disabled diagnostic. Both
passed: twelve continuing clients, eight stable HTTP connection identities,
4,000 checked keys with zero mismatches, zero replication resynchronizations,
and zero NIC drops or errors. Each run retains twelve drain completions;
the rates below sum only timeline rows marked `measurement`.

| Job / image | Selected HTTP ops/s | Peer HTTP ops/s | Redis SET ops/s | Largest response gap, ms |
|---|---:|---:|---:|---:|
| 964 / Native, PCID disabled | 3355.13 | 3337.37 | 4115.53 | 53.45 |
| 965 / AOT, PCID disabled | 3132.37 | 3159.20 | 3927.97 | 35.37 |

Raw records stay at `raw/driver-upgrade/20261115-restored-feature-disabled-{native,aot}/`
in the shared tree. Worker source was 8ec3d28032, kernel checkout 139a27ea08;
the installed images came from restore job 959, whose build started at
f939532f36 with kernel 3c5d10e7f4. Native is 5,002,240 bytes and AOT 6,329,344
bytes; per-run inputs retain paths, sizes and timestamps. This single pair
establishes feature-disabled readiness, with no transaction or driver upgrade.
It does not isolate the compiler repair's performance effect or replace the
ten alternating application pairs.

CORE owns the transaction interface; its agreement was requested in
`/workspaces/.agent-state/ebpfos-lanes/coordination.md` before implementation.
The current driver has several stored entry families: net_device.netdev_ops,
RX and TX napi.poll, virtqueue callbacks, and work callbacks. The block driver
has tag_set.ops, a copied request_queue.mq_ops, virtqueue callbacks and config
work. Updating one pointer does not demonstrate a complete per-device driver
upgrade. The runtime owner chooses which component is upgraded and how its
entry families and live state participate; this workload introduces no runtime.

Existing virtio freeze paths reset devices and delete queues, so they do not
by themselves demonstrate carried ring state. DMA ownership and old in-flight
CPU users need the runtime owner's explicit protocol. Rollback after new I/O
must preserve current device progress. The selected NIC and untouched peer
already provide distinct continuing traffic for the eventual transaction.

The PostgreSQL/pgbench virtio-blk workload still needs CORE's working guest
packaging and transaction API. SQLite is not substituted for that explicit
CS2 workload. Next is the real per-device publish/rollback on these continuing
connections, with stage timestamps and ring/device-state evidence, then the
PostgreSQL storage half on the same image.
