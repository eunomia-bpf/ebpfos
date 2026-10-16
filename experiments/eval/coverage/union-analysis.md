# Executed coverage of the 224-entry cohort

Two focused four-vCPU KVM guests count every entry in RT's retained 224-function
set, separately native and compiled. All 224 native and 448 compiled-version
attachments succeed. During fixed BusyBox, RR-worker, syscall/pipe and accounting
work, **70 compiled entries execute, including 40 scheduler logic entries**;
native reaches 73 and 42. [Every entry](union-entry-hits.csv),
[modules](union-modules.csv), [source kinds](union-kinds.csv).
Raw: `results/ev-eval-20261016-06/counts/`.

Installed scheduler entries comprise 138 logic/initialization functions,
42 tracepoint/perf functions and two trace forwarders. The latter 44 have
zero fixed-work hits. Against the 827-function source census, the logic
category contains 604 functions: 138 are installed and 40 are observed.
The table also retains the frozen WK 074400Z compilation/admission/closure
checkpoint. WK's own-body recipe and RT's native-entry recipe differ; those
counts cannot be added or interpreted as one compiler delta. No full source
file or subsystem is established as compiled and executing.

Of 24 arrivals beyond RT200, nine execute in compiled form: dl_server_stop,
enqueue_task_stop, push_rt_tasks, put_prev_task_idle, task_tick_idle,
task_woken_rt, update_curr_idle, update_other_load_avgs, wakeup_preempt_idle.
The installed set has 60 canonical BusyBox members of 1,012; this workload
observes 47 compiled members, versus 49 native. These are entry counts,
not line, branch or inlined-body coverage. Drivers remain installed but
unobserved. account_system_time, calc_wheel_index and set_user_nice have
native hits and no compiled-entry hits; call inlining and different execution
paths/windows are not resolved by these counters.

Counts are phase-separated. Fixed work excludes cold loading/publication;
concurrent update work reaches 45 compiled entries and 72 native entries.
The two compiled copies are identical code. Root target/restoration checks
and fresh real verifier loads pass. Counter overhead is excluded from the
[ordinary timing pair](../overhead/union-analysis.md). This cohort is frozen
at 224; later RT arrivals do not retroactively increase its counts.

The same borrowed Linux 7.1.8 #6 image retains its historical 2,048-subprogram
cap (upstream 256). This is partially replaced native Linux with checked
native imports, not upstream-budget whole-image admission. No whole-image
batch or new compiler/kernel/verifier rule runs.
