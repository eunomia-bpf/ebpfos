# Link every remaining ready scheduler arrival

**267 functions linked in place together (+9):225 kernel/sched plus42 across
11 other source modules.** Across this RT continuation the set grows254→267.
Canonical BusyBox membership grows67→68/1,012; these are bound members, not
measured execution coverage. [Every binding and cost columns](../../archive/experiments/rt-live/ready267-data/functions.csv),
[module counts](../../archive/experiments/rt-live/ready267-data/modules.csv), [intake](../../archive/experiments/rt-live/ready267-data/ready-intake.csv).

SCH finished its [remaining scoped scheduler replay](../../archive/experiments/sch-file-link/native-link-20261016/analysis.md)
while RT published the preceding258-entry result. Take every newly ready name
at the next switch point: update_curr_fair, choose_idle_cpu, need_active_balance,
__update_idle_core, print_cfs_stats, dl_task_needs_bw_move,
dl_task_check_affinity, sugov_is_governor and call_cpuidle. All nine share one
arrival journal. No function-specific activation code/configuration, image
change, compiler or manager rebuild is needed. choose_idle_cpu is the new
canonical BusyBox member. [Names, source files and actual load outcomes](../../archive/experiments/rt-live/ready267-data/candidates.csv).

All258 handoff resident triples match RT's selected residents byte for byte,
including optimized atomic bodies and corrected operand-stability IR. The
execution ELF and boot image are also identical. Generic resident preference
keeps RT's owned copies and takes only the nine new names; no older duplicate
replaces an optimized body. All new triples are copied into retained RT raw
artifacts. [Handoff comparison](../../archive/experiments/rt-live/ready267-data/handoff-residents.csv),
[retained residents](../../archive/experiments/rt-live/ready267-data/retained-residents.csv).

Raw: `results/rt-ready267-20261016-01/`. Three fresh owned four-vCPU/2GB KVM
boots run native Linux separately, normal switching and forced failure. Both
compiled arms freshly admit/link267, keep267 active together and restore267.
Load refusals, cold errors and controller errors are zero. The existing234
per-journal capacity holds258 initial residents as234+24; all nine arrivals
share the third journal. This is scoped on-demand intake, not one whole-module
journal or a whole-image batch. [Arms](../../archive/experiments/rt-live/ready267-data/arms.csv),
[progress](../../archive/experiments/rt-live/ready267-data/progress.csv), [journals](../../archive/experiments/rt-live/ready267-data/journals.csv).

All5,622 entry-byte checks pass, including actual direct-JMP targets, invalid
wave preservation, both versions, reverse rollback and native-byte restoration.
[Entry bytes](../../archive/experiments/rt-live/ready267-data/entry-bytes.csv). Native completes two BusyBox
blocks. Normal switching completes39 including two at267; forced failure
completes32 plus199 partial bytes. Every complete body equals native; partial
output receives no complete-block credit. [Workload](../../archive/experiments/rt-live/ready267-data/workload.csv).
Source scheduling objects and layouts remain in place.

The actual new JIT bodies, loaded callees and native paths contain3,298 decoded
instructions, with14 aligned static oracle caller edges. The reader resolves
JIT native calls against the actual execution ELF, dumps separate native
oracle/L1 bodies and callers, and follows straight-line native tail forwarders.
[Extents](../../archive/experiments/rt-live/ready267-data/code-counts.csv),
[every instruction](../../archive/experiments/rt-live/ready267-data/instructions.csv),
[transfers](../../archive/experiments/rt-live/ready267-data/calls.csv), [callers](../../archive/experiments/rt-live/ready267-data/native-callers.csv).
These are possible static paths, not observed stacks, instruction execution
counts or a latency distribution. No body optimization is claimed here.

The [resident-preservation fix](resident-refusal-analysis.md) remains in use;
its real refused-update control stays separate because this intake refuses no
load. The [native-global inline refusal](native-forwarder-refusal-analysis.md)
still records the missing native-call trust proof and the retained mutex
forwarding body. No check is weakened to remove that frame. No new native
body source, kernel, JIT, verifier, budget, capacity or KOperation change.
The image retains its historical2,048-subprogram cap; it is not pristine
upstream256-budget evidence.

Per-function hits, source return/state differentials, failed individual
differentials and per-call median/tail costs remain unmeasured in this RT run.
All cost columns stay blank and new timing samples are zero; EV's observations
retain their original cohorts. Every source entry still has one five-byte
direct JMP; resolution/version/quiescence work stays cold, adding no manager,
lookup, ticket, lock, atomic or counter per source call. Independent compiled
graphs retain their existing local imports. Complete scheduler-stack drain,
physical retirement, source-effect undo and layout migration remain open.
Binding counts include original instrumentation and forwarding bodies; no
whole-set logic reclassification or few-nanosecond speed claim is made.

Current manifest: `results/rt-ready267-20261016-01/current-functions.json.gz`.
All267 triples are RT-owned. Execution image remains
`.build/rt-whole-scheduler-20261016-01/native-complete-image/`; controller
remains `arrivals/controller-resident` in the same RT root. Latest complete
KVM output and exact nine-arrival/runtime inputs remain under this raw run.

Initial progress publication stopped before a commit because EV had replaced the working STATUS block. Recovery retains the already written RT prefix, updates only counts/evidence separately on HEAD and the working draft, and preserves EV's unstaged changes. Raw doc-update-refusal.json.gz records this host-only stop; it adds no execution or timing result.

After this result/CSV push, removed254926472 logical bytes across2723 files: finished ready267 scratch and pushed prior ready258 verifier/transport bulk. All267 current triples, operational fixed controller, latest full KVM output, actual JIT/export/code, exact source/controls and open mutex refusal remain. Two RT build roots remain. [Inventory](../../archive/experiments/rt-live/ready267-data/retirement.csv).

After the [cold-refusal successor](cold-resident-analysis.md) pushed, its [inventory](../../archive/experiments/rt-live/cold-resident-data/retirement.csv) retires this run's superseded verifier/transport bulk. Every selected triple, actual JIT/export/code and exact intake inputs remain; the successor retains the latest complete KVM output.
