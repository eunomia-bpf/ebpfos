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

AOT 2425 ran the same segment protocol with continuous PostgreSQL and
repeated libbpf compilation beside HTTP/Redis, and failed with rc137.
The guest kernel records OOM kills of cc1, the inner image-link holder,
Python and PostgreSQL. Four builds produced valid ELF files; the fifth
returned2 after cc1 was killed. The retained guest serial has all eleven
begin/end pairs and ten successful updates, but the asynchronous host
observer received only ten complete segments. Every planned row, including
the incomplete segment, stays in [the failed result](ext4-aot-2425-failed/).
HTTP/Redis still compared 8,000 keys with zero byte errors; Pg check rc1,
build rc2 and the killed holder invalidate a clean cohort claim. The nine
available HTTP/Redis adjacent ratios are diagnostic only.

The tool had left Pg data/WAL and the repeated build output on ramfs.
Its sustained workload exhausted 2 GiB; this also meant those writes did
not exercise ext4 as intended. The retry2444 uses the already-attached
installed-userland ext4 data disk with QEMU snapshot=on, the existing
chroot bound to that filesystem, and Pg at /data/pg. This disk has
1,310,318 free 4 KiB blocks; the original 320 MiB HTTP/Redis disk has
only7,073 free blocks and stays unchanged. The original disk inputs,
memory, vCPUs, application commands, parallelism and segment times stay
the same.

Retry2444 completed with rc0: 842 trusted programs, 800 entries and36
operations maps published/restored, all transaction errors zero. Eleven
segments and ten updates completed; all8,000 keys matched, HTTP identity
and bytes were clean, all39 libbpf builds returned0 with valid ELF, Pg
check and orderly server stop returned0, and the kernel logged no OOM,
Oops or ext4 error. The controller reused614 direct functions and36 maps.
Update syscall median/max was0.0431815/0.551737ms. The eleven host segment
windows were29.614–30.412s, host load1 peaked at11.31 and aggregate four-vCPU
wait ranged23.780–25.275s per segment. Full exported evidence is in
[ext4-aot-2444](ext4-aot-2444/).

| AOT metric | Earlier per-boot median | Within-boot adjacent median |
|---|---:|---:|
| HTTP selected throughput | 0.904079 (wrk) | 1.054270 (persistent HTTP) |
| HTTP selected p99 | 1.391724 (wrk) | 0.894996 (persistent HTTP) |
| HTTP peer throughput | — | 0.986970 |
| HTTP peer p99 | — | 0.987852 |
| Redis SET throughput | 0.996952 | 0.992340 |
| Redis SET p99 | 1.021874 | 1.042920 |
| Redis GET throughput | 0.964708 | 0.988955 |
| Redis GET p99 | 1.084963 | 1.035448 |
| Build task duration | 1.007918 | 1.036946 |
| Build starts per second | — | 0.762084 |
| Pg throughput/p99 | 0.964495 /1.031322 | unavailable |

Ratios are upstream/image, with all ranges in the CSVs. Each image segment
contains four build starts and each upstream segment three; these coarse
counts and tasks spanning a switch explain why their ratio differs from
the task-duration comparison. Durations are assigned by start, keeping
the complete task. The new harness and writable-data setup differ from
the earlier per-boot controls, whose numbers remain beside them rather
than being pooled. These observations do not isolate an implementation
speedup.

Pg completed619,963 transactions with zero failed transactions during
the complete690-second client lifetime (898.503223TPS overall), including
time outside the timed segments. Its per-transaction files were not
exported: relocating /tmp/pg to /data/pg also changed the /tmp/pgbench
log prefix, so the files stayed on the temporary data-disk snapshot.
The retained snapshot has ended; the overall Pg summary cannot supply
segment latency distributions. The old parser also mistook
segment-pgbench.rc for a transaction log, recording a spurious parse error.
The tool now places the log prefix in /output before relocating database
paths, reads only numeric PID/thread transaction files, and represents
missing log populations as unavailable. The prepared repeat changes
logging only. It will also collect the existing before/bootstrap-live/
rollback inventories outside every timed segment, reusing the existing
streaming observer and frozen interfaces; no capture runs in a segment.
Native global window 2410 exposed a new metadata-write failure in
ext4_group_desc_csum during Redis AOF fdatasync. Retained Native IR receives
an already-promoted s_fs_info pointer, while the candidate still treats that
physical argument as super_block and loads s_fs_info again at offset 856.
Earlier successful compilation/service windows did not establish correctness
of this write path. The identical Native package is not replayed as a timing
arm; the generic Source-to-Native ABI repair and its real write-path
qualification are the next work. The retained per-boot ext4 cohorts and their
host confounding remain in their original report.


## Complete Pg segment capture and Native asynchronous retirement failure (2471/2472)

[AOT 2471](ext4-aot-2471/analysis.md) completes all eleven segments, ten updates, 800 entries/36 maps published/restored and 18 valid ELF builds, with 8,000 keys correct. Four Pg transaction logs now supply actual segment values: median adjacent upstream/image HTTP/SET/GET/Pg throughput 0.955663/1.023084/1.024098/0.967539; Pg p99 1.036241. The update syscall median/max is 0.044866/0.059486 ms. Full ranges and per-segment contention are retained; overlapping adjacent pairs are not independent.

[Native 2472](ext4-native-2472-failure/analysis.md) completes all eleven timing segments, then its ext4-rsv-conversion worker jumps into int3-filled JIT code after detach/unload. The measured IR stores a private ext4_end_io_rsv_work pointer in the inode; the frozen release only waits RCU/Tasks RCU and does not track that persistent callback reference. Exact last-journal/address ownership is not captured. This is an unresolved asynchronous lifetime failure, not a successful final Native rollback. No numbers are inferred from missing final receipts.


## Native callback diagnostic 2494

[2494](ext4-native-2494/analysis.md) completed the same eleven segments and ten updates, 842 trusted loads, 800 entries and 36 maps published/restored, 41 valid ELF builds, 8,000 keys and PostgreSQL checks clean. Its live and rollback records identify the private conversion callback in constructor program158; the program was still resident at the rollback observation. The previous2472 crash remains unresolved. All five intended release probes failed because tracefs was not mounted, so this diagnostic has no freeing-journal evidence. The experiment tool now mounts the existing tracefs through the shared helper; diagnostic2498 runs with the same inputs and settings. Full2494 raw exports and registration failures are retained; its single successful boot is not a reclamation proof.

## Private release body observations, jobs 2520 and 2523

[Native 2520](ext4-native-2520/analysis.md) and
[AOT 2523](ext4-aot-2523/analysis.md) each record three complete stock
queue/start/end sequences for release2294's private release worker. Each
identity joins the same boot's program 6 BTF/JIT address to captured kallsyms
and the stock event symbol. Both runs retain all 800 published candidate
programs after rollback, with 42 unpublished programs absent and no candidate
userspace owner recorded. Each directly joins 100 post-loader callbacks to
the ten kept inode/device pairs. The private retire worker is exported but
has zero observed executions in both captures.

Native fails overall when guest OOM kills cc1 on build attempt 40; the first
39 builds validate. AOT completes with 42 valid builds. All eleven segments,
ten updates, 800-entry/36-table publication/restoration, 8,000-key checks and
PostgreSQL checks complete in both. Native's failure remains included and
is not retried or replaced with AOT's success. The small
[comparison table](release-private-workers-results.csv) records both outcomes
and memory snapshots; it is not an isolated performance comparison.

The finite observations supply the previously missing private release-body
execution evidence. They do not identify every entry_set argument, complete
escaped-address closure, prove callback composition inheritance, or measure
physical reclamation. Historical 2472 remains its own last-free evidence gap.
No additional guest or replacement cohort is needed for this observation set.
