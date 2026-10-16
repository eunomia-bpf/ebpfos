# Execution coverage on the current catalog image

Eight real KVM boots install the current **282-entry** handoff together in
four compiled guests, including **73/1,012** members of the fixed canonical
BusyBox trace. Fixed windows observe **93 compiled entries**,
including **60 canonical members**; separate native
windows observe 95; native-only entries are calc_wheel_index, account_system_time.
BusyBox windows observe 93 compiled
entries. These are installed entries and observed calls, not complete source
or subsystem coverage. [Every entry, including zeros](catalog-cohort-entries.csv),
[modules](catalog-cohort-modules.csv), [phases](catalog-cohort-phases.csv).

The scheduler has 238 installed entries and
61 observed entries. Its 827-function denominator
is the earlier fixed WK source census, not a new image/source batch. The other
44 entries span 11 modules, with 32 observed here and no new source
denominator. The new set_task_cpu entry records 144 native,
68 first-copy and 69 second-copy
fixed-window calls. Counts are not paired source arguments/results and do not
identify one cause for native/compiled count differences. Scheduler entries
supply coverage only; no scheduler policy is used for usefulness.

All 846 counter attachments pass. All removable observer recursion-miss counts
are retained in [misses](catalog-cohort-misses.csv). Per-job counts include child
activity and background kernel work inside the measurement windows, including
BusyBox's worker/hotplug script. They do not assign every call to a particular
userspace instruction. [BusyBox](catalog-cohort-busybox-calls.csv),
[worker jobs](catalog-cohort-rr-workers-calls.csv),
[pipe jobs](catalog-cohort-syscalls-pipe-calls.csv),
[accounting](catalog-cohort-cpu-accounting-calls.csv).

Raw: `results/ev-eval-20261016-34/`. Source graphs are unchanged from RT's
[admitted handoff](../../rt-live/admitted-refresh-analysis.md). This is focused
execution of already admitted entries, without source discovery, a whole-image
compilation/admission batch or new compiler credit. Earlier 281-entry/image
observations stay historical; their hit counts and prices are not inherited.
[Image and measurement method](../overhead/catalog-cohort-analysis.md).
