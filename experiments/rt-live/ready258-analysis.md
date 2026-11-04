# Link all four ready arrivals on the complete native boundary

**258 functions linked in place together (+4):216 kernel/sched plus42 across
11 other source modules.** Canonical BusyBox membership grows65→67/1,012;
these are linked members, not measured source execution coverage.
[Functions and cost columns](../../archive/experiments/rt-live/ready258-data/functions.csv),
[module counts](../../archive/experiments/rt-live/ready258-data/modules.csv), [intake](../../archive/experiments/rt-live/ready258-data/ready-intake.csv).

SCH's [complete native-image handoff](../../archive/experiments/sch-file-link/native-link-20261016/analysis.md)
and [three new core admissions](../../archive/experiments/sch-file-link/native-link-20261016/core-results/analysis.md)
arrived during RT's resident-preservation cleanup. Four names are new to RT:
account_system_index_time, ttwu_queue_wakelist, resched_cpu and
call_function_single_prep_ipi. Every ready arrival enters one journal at the
next switch point; no per-function activation code or configuration is added.
The wakeup/IPI helpers ttwu_queue_wakelist and
call_function_single_prep_ipi are the two new canonical BusyBox members.
[Exact source files and load outcomes](../../archive/experiments/rt-live/ready258-data/candidates.csv).

These entries require SCH's complete native boundary image, which appends the
existing RT entry-link substrate to P's native aggregate. RT copies that exact
execution ELF/boot image into its owned active root and uses SCH's checked
image/field rebinding. The handoff's old254 inputs are exactly RT's selected
254 ELF/authority inputs, including its smaller atomic bodies and corrected
expected-value IR. RT keeps all254 rebased resident triples, without reverting
to older SCH duplicates, and copies the four new triples into retained raw
artifacts. No RT compiler, native-body source, verifier, JIT, budget, manager
capacity or KOperation change is needed.
[Input preservation](../../archive/experiments/rt-live/ready258-data/source-preservation.csv),
[all rebased residents retained](../../archive/experiments/rt-live/ready258-data/retained-residents.csv).
Physical ELF addresses/IDs and owner offsets change with the image; this is
not a byte-identical cross-image comparison or a new WK admission study.

Raw: `results/rt-ready258-20261016-01/`. Three fresh owned four-vCPU/2GB KVM
boots run the unchanged native oracle separately, normal switching and forced
failure. Each compiled arm freshly loads258 pairs, keeps258 active together
and restores258. Load refusals, cold errors and controller errors are all zero.
The existing234-entry per-journal capacity holds the254 initial residents in
two journals (234+20); all four arrivals share a third. This is scoped on-demand
intake, not one whole-module journal or a whole-image batch.
[Arms](../../archive/experiments/rt-live/ready258-data/arms.csv), [progress](../../archive/experiments/rt-live/ready258-data/progress.csv),
[journals](../../archive/experiments/rt-live/ready258-data/journals.csv).

All5,508 entry-byte observations pass: actual direct-JMP targets, invalid-wave
preservation of earlier residents, version updates, reverse journal rollback
and native-byte restoration. [Entry bytes](../../archive/experiments/rt-live/ready258-data/entry-bytes.csv).
Native completes two BusyBox blocks. Normal switching completes35 including
two at258; forced failure completes30 plus279 partial bytes. Every complete
body equals native; partial output receives no complete-block credit.
[Workload](../../archive/experiments/rt-live/ready258-data/workload.csv).

The fixed controller from the [refused-update step](resident-refusal-analysis.md)
remains in use. No rejection occurs here, so its resident-preservation branch
is not credited as another test of that branch. The earlier real native-global
trust refusal and retained forwarding frame remain open evidence, not a
claimed optimization. The generic code reader resolves native call addresses
against the actual execution image and retains separate oracle/L1 body and
caller dumps. The four new roots and their dumped paths contain1,400 decoded
instructions, with five aligned static oracle caller edges.
[Extents](../../archive/experiments/rt-live/ready258-data/code-counts.csv),
[every instruction](../../archive/experiments/rt-live/ready258-data/instructions.csv),
[transfers](../../archive/experiments/rt-live/ready258-data/calls.csv), [callers](../../archive/experiments/rt-live/ready258-data/native-callers.csv).
These are possible paths, not an executed stack or a latency distribution.

Source-function hits, individual return/state differentials, failed individual
differentials and median/tail per-call costs remain unmeasured in this RT run.
All cost columns stay blank and new timing samples are zero. EV's separate
observations retain their original cohorts. Each activated entry still uses
one five-byte direct JMP; binding, version checks and stop-machine publication
stay cold, with no manager, ticket, lookup, lock, atomic or counter added per
source call. Independent compiled graphs retain their existing local imports.
Source scheduling objects/layouts remain in place. Complete scheduler-stack
drain, source-effect undo, physical retirement and migration are not established.
The borrowed image retains its historical2,048-subprogram cap; this is not
pristine upstream256-budget evidence. Binding counts include original
instrumentation and forwarding bodies; no new whole-set classification or
few-nanosecond speed claim is made.

The current manifest is `results/rt-ready258-20261016-01/current-functions.json.gz`.
Its258 artifact triples are RT-owned. Active execution image:
`.build/rt-whole-scheduler-20261016-01/native-complete-image/`; operational
controller remains `arrivals/controller-resident` in that same RT root.

After this result/CSV push, removed236050991 logical bytes across2632 files: finished ready258 scratch and pushed prior resident-refusal verifier/transport bulk. All258 current triples, operational fixed controller, latest full KVM output, actual JIT/export/code, exact source/controls and open mutex refusal remain. Two RT build roots remain. [Inventory](../../archive/experiments/rt-live/ready258-data/retirement.csv).

After the [267-entry successor](ready267-analysis.md) pushed, its [inventory](../../archive/experiments/rt-live/ready267-data/retirement.csv) retires this run's superseded verifier/transport bulk. Actual JIT/export/code and exact inputs remain; the rejected-inline run also retains both original and refused mutex verifier logs. Latest complete KVM output belongs to that successor.
