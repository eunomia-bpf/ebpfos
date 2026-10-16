# One/four-CPU call coverage with input checks before timing

Eight primary KVM guests pass 80 jobs; four additional successful initial
observer guests remain diagnostics. The corrected observed native/compiled
pairs record 1,312,000 selected fixed-phase entries on CPUs 0/1/2/3. They retain
1,311,969 paired spans and 122,880 reservoir samples. Thirty-one spans cross
a task context switch and are excluded; unpaired, migrated and entry-read-loss
counts are zero. Reported recursion misses are zero.
[Per-CPU counts/exclusions](exec-call-calls.csv), [misses](exec-call-observer-misses.csv).

The removable observer names only the retained client's measured workers.
It reads the selected previous/next VMA's anon_vma, source anon_vma, mm user
count and map count before timestamping. Every accepted call has matching
non-NULL anon_vma pointers, one mm user and map count below 128. An explicit
bucket retains other readable regimes; it has zero calls here. Both original
and revised code execute on all four CPUs in the four-worker case. Native and
original returns are true; revised returns are false. Locked cases have zero
selected-entry calls. [Case/direction/return/CPU distributions](../overhead/exec-call-spans.csv).
These field observations do not prove lifetime, ownership or all source inputs.
The cap on map count is not a proof of the full policy's remaining headroom.

Review caught a width mistake in the first observer: the return was normalized
to an 8-bit C Boolean, but the direction argument was tested as a full register.
Its four successful guests and exact observer source remain under raw
`initial-observed/` and `initial-observer/`. No actual wrong-direction count is
established: upper argument bits were not recorded. Only the four observed
guests repeat with both argument and result normalized. The four ordinary
guests are retained; no initial directional timings enter the comparisons.
[Attempt extract](exec-call-observer-attempts.csv).

Only one ordinary memory entry is replaced, in partial native Linux with the
open native boundary. These are global bindings, not per-process code selection,
complete subsystem coverage or a scheduler policy.
Raw: `results/ev-eval-20261016-32/`. [Setup](../overhead/exec-call-analysis.md),
[runner](../exec_call_run.py), [reader](../exec_call_report.py).
