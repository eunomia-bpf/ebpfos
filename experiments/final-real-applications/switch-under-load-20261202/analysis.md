# Switching under concurrent application load

RQ4 / paper items 8, 9 and 11. The requested observation is the application
latency and throughput around a machine-wide component selection and restoration,
runtime memory, and the existing version-consistency checks under that load.
No application cohort has been submitted at this preparation step.

## Inputs and comparison

Kernel c6426300d83284b1a41d6fc039ca20944912e017 remains frozen. The main
observation targets inputs/aot.bzImage in the existing edit-loop-native tree.
Its fair component is the complete v7.2 component from job 3417, rebound from
the retained producer output to inputs/aot.vmlinux by bind_koperations and
packed by runtime.link.image. There is no kernel, image, verifier or Native
build. The Native memory comparison uses the same application's observed
clients and the frozen inputs/native.bzImage in one separate boot.

This is supporting evidence for the question of what running applications
observe during a switch. Existing 87 ms publication and 4,000-switch records
do not contain this concurrent application time series. Results can supply
application pause distributions and memory deltas, or leave those quantities
unrecorded when the guest/client output is absent. No paper is edited.

The planned cohort is one guest with PostgreSQL pgbench, Redis SET/GET through
independent redis-benchmark processes, and nginx through wrk. The target is
200 alternating publication/restoration boundaries at 2 s absolute monotonic
deadlines, within a 410 s measured window. Requests are assigned by completion
time to transition brackets expanded by 100 ms on both sides, or to the
complement. Overlapping switch windows form a union for pooled statistics;
per-switch rows retain their own denominators. Throughput bins are 100 ms.
Percentiles use the nearest-rank method in config.json. Baseline-selection
periods in the main guest retain the component in memory; the separate Native
boot supplies the no-component memory observation.

## Client observations

prepare.py adds observations to upstream Redis 7.2.5 and wrk 4.2.0 sources in
the existing shared application build trees. Existing source files and
standard client binaries are not overwritten. Only the observed client
translation units and their executable targets are added. Both image arms
must use these same binaries, with pipeline 1.

Each completed Redis reply records its upstream first-read latency plus a
separate CLOCK_MONOTONIC completion timestamp and reply error flag. An error
reply preceding the upstream early exit is also logged. Each wrk completed
HTTP response records its original per-connection latency, monotonic completion
timestamp and HTTP status. Neither Redis nor wrk requires FIFO matching
between unrelated connections. A Redis first-read latency is not subtracted
from its completion timestamp to infer a start. PostgreSQL retains pgbench's
own transaction logging; the guest runner still needs the wall/monotonic
clock join.

Redis's existing 250 ms timer checks a shared absolute end timestamp and
stops its event loop. On return the benchmark records issued, finished and
outstanding requests. Samples after the common measured deadline must remain
in raw logs and be separately counted. Connection/read failures and wrk
socket errors remain in the original client outputs. Buffered logs flush
every 100 ms and at normal process exit; abrupt process loss may leave a
tail unexported and must be reported with its observed counts.

## Host preparation records

| Host invocation | Python syntax rc | Redis make -n rc | wrk make -n rc | component entries | text entries | retained IR files | guest boots |
|---|---:|---:|---:|---:|---:|---:|---:|
| 14-dry.sh | 0 | 0 | 0 | 64 | 62 | 64 | 0 |
| 15-dry.sh | 0 | 0 | 0 | 64 | 62 | 64 | 0 |
| 16-record.sh | 0 | 0 | 0 | 64 | 62 | 64 | 0 |

The first two dry-run summaries are recorded above. Subsequent preparation
attempts keep timestamped raw subdirectories under
/workspaces/store/trees/edit-loop-native/raw/switch-under-load-20261202/preparation.
These host observations are not guest measurements. The next queued command
is python3 experiments/final-real-applications/switch-under-load-20261202/prepare.py;
its commit must be pushed before submission.

## Plan review and remaining execution work

A fresh read-only research-experiment-design reviewer checked this plan.
The review identified image-specific component binding, absolute switch
deadlines, a shared client barrier, clock joins, explicit percentile/window
rules, and memory accounting as required execution details. This preparation
step provides the AOT binding and upstream client observations.

The existing M10 checker observes the instrumented filemap_splice_read /
splice_folio_into_pipe pair. Running that existing checker during the same
applications can report its observed operation/mixed/unfinished/loss counts;
it cannot establish that every scheduler operation uses one version. Policy
update counts alone are not operation version checks. The guest runner and
choice of an observable check still need to be completed before submission.

Next: inspect the queued preparation receipt and actual client/component
outputs; complete the concurrent runner adapter, barrier, absolute switch
deadlines, pgbench clock join and original M10 collection. Record MemTotal,
MemAvailable, Slab and VmallocUsed before load, after load before selection,
after selection and after restoration; record actual JIT code and data-map
sizes separately from memlock. Keep serial WARNING/BUG/Oops lines verbatim.
Pass the guest host-side prepare-only path, commit and push its code/config,
then submit the single measured cohort and the one Native memory boot.

## Queued preparation

Code/configuration commit dbdfcc12bac552718f99be65f5fa4ff94610c4f4 was pushed before job 3424 was submitted. Command: python3 experiments/final-real-applications/switch-under-load-20261202/prepare.py. Receipt: /workspaces/store/queue/job-3424/trials/1796220064469668144/receipt.json. This job compiles the observed clients and binds/packs the retained fair component for AOT. It starts zero guests. Continue from its receipt and preparation outputs before completing the guest runner.
