# ROS2 publication and receipt diagnosis

Setup: retained jobs 2152 (global shared) and 2153 (ten Native/AOT process
pairs), diagnostic 2232, repackaging 2245 and subsequent load controls.
Kernel c6426300d8, period 1 ms, configured 4096 MiB/four pinned vCPUs,
PostgreSQL and stress-ng. The component is the existing same-source unroll
control, not a different real-time scheduler. No frozen part is rebuilt.

| Retained load error | Objects | Failed function-ledger rows |
|---|---:|---:|
| EPERM only | 52 EPERM loads | 696 |
| ENOENT only | 7 ENOENT loads | 29 |
| Both errors across copies | Included above | 123 |
| Total | 59 | 848 |

failed-functions.csv records every affected function; 517 of the 848 also
have a successfully loaded copy. These counts describe the ledger and
objects separately. Each old arm loaded 681 trusted programs, zero verified,
and published/restored 514 entries. Receipt returncode -1 propagates through
the manager wrapper to exit 1 even when ROS2 child commands complete. Those
timings remain partial, contended observations, not clean comparisons.

All 52 EPERM objects occur in operations.tsv. The old command lacks the
approved map_create holder and hits the frozen kernel's missing operations
case. Seven ENOENT targets are watchdog_check_skew_remote,
timekeeping_notify, force_compatible_cpus_allowed_ptr, clock_was_set,
__update_load_avg_cfs_rq, __cond_resched_rwlock_write and
__cond_resched_rwlock_read. The first uses a retained named lookup when BTF
has no DATASEC member; the others had debug/source private-name versus ELF
name mismatches. Existing packager repair and retained-IR repackage 2245
address these without a C frontend run. Control 2251 has no ENOENT loads.

Global shared 2152 expired the existing 90-second console-inactivity limit
before manager startup. Diagnostic 2232 stops at the same publication phase:
one vCPU RIP is in entry_call_scan_range, three in default_idle, no sample
errors. This locates the silent native text scan; one snapshot does not prove
a deadlock, identify its lock owner, or establish total scan duration.

The existing workloads mode shares one scheduling/timer configuration among
all measured applications in one cgroup, keeping the publisher outside.
The repaired experiment command uses that common-configuration comparator
and the already-proven Native register-ABI/AOT syscall map_create holders.
The original C-ABI holder used in 2250/2251 was wrong on Native and crashed
during loading; its data remain. The shared loader-state observer prints
changed real CPU/state counters before manager startup, then stops. The
90-second inactivity setting is unchanged. Full global publication remains
an explicitly different, unqualified route.

The prepared cohort reuses collect_ros2: ten alternating shared/scoped pairs
per image, 40 serial arms in one queue job, no other guest during timing.
Actual controller read/update/write duration and consecutive source-stamped
completion intervals retain p99, p99.9, maximum, over-1ms counts, missing
attempts, publisher errors, target state, PostgreSQL throughput/tails, host
load and vCPU run-queue wait. A timing comparison needs completed commands,
a clean receipt, samples and the requested position; failed observations
remain recorded. Four real launch scripts pass shell syntax preview. The
package is first repacked using retained object metadata only, and each
image's shared load is qualified before the timed cohort. These are prepared
commands, not new clean runtime results.

Queue records: metadata-only repack 2405 follows 2400; Native/AOT shared
qualifications 2406/2407 follow 2405. The forty-arm timing command is fully
prepared but is submitted only after reading both actual qualification
receipts. Jobs 2401/2402 remain held and unstarted. Closed baseline-only IR
compression 2408 also follows 2400, preserving 740 files/1,834,439,048
decoded bytes; it does not touch candidate runtime objects. The old twenty
ROS2 arms occupy 304 MiB, so forty arms are estimated at about 608 MiB plus
qualification output. With pending ext4 output and about 1.1 GB to the 90%
volume mark, this retention step runs before timing, not during the current
paired cohorts. Actual before/after compression sizes and volume remain to
be read from 2408. The timing command also follows that job. No new guest
has run in this host-side turn.
