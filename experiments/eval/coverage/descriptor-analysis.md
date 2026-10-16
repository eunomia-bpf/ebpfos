# Execution in the 230-entry cohort

Two focused KVM guests count every installed entry in RT's retained
230-function cohort. During fixed work, native Linux reaches 74 entries and
compiled Linux reaches 72, including 42 scheduler entries. This adds source
execution evidence to RT's binding-only result. Raw:
`results/ev-eval-20261016-07/coverage/`.
[Every entry](descriptor-entry-hits.csv), [modules](descriptor-modules.csv).

Of six arrivals since the 224-entry cohort, two execute in compiled code:
`__x64_sys_sched_getscheduler` (128 calls) and `check_same_owner` (16).
`bit_wait_timeout`, both scheduler-domain mutex functions and `wait_woken`
have zero measured calls. Drivers also remain unobserved. Native-only entries
are `calc_wheel_index` (833 calls) and `account_system_time` (442); no
entry is observed only in compiled code. Separate guests, compiled inlining
and workload path differences remain possible explanations, not diagnoses.

The installed scheduler count is 188/827 original source functions: 144/604
logic functions, 42 tracing instructions and two tracing forwarders, using
the retained census from the previous cohort. None of the generated tracing
entries receives fixed-work execution credit. Canonical BusyBox membership
remains 60/1,012 installed and 47/1,012 observed. These source, binding and
workload denominators describe different scopes; no complete subsystem is
claimed. No compiler batch is run or admission count remeasured.

Every fentry attachment succeeds, both controllers complete with zero errors,
and BusyBox plus the simple benchmarks preserve their native output. Counts
are removable instrumentation, separated from ordinary cost measurements.
The same four-vCPU, 2-GiB Linux image retains its inherited 2,048-subprogram
cap; no pristine upstream-budget or whole compiled-kernel claim follows.
