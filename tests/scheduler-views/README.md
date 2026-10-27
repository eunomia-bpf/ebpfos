This diagnostic observes the original five Linux scheduler-class objects. It
runs `task_tick` on the real CPU stopper under its runqueue lock, reads the
entry jump and checks that all class addresses and table bytes stay unchanged.
It then exercises ordinary and real-time task policies. The 64 method calls
per observation are explicit diagnostic calls; they are not counts of timer
interrupt traffic or a performance measurement.

Build `device.c` into the diagnostic kernel as
`kernel/ebpfos/scheduler_test.c`, copy `control.h` alongside it and add
`obj-y += scheduler_test.o` to that scratch tree's ebpfos Makefile. The observer
needs the internal scheduler header, so it is built in. The product kernel
checkout is unchanged. Use the existing reliable stack-walking configuration
(for x86-64, ORC) for entry-journal retirement.

`python3 -m runtime.process.scheduler_check` builds the workload and native
source versions, calls `runtime.link.api.Session`, and boots a separate native
oracle. The saved session plan also runs through `python3 tools/rt.py session`.
The experimental record is
[the scheduler binding analysis](../../experiments/rt-linking/scheduler-20261026/analysis.md).

Use `--batch` with the diagnostic runner to bind `task_tick`, `update_curr`
and `wakeup_preempt` in one journal. Each observation calls all three through
their original, correctly typed table fields, 64 times per method, under the
runqueue lock. The ordinary single-method mode remains available.

`entries.cpp` uses the same native manager to submit invalid batches directly
to L1, after a valid first entry: duplicate entries, an invalid ID and an
incompatible prototype. None may return a journal descriptor. Its request
width of 16 is the largest exclusive constant-method table width in this
configured image; it is a preparation refusal test, not 16 executable bindings.

`trace.c` counts replacement-body entries with stock kprobes for the process
running `affinity.c`. The ordinary mode observes the fork method. The runner
`runtime.process.scheduler_assembly_check --complete` observes deadline and RT
CPU selection, fair affinity changes and fair forks through three sequential
class journals. RT and deadline children have multiple allowed CPUs because
Linux bypasses the class selection callback for a single-CPU mask. Each class
is restored before the next one is selected. These are diagnostic execution
counts; the client column `wakeups` counts completed pipe exchanges.
The runner's `--timeout-seconds` includes complete source-registry export;
increasing that watchdog does not change source contracts or verifier limits.

`--group --lifecycle-from <previous-methods.csv>` selects every previously
unobserved built method and retains the fair entry-address control. This
diagnostic uses the same Session library and tools/rt.py session command.
Each marked window observes the whole guest, including idle tasks and kernel
threads. The workload offlines/onlines CPU 3, checks the state readbacks, and
makes each child yield once before exit. READ closes the observation window;
RCU synchronization drains its readers before snapshot/reset. Counts have
no per-process attribution or timing claim. The original parent-only mode
retains its separate regression. [Lifecycle steps and CSVs](../../experiments/rt-linking/scheduler-lifecycle-20261026/analysis.md).

The affinity diagnostic also accepts `group <method_count>` for a smaller
prepared set without CPU hotplug. The [combined object and scheduler check](../../experiments/rt-linking/object-scheduler-20261026/analysis.md)
uses four methods, three shared class journals and live mixed inode/socket
views in one Session. Its two rounds reverse which code module retires first.
The default 32-method group and lifecycle modes retain their earlier counts.

`runtime.process.scheduler_hotplug_check` uses `hotplug.c` to exercise the
original deadline and RT runqueue online/offline callbacks through real CPU
hotplug. The existing tracer's all_tasks mode observes the kernel threads
that perform those transitions. Each window restores CPUs 1–3 and checks
ordinary/FIFO child policy, CPU and results; the existing built-in observer
checks all class bytes, addresses and ordering. Two two-method class journals
select and restore each unchanged-source generation. Separate native boots
match both functional observations and each callback's per-CPU counts. The
module retains its ordinary .smp_locks records; no instrumentation is added
to the version bodies and no timing claim follows. [Steps and CSVs](../../experiments/rt-linking/scheduler-hotplug-20261027/analysis.md).

The [read-only class execution/CSVs](../../experiments/rt-linking/function-address-20261027/analysis.md) add preempt.c: a lower-priority FIFO parent wakes a higher-priority child on each CPU and requires completion before write returns. The Session/rt session runner exercises two unchanged-source wakeup_preempt_rt generations against the exported original rt_sched_class. Both generations preserve class tables and runqueues, match separate native preemptions and retire. The initial short guests, diagnostic progress and final four-GiB watchdog settings are retained; probes supply execution counts, not performance.
