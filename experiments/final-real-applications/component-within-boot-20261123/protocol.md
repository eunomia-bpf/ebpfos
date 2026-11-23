# Within-boot component comparison

Question: compare adjacent image/upstream segments while one guest and its
applications remain alive, reducing the different-host-load confound of
the retained per-boot pairs. Kernel c6426300d8 and all installed binaries,
component inputs, Native and AOT images stay built. No producer runs.

Each component/image job loads its retained package once through the
existing global image loader. The guest controller reopens the actual
program/map IDs from that entry link, restores the bootstrap link, and
prepares one global rule over the same function/operations graph. Existing
library APIs load two constant selection policies: zero is the image
composition; one selects the upstream graph. The prepared graph remains
through both arms. Ten policy updates produce eleven 30-second segments,
image/upstream/image/.../image, with no cold reload between measured arms.
The initial bootstrap link and final detach have their ordinary receipts;
each policy-update return and timing is retained separately.

HTTP/Redis traffic stays active through bootstrap, measured segments,
transitions and drain. Four persistent HTTP clients per NIC, four SET
writers and four GET readers validate payloads and connection identity.
The GET keys are separate immutable values; final master/replica comparison
includes these and the retained writer keys. Ext4 uses the same existing
data disk and AOF path, plus the existing PostgreSQL c16/j4 prepared workload
and the installed-toolchain libbpf task. Pg and compilation begin after the
graph is ready, before segment zero, and continue through the measured
sequence. Pg receives a longer client lifetime and is interrupted after the
last segment; segment duration remains30s. Repeated make --always-make
updates the one guest output in place, avoiding incremental no-op tasks;
no output is removed. Every build has its own metrics, ELF report and status.

Each segment records host load at both boundaries and sampled maximum,
actual four-vCPU scheduler wait deltas, requested and observed duration,
throughput, latency distributions and counts. Request attribution uses
issue time and keeps late completions. Pg uses its raw logged timestamps;
builds use guest monotonic start and retain complete task duration.
Transitions and missing segments remain recorded. The ten adjacent pairs
include both directions, normalized upstream/image. They share segments
and are not ten independent replicates. Every ratio and its range remains;
the report presents their median beside the existing per-boot ratios.

The new continuous HTTP/Redis harness has a different client mix from
ext4's one-shot wrk/redis-benchmark controls. The build and PostgreSQL setup
remain the same, while tasks repeat continuously. The two experiments'
absolute rates and ratios are not pooled. Both new arms retain a prepared
global rule; dispatch/selection costs belong to this protocol. Adjacent
segments reduce drift but do not eliminate host contention, cache history,
operation overlap or ordered-time effects. Raw host and transition data
remain, and no isolated implementation speedup is assumed.

Matrix: Native/AOT for virtio-net and ext4. Native ext4 currently has a newly
observed writeback failure in2410 at ext4_group_desc_csum. Its identical
retained package is not rerun until actual Native/source ABI evidence is
read and the producer fault is repaired. Independent virtio-net and AOT
ext4 arms proceed. Real-time qualifications2406/2407 remain held until this
matrix and the priority1 repair/results finish;timed real-time pairs then
run alone. Staging uses the existing guest runner's temporary payload hook
on node scratch; raw measurements remain on the Workspace volume.

2425 exposed ramfs exhaustion during the sustained Pg/build workload. The retry mounts the same installed-userland ext4 data disk read-write with QEMU snapshot=on and binds it at the existing chroot, so build output and /data/pg reside on ext4. Its 5.36 GB free space is retained input evidence; the original 320 MiB service disk has only 28.97 MB free and stays the HTTP/Redis disk. Native/AOT images, guest memory, application commands, concurrency and segment durations stay unchanged. The original data disks are preserved by QEMU snapshots.

The next arms reuse --capture-loader before the bootstrap publisher, within its successful global publication before the segment controller starts, and after rollback. All three sweeps are outside the eleven timed segments. The frozen observer streams raw inventories; its failures remain recorded and do not reject publication. The live bootstrap capture describes the entry graph, not a complete inventory of subsequent logical operations. The controller still executes exactly ten measured policy updates.
