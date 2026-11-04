# Link every ready scheduler arrival over the optimized RT set

**254 functions linked in place together (+24):212 kernel/sched plus42 across
11 other source modules.** Canonical BusyBox membership grows60→65/1,012;
this counts members of the bound set, not measured execution coverage.
[Every binding and cost columns](../../archive/experiments/rt-live/ready254-data/functions.csv),
[module counts](../../archive/experiments/rt-live/ready254-data/modules.csv).

SCH's completed [254-entry handoff](../../archive/experiments/sch-file-link/files-descriptor-20261016/analysis.md)
arrived while the preceding compiler correction was being published. The
normal generic union retains RT's230 residents—including its smaller atomic
bodies and corrected final IR—and takes every new ready name from that
handoff. All24 arrive together in one journal. No function-specific setup,
new compiler rule, manager capacity, kernel or verifier change is needed.
The existing per-journal capacity234 accommodates the230 initial set and
24-entry arrival separately;254 are active together. This is scoped runtime
intake, not a whole-image batch or24 new WK admissions.
[Intake](../../archive/experiments/rt-live/ready254-data/ready-intake.csv),
[all retained residents](../../archive/experiments/rt-live/ready254-data/retained-residents.csv).

Raw: `results/rt-ready254-20261016-01/`. Three owned four-vCPU/2GB KVM boots
run native Linux separately, normal switching and forced workload failure.
Both compiled arms freshly load and bind254 with zero load refusals, zero
cold-link errors and zero controller errors. They keep all230 residents
while publishing/updating the new24, then restore254 in reverse journal
order. All3,920 entry-byte checks pass, including actual direct-JMP targets,
invalid-arrival preservation of the resident set and native restoration.
[Arms](../../archive/experiments/rt-live/ready254-data/arms.csv), [progress](../../archive/experiments/rt-live/ready254-data/progress.csv),
[journals](../../archive/experiments/rt-live/ready254-data/journals.csv), [entry bytes](../../archive/experiments/rt-live/ready254-data/entry-bytes.csv).

The positive arm has32 complete BusyBox blocks including two at the full254
cohort; forced failure has29 plus25 partial bytes; native has two. Every
complete body equals native. Partial output gets no complete-block credit.
[Workload](../../archive/experiments/rt-live/ready254-data/workload.csv). Existing scheduler workers, CPU hotplug,
file/fork/console/signal operations continue through cold preparation and
publication. Source scheduling objects and layouts stay in place. Existing
stop-machine publication and retained old graphs do not establish complete
scheduler-stack drain, physical retirement, source-effect undo or migration.
No new KOperation or verifier/budget change; this borrowed image retains its
historical2,048-subprogram cap and is not pristine stock256-budget evidence.

The new source entries span six files:

| Source | New entries |
|---|---:|
| kernel/sched/core.c |11|
| kernel/sched/fair.c |1|
| kernel/sched/swait.c |5|
| kernel/sched/wait.c |4|
| kernel/sched/wait_bit.c |2|
| kernel/sched/syscalls.c |1|

[Exact names and source files](../../archive/experiments/rt-live/ready254-data/candidates.csv),
[file counts](../../archive/experiments/rt-live/ready254-data/new-source-files.csv). This includes schedule,
preempt_schedule_irq, schedule_idle, the I/O and RT-mutex scheduling entries,
wait/swait completion paths, sched_balance_trigger and sched_getaffinity.
It also includes the original instrumentation entry __trace_set_current_state;
254 is a function-binding count, not254 scheduler-logic bodies. The latest
RT observer measurements remain EV's separate224-entry cohort; this run adds
no observed-source-execution classification. The five new canonical BusyBox
members are schedule, sched_balance_trigger, prepare_to_swait_event,
finish_swait and finish_wait.

Every old ELF/owner-table/final-IR triple remains unchanged. Resident preference
keeps the [13-instruction/38-byte atomic reduction](atomic-branch-analysis.md)
and its [operand-stability correction](atomic-stability-analysis.md), rather
than replacing them with older duplicates from SCH. All24 new triples are
copied into this run's retained artifacts; the current254-entry manifest has
no dependency on the temporary intake directory. The handoff contains ready
objects, so its other preparation/load refusals are not reoffered here and
remain native. No typed native contract or source guard is bypassed.

The actual new JIT roots, loaded callees and native bodies contain3,124 decoded
instructions. Full native caller dumps retain209 aligned static edges,
including existing scheduler callers. [Extents](../../archive/experiments/rt-live/ready254-data/code-counts.csv),
[every instruction](../../archive/experiments/rt-live/ready254-data/instructions.csv), [calls](../../archive/experiments/rt-live/ready254-data/calls.csv),
[native caller edges](../../archive/experiments/rt-live/ready254-data/native-callers.csv). Static edges are
possible paths, not measured hits or a unique executed stack. Generated read
helpers have no original native symbol; missing native bodies do not mean
zero native cost. The generic reader also retains the existing descriptor
operand/register census without changing bytecode or JIT code.

Source-function hits, individual source return/state differentials, failed
individual differentials and per-call median/tail costs remain **unmeasured**.
All cost columns stay blank and every arm has zero new timing samples. This
run supports bounded workload equality and direct binding, not per-function
semantic proof or a few-nanosecond cost claim. Each bound entry still has one
five-byte direct JMP; resolution/version/quiescence work stays cold, with no
manager, lookup, ticket, counter, lock or atomic added per source call. Source
synchronization and compiler checks remain part of the bodies. Independently
loaded compiled graphs retain their existing imports until explicitly relinked;
this step does not rewrite their local copies or claim a complete scheduler.

After the254-entry result/CSV push, removed228015335 logical bytes across2492 files: finished ready254 scratch and superseded230 stability-run verifier/transport bulk. All254 current triples, latest complete KVM/code, exact incoming/compiler controls, prior JIT/export dumps and open failure handoffs remain. Two RT build roots remain for active shared inputs. [Removal inventory](../../archive/experiments/rt-live/ready254-data/retirement.csv).

After the [resident-preserving successor](resident-refusal-analysis.md) pushed, its [inventory](../../archive/experiments/rt-live/resident-refusal-data/retirement.csv) retires this run's superseded verifier/transport bulk. Actual JIT/export/code and exact inputs remain; the rejected-inline run also retains both original and refused mutex verifier logs. Latest complete KVM output belongs to that successor.
