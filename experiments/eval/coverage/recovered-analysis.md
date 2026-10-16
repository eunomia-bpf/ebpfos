# Descriptor capacity recovers whole-cohort execution counts

The 254-entry cohort now completes whole-set call counting: **79 compiled
entries execute during fixed work**, including 49 scheduler originals and
52 canonical BusyBox members. A replay of the previously failed controller
also completes and observes the same 79-entry set. Installed coverage stays
254 overall, 212/827 scheduler originals and 65/1,012 BusyBox members.
Raw: `results/ev-eval-20261016-09/`.
[Every entry](recovered-entries.csv), [modules](recovered-modules.csv),
[attachments](recovered-attachments.csv), [file limits](recovered-file-limits.csv),
[observer recursion misses](recovered-observer-misses.csv).

The new compiler-independent setup separates body admission from removable
counter attachment. With the old inherited limit it exposes EMFILE (-24):
448/508 compiled counter attachments succeed, 60 fail, and all 32 fixed
workload children exit126 because they cannot open output files. The
controller reports 93 failed checks. Its 508 matching entry-byte checks remain
raw evidence, but this failed setup supplies no successful workload or
execution-coverage credit.

The actual guest starts with soft/hard file limits 1,024/4,096. Setting both
to 65,536 permits all 508 compiled and 254 native counter attachments and all
fixed workloads. This is ordinary descriptor capacity on cold preparation;
no BPF program, verifier analysis or verifier budget changes. The same image
and four-vCPU/2-GiB configuration are retained.

To separate that repair from attachment order, [the replay driver](../replay_limits.py)
extracts the archived controller, function objects, owner tables, observers,
manager, workloads and BusyBox from the previously failed guest. Its controller
still interleaves admission and counters. Only the inherited file limit is
raised, with /proc/self/limits captured before and after. It completes with
zero errors and all counter attachments. This control ties the earlier
preparation failure to descriptor capacity rather than a particular source
function or a need for more guest RAM. Historical timeouts remain retained;
the exact blocked instruction was not traced.

Current native fixed work reaches 82 entries; compiled reaches 79, with no
compiled-only names. Native-only observations are calc_wheel_index,
account_system_time and set_user_nice. Seven of 24 arrivals execute compiled:
sched_balance_trigger, schedule, preempt_schedule_irq, __finish_swait,
prepare_to_swait_event, finish_swait and finish_wait. The remaining arrivals
and all driver entries are unobserved. Both successful compiled counting
runs reach those same seven arrivals. All attached call observers report zero
recursion misses at collection. Counts are observed paths, not complete
source equivalence or a whole-subsystem result. The image remains partial
native Linux with its inherited 2,048-subprogram cap; no whole-image batch runs.
