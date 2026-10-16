# Switch the current cohort while ordinary work runs

Ordinary272-entry loaded-switch medians are5.87ms and3.46ms across twelve
requests per compiled guest. Their observed ranges are2.52–12.81ms and
2.90–33.97ms respectively. These are request timings under concurrent work,
not a bound on disruption or a guarantee for each individual function.

Raw: `results/ev-eval-20261016-13/`. Each successful compiled guest links both
verified versions of the current cohort before alternating them twelve times
under BusyBox and memory work. The ordinary pair's loaded-switch requests
measure the whole272-entry operation; linking/admission durations are retained
separately. Load durations combine object preparation, authority application,
admission and JIT; they do not isolate verifier time. A one-entry setup check and counted safety/coverage are identified
by group and must not be pooled into ordinary cohort costs.

[Every request](integration-requests.csv), [loads](integration-loads.csv),
[heartbeat windows](integration-disruption.csv).
Userspace request duration includes transport, native text patching and
publication; it does not isolate stop-machine time. The periodic heartbeat
compares intervals that overlap requests with intervals outside them. It is
an application-visible scheduling observation, not an interruption bound or
proof of zero lost work. Completed concurrent workload checks remain in the
[safety extract](../safety/integration-checks.csv).

Native entry snapshots match the actual five-byte direct jumps and restoration.
The existing runtime retains old graphs for suspended frames; full scheduler
stack drain and physical retirement remain open. No hot-path manager call,
new version check, kernel/JIT change or instruction-budget change is added by
this experiment.
