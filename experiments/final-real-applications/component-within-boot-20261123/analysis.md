# Same-guest component segments

Question: reduce the host-load difference between separate boots by comparing
adjacent image/upstream segments while the same guest and applications stay
alive. The [protocol](protocol.md) retains both switch directions and every
segment. Kernel c6426300d8, the installed Native/AOT images, applications and
component packages are unchanged. Each guest uses 2 GiB and four vCPUs pinned
to host CPUs 0–3. The two virtio-net guests ran concurrently.

## Virtio-net

Jobs 2423 (AOT) and 2424 (Native) completed successfully, each with eleven
30-second guest segments and ten policy updates. Each loaded the retained
101-program upstream package once, published/restored 96 entries and six
operations maps, and checked all 8,000 master/replica keys. HTTP connection
identity, response bytes, Redis values and final comparison errors were zero.
The prepared rule reuses the actual 48 direct-function members and six
operations maps from the bootstrap link. Its eleven selection receipts report
epochs 2–12 and alternating image/upstream policies; all update and final
detach return codes are zero.

All ratios below are upstream/image. The new values are medians over all ten
adjacent comparisons, which overlap and are not independent replicates.
The earlier per-boot values remain beside them. The new continuous client mix
adds GET readers, so the columns represent different protocols and are not
pooled estimates.

| Image | Metric | Earlier per-boot median | Within-boot adjacent median |
|---|---|---:|---:|
| Native | Selected HTTP throughput | 0.982530 | 0.992269 |
| Native | Selected HTTP p99 | 1.030183 | 1.026654 |
| Native | Peer HTTP throughput | 0.984988 | 1.009133 |
| Native | Peer HTTP p99 | 1.025237 | 0.994729 |
| Native | Redis SET throughput | 0.984461 | 1.014122 |
| Native | Redis SET p99 | 1.022590 | 1.025933 |
| Native | Redis GET throughput | — | 1.022581 |
| Native | Redis GET p99 | — | 1.030365 |
| AOT | Selected HTTP throughput | 0.994968 | 1.035117 |
| AOT | Selected HTTP p99 | 0.992977 | 0.997394 |
| AOT | Peer HTTP throughput | 0.991474 | 0.996441 |
| AOT | Peer HTTP p99 | 1.006332 | 0.990254 |
| AOT | Redis SET throughput | 0.989753 | 0.940928 |
| AOT | Redis SET p99 | 1.003032 | 0.976966 |
| AOT | Redis GET throughput | — | 0.936733 |
| AOT | Redis GET p99 | — | 0.979240 |

Native policy-update syscall time had median/max 0.032686/0.036433 ms;
AOT 0.036842/0.038954 ms. These are userspace-observed update wall times
after graph preparation, not an all-CPU pause or the initial cold publication.
Native observed segment durations were 29.732–30.323 s and AOT
29.736–30.388 s, including host UART delivery uncertainty. Segment host-load
peaks were 15.72/15.65; four-vCPU summed run-queue wait ranges were
19.448–60.924 / 59.979–66.232 s per segment. Adjacent segments reduce drift
but retain contention, ordering, cache and in-flight-operation effects.

[All segments, pairs, receipts and host evidence](virtio-results/) include
the complete raw guest archives and each client's timestamp records. Original
per-boot comparisons remain in
[virtio-ten-pairs](../virtio-ten-pairs-20261123/comparisons.csv).
Reader job 2431 completed with no missing requested files. The run commands
invoke no make/build stage; frozen Native/AOT/kernel CC/LD/AR counts are
0/0/0. Each actual worker log and launch command remains in the queue/raw
records. Initial trials 2420/2421 failed before segment zero because the
experiment's ctypes rule-info call supplied four arguments to a five-argument
interface. Commit 6b9e02d957 repaired that call; their raw failures remain.
Dependent 2422 started no guest.

## Ext4 status

AOT 2425 runs the same segment protocol with continuous PostgreSQL and
repeated libbpf compilation beside HTTP/Redis. Its result remains pending.
Native global window 2410 exposed a new metadata-write failure in
ext4_group_desc_csum during Redis AOF fdatasync. Retained Native IR receives
an already-promoted s_fs_info pointer, while the candidate still treats that
physical argument as super_block and loads s_fs_info again at offset 856.
Earlier successful compilation/service windows did not establish correctness
of this write path. The identical Native package is not replayed as a timing
arm; the generic Source-to-Native ABI repair and its real write-path
qualification are the next work. The retained per-boot ext4 cohorts and their
host confounding remain in their original report.
