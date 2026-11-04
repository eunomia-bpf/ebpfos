# Link the newly verified deadline update at the next switch

**279 functions linked in place together (+1 RT cohort):237 kernel/sched plus42
across11 other source modules;70 canonical BusyBox members/1,012 (+1).** Consume
SCH's already measured `update_deadline`; this is not a second distinct global
admission gain. Preserve all278 preceding RT manifest rows and artifact triples
exactly. [Functions and unmeasured cost columns](../../archive/experiments/rt-live/admitted279-data/functions.csv),
[modules](../../archive/experiments/rt-live/admitted279-data/modules.csv), [residents](../../archive/experiments/rt-live/admitted279-data/retained-residents.csv),
[intake](../../archive/experiments/rt-live/admitted279-data/ready-intake.csv).

The committed [SCH handoff](../sch-file-link/admitted-intake-20261016/analysis.md)
contains this one new eligible entry. Its40 compiled-only providers are not
additional verified entries. Rebase the new graph from SCH's retained image to
the actual RT image using the generic image/field/native-ABI tools, then offer
it in the next completion snapshot. BPF source-body text stays768B; image-local
encodings and field IDs change. No whole-module completion is required.
[Rebase](../../archive/experiments/rt-live/admitted279-data/rebase-census.csv), [arrival](../../archive/experiments/rt-live/admitted279-data/candidates.csv).

Raw:`results/rt-admitted279-20261016-01/`. Three fresh four-vCPU/2GB KVM boots
run separate original native Linux, normal switching and forced workload failure
on the same retained RT image. Each compiled arm admits all279 independently,
publishes278 residents first and the single new arrival next, reaches279 active
together and restores279 through two journals. Load/cold/controller errors0;
278 repeated resident observations are recognized without rebinding their
artifacts. **All4,458 entry-byte checks pass**, covering direct selected targets,
invalid/stale preparation preservation and native restoration.
[Arms](../../archive/experiments/rt-live/admitted279-data/arms.csv), [switch points](../../archive/experiments/rt-live/admitted279-data/progress.csv),
[journals](../../archive/experiments/rt-live/admitted279-data/journals.csv), [check parts](../../archive/experiments/rt-live/admitted279-data/entry-byte-parts.csv).

Native completes two BusyBox blocks; normal38 including two after the final
279-entry switch; forced39 plus199 partial tail bytes. Every complete workload
body equals separate native output. The partial tail receives no credit.
[Workload](../../archive/experiments/rt-live/admitted279-data/workload.csv). Installed bindings and canonical path
membership do not establish function hits, source return/state equivalence or
per-call cost. Individual hit/differential/median/tail columns remain unmeasured;
new timing samples0. No timing study or whole-image batch ran.

The earlier RT offer of this name refused a write in its imported avg_vruntime.
The fresh accepted offer has **identical source-body .text and field authority
when both are rebased to this same RT image**, but different BTF and source IR.
Its actual root cfs_rq argument changes from `arg:untrusted` to the stricter
`arg:trusted` plus `arg:nullable`; the other root and imported-helper arguments
keep their trusted/nullable tags. The load caller changes from a private
256-byte `__wk_arg_0` global to the actual `runqueues` per-CPU storage, using
helper154 and its cfs_rq member at128; the task producer remains helper158 with
its sched_entity member at128. The old inferred-read-object attribute is absent
from the fresh root. These are different checked input contracts and producers,
not a bytecode-isolated verifier fix. RT consumes the committed fresh graph;
it does not relabel the old pointer or weaken its refusal. Compiled calls must
satisfy the stronger interface and the native-entry ABI is checked independently.
The load-only producer is not the replacement's ordinary call path.
[Comparison](../../archive/experiments/rt-live/admitted279-data/prior-offer-comparison.csv),
[actual ELF tags](../../archive/experiments/rt-live/admitted279-data/entry-tags.csv); exact old/fresh IR, objects and
section dumps are archived in inputs.zip; old negative verifier logs remain at
`results/rt-ready279-20261016-01/kvm/{compiled,failure}/update_deadline-*.verifier.gz`.
The upstream constant-formal import rule did not cause this arrival's admission,
as SCH's own before/after evidence states. The two I/O wrappers now reach a
stack-object pointer/lifetime verifier refusal; they are not linked by RT here.

The actual new root JIT is58 instructions/183B versus native27/94B; imported
avg_vruntime is126/431B versus50/159B. All338 decoded JIT/native/execution-image
instructions and their categories are extracted, including the existing extra
JIT frame/landing padding, source null-use guards, guarded global/pointer reads,
division lowering, register saves and source computations. No one-to-one surplus
claim is made for the remaining register-allocation differences. The two whole
native caller dumps are update_curr's direct call and yield_task_fair's tail
jump; these are static caller relations, not observed stacks. The compiled
root also calls its imported avg_vruntime directly. No optimization or current
few-nanosecond claim follows from this intake.
[Extents](../../archive/experiments/rt-live/admitted279-data/code-counts.csv),
[every instruction](../../archive/experiments/rt-live/admitted279-data/instruction-attribution.csv),
[transfers](../../archive/experiments/rt-live/admitted279-data/calls.csv), [callers](../../archive/experiments/rt-live/admitted279-data/native-callers.csv).
Ordinary invocation retains one existing5-byte native-entry JMP with no added
manager/program-run wrapper, lock, atomic, lookup, ticket, counter or version
check. The body overhead above remains; no added runtime is used per call.

Two host setup failures are retained without execution credit. A copied recipe
incorrectly asserted that an arrival could not be a new canonical BusyBox member;
update_deadline is one. The dependent runner was then launched before that
failure was inspected and stopped during preparation on the missing controller.
Neither launched QEMU. Remove the erroneous membership assumption, complete the
controller build, then run the successful three boots above sequentially.
[Diagnostics](../../archive/experiments/rt-live/admitted279-data/setup-diagnostics.csv).

Execution image:`results/rt-rebind-20261016-01/execution-image/`, frozen
Linux7.1.8 build6 native aggregate with1edf428f2 entry preparation and the
previous frozen function-contract header. Compiler emission remains LLVM18.1.3/
BPFv4, cold manager BPFv3. The historical2048 subprogram cap remains unchanged;
this is not pristine upstream256 evidence. Concurrent compiler/kernel work is
excluded from the frozen run. No RT compiler, kernel, verifier, JIT, budget,
native-registration or KOperation rule changes. Native boots use original Linux
bodies separately with activation off.

Runqueue/task layouts and state stay in place. Stock ftrace batch text writes
precede the stop-machine publication point; not all writes occur stopped. Old
published graphs remain retained for suspended frames. Full stack drain,
physical reclamation, source-effect undo and layout migration remain open.
Immutable internal compiled calls retain bindings until callers are re-emitted.

Canonical manifest:`results/rt-admitted279-20261016-01/current-functions.json.gz`:
278 prior triples unchanged, new stable triple under this run's artifacts/.
Exact source, graph, runtime tools, snapshots, recipe and prior-offer comparisons
are frozen in inputs.zip; inherited compiler tools come from SCH's committed
compiler.zip. Promoted capacity279 controller/manager live under
`.build/rt-whole-scheduler-20261016-01/arrivals/admitted279/`. Full current KVM,
selected code/caller dumps and prior refusal controls remain. Finished owned
scratch and cited prior superseded positive transport/verifier bulk retire only
after this analysis and CSVs are pushed, with a complete inventory before removal.
Two RT build roots remain.

After feature `5cabd7e14` and its extracts were pushed, removed finished
admitted279 scratch:1,754 files/263,935,272 logical bytes, plus cited prior
missing-export main-arm superseded positive verifier/transport bulk:1,114 files/
7,682,574 logical bytes. The [summary](../../archive/experiments/rt-live/admitted279-data/retirement.csv) totals
2,868 files/271,617,846 logical bytes. The complete per-file inventory was saved
before deletion. All279 stable artifact triples, promoted tools, actual image,
exact source/old-fresh contract archive and current full KVM outputs remain.
Missing-export before-bug evidence and both arrival controls, and the older
update_deadline refusal logs, are excluded from pruning. Two RT roots remain;
no count, execution or cost result changes.

After the successor [BusyBox arrival intake](busybox-arrivals-analysis.md) and
extracts were pushed as `c35d435fc`, removed this run's superseded positive
verifier/transport bulk:1,124 files/7,732,449 logical bytes. The complete
pre-deletion inventory and [extract](../../archive/experiments/rt-live/busybox-arrivals-data/retirement.csv) are
retained with the successor. update_deadline's accepted first/second verifier
logs in both arms, old/fresh contract readback, source/code/caller artifacts,
entry journals and exact source/tool archives remain. No result changes.
