# Live selection while procfs readers run

The three primary compiled guests perform 36 loaded requests: three initial
publications and 33 true retargets between unchanged copies. All 36 overlap a
credential-dropped reader's timed loop. Two target child tasks stay alive
through the mount/reader sequence, including both dumpability settings;
readers use ordinary file syscalls while the original permission entry is
rebound. [All request/case overlaps](proc-overlap.csv),
[all requests including retained initial counter attempts](proc-requests.csv).

Ordinary true-retarget medians are 3.711/1.962 ms (11/run); the
corrected counted median is 1.519 ms. These are whole requests, including
transport and grace periods, not isolated stopped-CPU intervals. The selected
set has one entry; compare neither this value nor the changed workload as an
isolated runtime improvement over larger cohorts. [Cold loads](proc-loads.csv).
The initial compiled counter guest adds 12 loaded requests; its native
control has no binding requests. Their incomplete return observations remain
explicitly marked initial-counter.

All tested allow/deny outcomes continue to match native Linux, including
EPERM versus ENOENT and group-override behavior. This is case-loop temporal
overlap, not a per-read latency series, service-interruption bound or proof
that individual kernel calls never cross versions. The
[prior packet intervals and same-copy control](packet-analysis.md) retain
their separate ordinary-driver scope.

Stale updates refuse while version 2 stays selected. Native restoration matches
the original prefix and then passes BusyBox plus a fresh complete permission
workload. No state-layout change, effect inverse, old-frame drain or physical
retirement is added. No agent policy change is introduced in these copies.

Raw: `results/ev-eval-20261016-26/`. Eight successful real KVM guests: six primary arms and two retained initial counter attempts.
[Exact image and method](../overhead/proc-analysis.md).
