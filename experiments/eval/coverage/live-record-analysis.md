# Calls during persistent-record batches

First-six stable-batch windows observe47 compiled entries:27 scheduler
originals and45 canonical BusyBox members. Native observes49. These are
retained-process batches without per-batch exec/allocation, so their smaller
set is not a regression from earlier record-job or full-workload sets. Drivers
remain unobserved. The memory predicate has196,608 native calls and98,304
calls to each compiled version across the first six batches. After native
restoration, the compiled guest records zero additional calls to either BPF
memory version; the separate native control observes32,768 original-entry
calls in that final batch. All816 attachments succeed with zero reported
recursion misses.

Raw: `results/ev-eval-20261016-15/coverage/`.
[Every entry](live-record-entries.csv), [modules](live-record-modules.csv),
[nonzero deltas and all memory-predicate deltas](live-record-calls.csv),
[observer misses](live-record-misses.csv).

Generic source counters bracket each stable batch, with counter reads outside
the active phase. These are whole-guest windows including command/report and
background work, not per-task call-stack attribution. The first six batches
alternate original/revised binding; the seventh runs after native restoration.
All272 native and544 compiled-version observers must attach. Compiled guests
observe both BPF versions; they do not attach a third native observer, so zero
BPF counts after rollback must not be called a measured native call count.
The separate native control observes its original entry directly.

The denominator stays272 installed entries, including230 scheduler originals
and69 canonical BusyBox members. Earlier88 full-workload and55 record-job
observations retain their own workloads; the new batch set does not replace
them. Observed forwarding and instrumentation source functions remain included.
No complete subsystem or per-function equivalence follows. The same EV13
objects and execution image are frozen; no whole-image batch is run.
