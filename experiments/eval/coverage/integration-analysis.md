# Execution coverage with the current linked cohort

All272 entries install;88 compiled entries execute during fixed work, including
58 scheduler originals and56 canonical BusyBox members. Installed membership
is230/827 scheduler functions and69/1,012 canonical BusyBox functions. All85
previous EV267 observations recur. Two newly installed functions execute:
dequeue_task_fair and prio_changed_fair. The third new observation is the
already installed set_user_nice. Three new bindings remain unobserved:
get_wchan, switched_to_fair and swake_up_all_locked. Native reaches89 entries;
calc_wheel_index and account_system_time are native-only, while set_user_nice
is compiled-only in these windows. Background kernel events are included;
the asymmetry alone does not establish workload-path differences. Driver
entries remain unobserved. These workloads add memory/thread/resource cases,
so growth is not attributed solely to the five new bindings.

All272 native plus544 compiled-version counters attach with zero failures
and zero reported recursion misses. The guest descriptor limit is65,536;
request capacity follows the272-entry manifest, without changing verifier
budgets.

Raw: `results/ev-eval-20261016-13/`. The manifest and canonical BusyBox
membership are frozen from RT's272-entry intake. Separate native and compiled
counted guests use RT's exact execution image. Version1 keeps the current
original bodies; version2 changes only is_mergeable_anon_vma to the agent's
single-user memory policy. The other271 objects have identical first/second
inputs. Counter phases exclude linking from fixed-work execution counts.

[Every entry](integration-entries.csv), [modules](integration-modules.csv),
[attachments](integration-attachments.csv), [observer misses](integration-misses.csv).
Native and both compiled-version counters must all attach; observed entries
require positive source-entry counts during fixed workloads. These whole-guest
observations do not establish path-complete execution, whole-subsystem
completion or individual return/state equivalence. Instrumentation and
forwarding source bodies remain included; source counts alone do not classify
all selected functions as substantive compiled subsystem logic.

The first one-entry candidate refuses because its BTF references belong to
the earlier image. No candidate publication or execution is credited to it.
Existing C++ image/field relocation repairs references before the successful
runs; it infers no new type/write authority. Current and earlier images have
the same reported Linux version, so version text alone cannot select inputs.
No whole-image compiler batch or kernel rebuild is run.
