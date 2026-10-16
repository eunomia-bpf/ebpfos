# Current handoff: installed entries and actual workload calls

The frozen RT281 handoff installs all 281 entries together and observes 92 in
fixed-work windows, including 59 members of the fixed 1,012-function BusyBox
trace. Installed membership is 237/827 scheduler originals (28.66%) and 72/1,012
canonical BusyBox functions. Actual scheduler observations are 60/827 (7.26%).
The 827 denominator is the earlier [WK source census](../../wk-module-cut/README.md),
not a new source/image batch. Other modules have no new source denominator.
[Every entry, including zero-hit entries](current-cohort-entries.csv),
[module counts](current-cohort-modules.csv).

Both newly linked ordinary filesystem functions execute. get_next_ino has
1,984 native fixed-window calls and 992 per compiled copy; has_pid_permissions
has 1,920 native calls and 960 per copy. BusyBox-window counts are 1,912/956/956
and 1,872/936/936 respectively. Counts agree in aggregate across native and
both copies for these two names; individual arguments/results are not paired.
[BusyBox calls](current-cohort-busybox-calls.csv),
[RR workers](current-cohort-rr-workers-calls.csv),
[accounting](current-cohort-cpu-accounting-calls.csv),
[pipe benchmark](current-cohort-syscalls-pipe-calls.csv).

Native observes 94 entries; calc_wheel_index and account_system_time are
native-only here. Such asymmetry is not a source differential failure by
itself. The installed driver entries remain unobserved. All 92 compiled
observations also occur during BusyBox windows, whose script includes its own
worker test. Windows include child activity and background kernel events;
counts do not attribute every call to an individual BusyBox operation.
All 843 entry counters attach; all 12 span-observer programs attach, with 0
reported recursion misses. [Attachments](current-cohort-attachments.csv),
[misses](current-cohort-misses.csv), [all counter phases](current-cohort-phases.csv).

Raw: `results/ev-eval-20261016-23/`, eight real KVM guests. Source objects are
copied unchanged from the [RT handoff](../../rt-live/busybox-arrivals-analysis.md);
no new compiler admission is claimed. This image and workload scope differ
from the earlier EV272 runs, so observed-count changes are not assigned solely
to added functions. Source entries, imported/inlined helpers, installed targets
and executed closures stay distinct. No whole subsystem is complete.
[Method and compiler identities](../overhead/current-cohort-analysis.md).
