# Linux source entries observed during protected-record jobs

Protected-record job windows observe55 compiled entries, including26
scheduler originals and53 canonical BusyBox members. They are a subset of the
earlier88 full-workload observations. Native reaches58; calc_wheel_index,
account_system_time and need_active_balance are native-only in these windows.
No driver entry executes. The memory predicate has1,572,880 native calls and
786,440 calls to each compiled version. All eight jobs per counted guest
show positive predicate calls. All816 counter attachments succeed and all
reported observer recursion misses are zero.

Raw: `results/ev-eval-20261016-14/coverage/`. The new generic controller
counter snapshots bracket each protected-record job while its counter phase
is active. Before/after map reads occur outside the timed interval and with
counting paused. Per-job counters include job launch, child lifetime, wait,
controller and background kernel work in that window; they are not per-task
call-stack attribution or path-complete application coverage.

[Each entry](records-entries.csv), [modules](records-modules.csv),
[nonzero per-job deltas](records-job-calls.csv), [observer misses](records-misses.csv).
All272 native and544 compiled-version counters must attach. Every protected-
record job must show positive is_mergeable_anon_vma calls. Zero-call entries
remain in the full table; the smaller per-job extract retains nonzero deltas.
The installation denominator stays272, including230 scheduler originals and
69 canonical BusyBox members. Earlier EV13 full-workload88 observations keep
their own workload scope; the new job-window set does not replace it.

Installed and observed entries remain distinct. Source instrumentation and
forwarding bodies are included as before; observing them does not imply a
complete compiled subsystem. This freezes the same EV13 manifest and current
image instead of attributing new paths to a changed compiler or cohort.
No whole-image batch or kernel rebuild is run.
