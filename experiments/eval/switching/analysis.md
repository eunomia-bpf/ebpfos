# Switching: group latency and concurrent application progress

Raw: `results/ev-eval-20261016-01/`. Both compiled KVM guests load two complete
184-entry sets, switch twelve times while BusyBox and a periodic userspace task
run, then alternate versions during fixed-work measurements. [All timed
requests](requests.csv), [load helper timings](loads.csv), [periodic-task
gaps](disruption.csv). Every requested valid switch completes successfully.

The twelve loaded switches without source observers take **2.38–21.61 ms**,
median **11.99 ms**, for all 184 bindings. With observers they take
14.77–88.00 ms, median 41.01 ms. These are userspace request-map update,
kernel operation and response-readback spans. They include the existing text
publication/rendezvous work, but not component loading or the subsequent byte
inspection. They are not single-function or pure patch-store latencies.
Failure rollback takes 27.95 ms without source observers; all restored entry
prefixes match. The request CSV retains the separately timed open, close,
stale refusal and workload-phase switches too.

Two-version load-helper totals without observers are 2.014 + 1.511 s for
368 loads; first/second medians are 6.19/5.86 ms per artifact. These include
libbpf setup, verification/JIT and writing the full diagnostic log. The
three phases must not be inferred from this combined userspace measurement.

The periodic task requests 1 ms sleeps, but actual median gaps are about
4 ms even natively. During the ordinary compiled switches, 43 overlapping
gaps have maximum 7.79 ms; outside-switch gaps have maximum 34.17 ms.
With source observers, 101 overlapping gaps reach 52.61 ms (p99 33.65 ms).
Overlap means the wake interval intersects a measured switch request, not
that the switch caused the whole delay. The plain native maximum is 20.30 ms.
One complete concurrent BusyBox block passes in each arm; all three fixed
workloads also finish under each version. No lost work is observed by these
checks. There is no hard latency bound or measurement of arbitrary sleeping
kernel frames, NMI atomic publication or physical old-code reclamation.

Next experiment: vary the installed set size on the same artifacts and
repeat under matched load, separating request transport, patching and
quiescence with existing kernel tracing. Keep ordinary and observed runs
separate and retain the shared-host scheduling tails.
