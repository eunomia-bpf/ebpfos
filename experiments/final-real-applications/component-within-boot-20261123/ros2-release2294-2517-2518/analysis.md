# ROS 2 qualification jobs 2517 and 2518

RQ7. Both jobs fail before the ROS 2 controller starts. The original commands,
frozen inputs and both failures remain recorded. These jobs add no application
latency observation. Worker logs contain zero CC, LD or AR steps in each job.

| Job | Image | Guest export | Application outcome | Worker return |
|---|---|---:|---|---:|
| 2517 | Native | 1 | startup child exits with signal 11; controller log absent | 1 |
| 2518 | AOT | 0 | kernel Oops after console `linked 518`; controller never observed | 1 |

Native's completed publication receipt records 1,026 trusted and zero verified
programs, 857 entries and 53 operation tables published and restored, zero
publication/restoration errors, and child return 139. Its kernel log records
one BusyBox segmentation fault. Successful publication does not establish
successful application startup. The host reader originally obscured this
outcome with a FileNotFoundError for `controller-manager.txt.gz`.
The existing reader now preserves missing controller observations as null;
reduction of this retained export produces six null command statuses and
`commands_completed=false`, alongside the original publication receipt.
No guest replay was needed to verify that reporting correction.

AOT's retained serial records one BUG/Oops at `__rmqueue_pcplist+0x9d1`,
CR2=8, with `copy_table`, `.__bpf_native_ebpfos_ptview_bind_1_1`,
`ebpfos_rule_bind_view` and `task_rule_resolve` in the stack. Its last console
publication count is 518. A completed final publication/restoration receipt is
absent, so those fields remain missing in [results.csv](results.csv).
The same signature appears in earlier retained scoped-view diagnostics;
this finite trace does not identify its first corrupting write.

Both commands added the entry_alloc release version from job 2294 to the
older loop package. That release component conservatively retains published
entry graphs. It does not contain the later view/visitor implementation.
Its ext4 functional results in jobs 2512 and 2515 do not establish that the
old ROS 2 scoped implementation is correct.

## Original cohort already recorded upstream

The preceding continuation note missed the newer final record in commit
ae28257fe7. [The retained original cohort](../../../perf/realtime/will-20261124/component/recording-results/source-export-scoped-run-2492/summary.json)
already attempted all 40 arms in jobs 2492 and 2508, with 36 completed exports
and four QMP infrastructure failures. It used the ten-root component from
producer 2491, including the view and visitor corrections. Those job numbers
belong to the earlier recorded queue; they are distinct from this Workspace's
later jobs with the same numbers.

A host-only reread confirms 40 unique window rows and 20 pair rows. All ten
reported paired-median/count values reproduce from the retained CSV, with
eight observed Native pairs and nine AOT pairs. There are 642,030 observed
execution samples, 2,748 exceeding 1,000 us, 634,367 completion intervals and
43,628 missing statistics attempts. All observations remain included.
The existing ROS 2 branch requests pgbench 10 seconds and stress 15 seconds;
the generic configuration's 60 seconds is not this branch's load duration.

The source record retains 18 process-wrapper status-1 observations, two
zero-position observations, partial loop publication findings and host
contention. These remain separate from timings. The original store and final
component paths named by that report are absent locally; this reconciliation
checks the committed tables and does not claim to have reread unavailable raw
exports or executed the corrected component on this host.

This supersedes the plan to open another 40-arm cohort after jobs 2517/2518.
The original collection is finished with missing observations reported. No
unchanged qualification or replacement timing cohort is submitted.

## Evidence

[results.csv](results.csv) records both new failures. The image directories
retain compressed serials, guest exports when present, input records, launch
scripts, host contention and worker logs. Original queue paths are listed in
[raw-sources.json](raw-sources.json); their raw records remain untouched.
[retained-pair-recomputation.csv](retained-pair-recomputation.csv) and
[retained-cohort-reconciliation.json](retained-cohort-reconciliation.json)
record the host-only reconciliation. Images, kernel, Native, benchmark
commands, paper and design are unchanged.
