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
