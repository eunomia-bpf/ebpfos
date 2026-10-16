# Switching while collecting comparable memory-call states

Four compiled KVM guests each complete twelve loaded switches between the
unchanged and revised ordinary memory body under background BusyBox/memory
work. Two ordinary guests have switch medians8.92/1.96ms, ranges1.60–20.00 /
1.63–8.00ms. Two observed guests have medians11.02/7.94ms; these include
removable source observation and are not ordinary switching-cost estimates.
Raw: `results/ev-eval-20261016-10/`.
[Requests](state-requests.csv), [loads](state-loads.csv),
[heartbeat distributions](state-disruption.csv).

The interval brackets request-map update, kernel operation and response
readback, not pure patching or quiescence. The spread between ordinary repeats
is retained; two guests do not establish a system-wide latency guarantee.
Heartbeat intervals overlapping loaded-switch windows and outside them are
reported separately, without treating background wakeup tails as isolated
switch cost. BusyBox output matches native and all fixed workloads pass.

Each compiled guest also rejects stale publication, restores native bytes
after a terminated workload and completes recovery work. Code restoration
still does not undo the memory policy's retained VMAs; see the earlier
[persistent-state experiment](../usefulness/lifecycle-analysis.md).
No migration, arbitrary effect inverse, complete call-stack drain or physical
retirement is established. Current measurements are one-entry updates; latest
ordinary254-entry medians8.01/12.72ms remain the earlier result. No runtime,
verifier or image changes; inherited subprogram-cap limitations remain.
