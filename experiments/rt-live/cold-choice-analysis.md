# Select every independently callable loaded version

**281 functions linked in place together, unchanged:237 kernel/sched plus44
across11 other source modules;72 canonical BusyBox members/1,012.** The explicit
control links280 before and281 after this repair. This recovers a discarded
eligible binding in that control, not a new distinct canonical function.
All281 prior rows and ELF/authority/final-IR triples stay exact.
[Bindings/cost columns](../../archive/experiments/rt-live/cold-choice-data/functions.csv),
[modules](../../archive/experiments/rt-live/cold-choice-data/modules.csv), [before/after](../../archive/experiments/rt-live/cold-choice-data/before-after.csv).

The [preceding repair](second-arrival-analysis.md) selects the second graph
when the first fails loading. It still drops a callable second graph when both
load but the first lacks the requested export or fails cold callable resolution.
The generic controller now tries the offered pair, the first independently,
then the second independently. Every attempt resolves its own actual exported
ID and goes through the unchanged L1 native prototype/context/entry checks.
A successful candidate occupies both journal slots. Uncertain transport or
release ownership still stops publication; it never triggers another selection.
No failed graph is bound and no per-function runtime case is added.
[Controller](ondemand_switch.cpp), [all selection legs](../../archive/experiments/rt-live/cold-choice-data/selections.csv).

The absent-export controls use real, unmodified, independently admitted lock
and unlock graphs with equal void(void) C signatures: the requested unlock's
first object exports lock, while its second exports the actual unlock; the
reverse control retains lock when its offered second exports unlock. Neither
body/metadata is renamed or rewritten. These are explicit negative offers,
not source replacement handoffs. Existing replenish_dl_new_period (fully loaded,
no native ftrace site) and i8042_command (actual pointer-trust load refusal)
remain separate negative controls. No native trace address is invented.

Raw:`results/rt-cold-choice-20261016-01/`. Four fresh four-vCPU/2GB KVM boots:
before compiled control, then separate original native Linux, corrected normal
activation and corrected injected workload failure. All283 logical names are
offered;282 have an admitted graph, one fails both loads. Before keeps/restores
280/236 scheduler with1,400 matching entry checks and0 controller errors.
Both corrected compiled arms link237 scheduler/281 total, switch and restore
all281 in one journal each, with **2,810 matching entry-byte checks** and0
controller errors. One logical cold-entry refusal and one load refusal remain.
[Arms](../../archive/experiments/rt-live/cold-choice-data/arms.csv), [journals](../../archive/experiments/rt-live/cold-choice-data/journals.csv),
[corrected bytes](../../archive/experiments/rt-live/cold-choice-data/entry-bytes.csv),
[before bytes](../../archive/experiments/rt-live/cold-choice-data/before-entry-bytes.csv).

For unlock, pair/first-only resolution returns ENOENT locally because that
first object lacks the requested BTF export: no L1 request or lease is issued.
Second-only resolution then succeeds through one actual L1 cold request and
clean release. Both journal targets are its actual second graph. The reverse
control succeeds through the first-only cold check. Deadline still gets three
actual L1 ENOENT responses per corrected arm, all descriptor−1/transport0, and
stays unlinked. Input still rejects both copies at14 instructions with R1 must
be referenced or trusted at _raw_spin_lock_irqsave; no cold request follows.
The three offered-resolution failures include local missing-export results;
they are not three kernel refusals or three lost functions. Load/admission,
export resolution, entry availability and actual binding counts stay separate.
[Exact selections/requests](../../archive/experiments/rt-live/cold-choice-data/selections.csv),
[distinct counts](../../archive/experiments/rt-live/cold-choice-data/intake.csv).

Native completes2 BusyBox blocks; normal
39 including2 at281;
forced failure37 plus42 partial
tail bytes. Every complete body equals separate native Linux. The before
control's36 complete blocks also match. Partial output gets no
completed-block credit. [Current workload](../../archive/experiments/rt-live/cold-choice-data/workload.csv),
[before workload](../../archive/experiments/rt-live/cold-choice-data/before-workload.csv).

The old collector asserts that a selected second graph implies a first-load
failure. Replaying it on the corrected actual guest receipts reproduces that
assertion with both loads0. The corrected reader requires the failed pair and
first-only resolutions, successful second-only cold check, matching selected
objects/authority/IDs/targets and all existing journal/byte/workload checks.
Two read-only legacy replays, on the previous first-load-refusal and latest
BusyBox-intake guests, preserve each exact281-row canonical manifest; no extra
guest or new execution credit.
[Reader controls](../../archive/experiments/rt-live/cold-choice-data/reader-controls.csv),
[legacy replays](../../archive/experiments/rt-live/cold-choice-data/legacy-readers.csv).

The old code reader also assumes an unlinked root was dumped from its first
graph. It fails FileNotFoundError on the before control's missing first export.
The correction follows the actual root export in the first or second stock JIT
dump and that graph's original snapshot/input receipt, rather than the failed
journal selection. Both before roots remain jit-unlinked:426 decoded rows,
no binding credit. Current readback includes1326 decoded instructions and
five complete aligned native static caller edges. The previously unlinked and
now linked unlock root remain19 instructions/70B, and its compiled slowpath
forwarder9/27B; both actual machine bodies agree after known transfer-address
normalization. Nothing was removed from either body. Native root9/44B and the
existing three-instruction C-ABI forwarder remain visible.
[Machine comparison](../../archive/experiments/rt-live/cold-choice-data/loaded-code-comparison.csv),
[all extents](../../archive/experiments/rt-live/cold-choice-data/code-counts.csv),
[all instructions](../../archive/experiments/rt-live/cold-choice-data/instructions.csv),
[transfers](../../archive/experiments/rt-live/cold-choice-data/calls.csv),
[whole native callers](../../archive/experiments/rt-live/cold-choice-data/native-callers.csv).

[All31 root/compiled-forwarder/native-boundary instructions and origins](../../archive/experiments/rt-live/cold-choice-data/instruction-attribution.csv)
identify landing/frame work, descriptor-only R13 saves, argument copies,
global address materialization, atomic-result comparison and boundary calls.
Original source work remains separate. These static paths are not observed
stacks, function-hit counts or per-call latency. The missing lifetime/context
proof for removing the forwarding boundary is not waived by this selection fix.
No instruction, speedup or few-nanosecond cost improvement is claimed.

The manager's seven compared executable/relocation/map/data/license/symbol
sections remain identical. All changes are cold selection and readback; the
installed entry still uses one5-byte direct JMP and no per-call controller,
program-run wrapper, lock, atomic, lookup, ticket, counter or version test.
Source synchronization/checks remain. [Manager](../../archive/experiments/rt-live/cold-choice-data/manager-sections.csv).
The host report initially duplicated the existing patch-phase column; its exact
failed script/receipt and corrected run_phase column are retained, with0 guests
rerun and no execution change.

Per-function source return/state differentials, failed individual differential
count, hits and median/tail costs remain unmeasured in this run. All cost cells
stay blank; new timing samples0. Existing EV281 observed92 originals and two
filesystem cost distributions stay with [that prior cohort](../../archive/history/wk-runs/wk-runtime-progress-20261015/ev23-readback.md).
No new timing study, whole-image batch, compiler/kernel/verifier/JIT/budget/
registration/KOperation rule change occurs. The actual image is the retained
`results/rt-rebind-20261016-01/execution-image/`:Linux7.1.8 build6 native aggregate
with1edf428f2 entry preparation and the older function-contract header.
LLVM18.1.3/BPFv4 source bodies, BPFv3 cold manager; historical2,048-subprogram
cap unchanged, not pristine upstream256 evidence.

State/layout stay in place. Stock ftrace text writes precede the following
stop-machine publication point; not all writes happen stopped. Published old
graphs remain retained for suspended frames; complete drain/reclamation,
effect undo and layout migration stay open. Immutable internal compiled calls
keep their bindings until callers are re-emitted.

Canonical:`results/rt-cold-choice-20261016-01/current-functions.json.gz`.
Before/current guest outputs, actual negative controls, before-unlinked/current
JIT/code and exact original/corrected source/tools are retained. inputs.zip
contains the verified readers and controller plus recipes. Reusable capacity283
controller/manager are promoted under
`.build/rt-whole-scheduler-20261016-01/arrivals/cold-choice/`;283 is the offer
capacity, not linked coverage. Finished scratch retires after analysis/extract
push and a complete before-deletion inventory;two RT build roots remain.

After feature `b493de097` and extracts were pushed, removed the finished
cold-choice scratch:2,341 files/354,457,812 logical bytes.
The complete per-file inventory preceded deletion. All281 canonical triples,
actual image, promoted tools, source/controls archive, full current and
before KVM and code readback remain. Two RT build roots remain.
[Retirement](../../archive/experiments/rt-live/cold-choice-data/retirement.csv).
