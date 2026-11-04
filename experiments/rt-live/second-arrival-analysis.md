# Link an admitted second version after the first load refuses

**281 functions linked in place together:237 kernel/sched plus44 across11
other source modules;72 canonical BusyBox members/1,012.** The count and all281
canonical artifact triples stay unchanged. A paired-version control links280
before the repair and281 after. This recovers a dropped eligible binding in
that control, not a new distinct function beyond the published281.
[Bindings and cost columns](../../archive/experiments/rt-live/second-arrival-data/functions.csv),
[modules](../../archive/experiments/rt-live/second-arrival-data/modules.csv),
[before/after](../../archive/experiments/rt-live/second-arrival-data/before-after.csv).

The cold controller previously required the first version to load. Even when
its second version independently admitted, a failed first load discarded both.
The generic linker now selects the admitted second graph for both journal
slots in that case. It resolves the actual selected BTF ID and retains the
actual selected program, object, authority and JIT dump identities. The ordinary
native entry/prototype/context checks and invalid-batch control remain. No
failed graph is bound; no per-function case or adapter is added. The existing
rejected-second policy still retains the admitted first graph. Both failed
loads remain ineligible; a loaded graph still needs a callable entry.
[Controller](ondemand_switch.cpp), [actual selection](../../archive/experiments/rt-live/second-arrival-data/candidates.csv).

The actual first object is the retained rejected mutex-inline candidate from
`results/rt-native-forwarders-20261016-01/changed-inputs.zip`. Its historical
pointer-trust refusal is not its result in this image: the older object catalog
now causes **kernel btf_id33903 is not a function**, load−22 at0 processed
instructions. That exact failure is preserved in all three compiled boots.
The second object is the current unchanged verified sched_domains_mutex_lock,
which loads0. A host assertion initially expected the historical trust wording;
its failure and the actual receipt are retained. This is a version-selection
repair, not a trust, catalog, compiler or verifier fix.
[Diagnostics](../../archive/experiments/rt-live/second-arrival-data/diagnostics.csv).

Raw:`results/rt-second-arrival-20261016-01/`. Four fresh four-vCPU/2GB KVM boots:
one before-control compiled boot, then separate original native Linux, corrected
normal activation and corrected injected workload failure. Before links/restores
280/236 scheduler through one journal, with1,400 matching entry checks,
one first-load refusal and zero cold/controller errors. Both corrected compiled
arms select the verified second graph, link237 scheduler/281 total together,
switch generations and restore281 through one journal each. The same expected
first-load refusal remains; retained_seconds1, cold failures0, controller errors0.
**All2,810 corrected entry-byte checks match**, including actual selected
JMP targets and restored native bytes. Total including the before control:
4,210 checks.
[Arms](../../archive/experiments/rt-live/second-arrival-data/arms.csv), [journal](../../archive/experiments/rt-live/second-arrival-data/journals.csv),
[entry bytes](../../archive/experiments/rt-live/second-arrival-data/entry-bytes.csv).

Native completes2 BusyBox blocks; corrected normal
45, including2 at281;
forced failure36 plus341 partial
tail bytes. Every complete body, including the before control's
39 blocks, equals separate native Linux.
Partial output receives no completed-block credit.
[Workload](../../archive/experiments/rt-live/second-arrival-data/workload.csv).

The collector retains both raw load outcomes, counts either admitted version,
and separately validates selected-second rows: failed first, successful second,
successful cold check, eligible binding, equal selected objects/authority/IDs
and equal journal targets. The tested canonical manifest remains exactly the
previous281 rows. The frozen old collector on these corrected KVM outputs
reproduces its first-only admission-count assertion; no guest is rerun for that
reader check. A replay on the preceding cold-entry run also passes:282 loaded
bodies/281 linked, ENOENT control still excluded, same281 canonical triples and
2,810 entry checks. That is a reader replay, not new execution.
The report helper also had an initial Python spacing/syntax error; its exact
script remains in raw and the correction ran without another guest.
[Reader/control receipts](../../archive/experiments/rt-live/second-arrival-data/diagnostics.csv),
[all retained triples](../../archive/experiments/rt-live/second-arrival-data/retained-residents.csv).

The code reader includes selected-second bindings automatically and follows the
actual selected dump. The root remains19 JIT instructions/
70B against native9/44B.
All900 decoded instructions, native boundary bodies and
2 aligned static native caller edges retain complete dumps.
Entry/frame work, global address materialization, argument transport,
atomic-result comparison and the slow-path forwarding frame remain.
R13 is saved/restored solely because one existing descriptor payload mentions
its encoded register nibble; ordinary executable operands never use R13.
[All28 JIT instructions and their origins](../../archive/experiments/rt-live/second-arrival-data/instruction-attribution.csv)
separate source work from glue/copies/spills/checks/forwarding. The423-instruction
native __mutex_lock body is shared source behavior, not framework overhead.
No body instruction or measured latency reduction is claimed.
[Body extents](../../archive/experiments/rt-live/second-arrival-data/code-counts.csv),
[each decoded instruction](../../archive/experiments/rt-live/second-arrival-data/instructions.csv),
[transfers](../../archive/experiments/rt-live/second-arrival-data/calls.csv),
[whole native callers](../../archive/experiments/rt-live/second-arrival-data/native-callers.csv).

The controller changes only cold preparation. The manager's seven compared
executable/relocation/map/data/license/symbol sections are identical. Whole
ELFs differ in source-path debug data; the initial whole-ELF assertion and
correct section comparison remain in raw. The source entry still adds one
5-byte direct JMP and no per-call manager, program-run wrapper, lock, atomic,
lookup, ticket, counter or version check. Source synchronization/checks remain.
[Manager sections](../../archive/experiments/rt-live/second-arrival-data/manager-sections.csv).

Per-function execution hits, return/state differentials, failed individual
differential count and median/tail per-call costs remain unmeasured. All cost
cells stay blank; timing samples0. No timing study, whole-image batch, compiler,
kernel, verifier, JIT, budget, registration or KOperation change occurs.
The missing-ftrace deadline root stays unlinked; this step does not repair
native entry availability or the remaining scheduler verifier failures.

Actual execution image:`results/rt-rebind-20261016-01/execution-image/`, frozen
Linux7.1.8 build6 native aggregate with1edf428f2 entry preparation and its older
function-contract header. Source emission remains LLVM18.1.3/BPFv4; cold manager
BPFv3. Historical2,048-subprogram cap stays unchanged, not pristine upstream256
evidence. Layout/state stay in place. Stock ftrace text writes precede the
following stop-machine publication point; not all writes occur stopped.
Published graphs remain retained for suspended frames; full drain/reclamation,
effect undo and layout migration stay open. Immutable internal compiled calls
keep their bindings until callers are re-emitted.

Canonical manifest:`results/rt-second-arrival-20261016-01/current-functions.json.gz`.
Exact before/corrected source, refused object/authority/IR, tools and recipes are
in inputs.zip. Raw retains full before/current KVM, real verifier failures and
JIT/code readback. Reusable capacity281 controller/manager are promoted under
`.build/rt-whole-scheduler-20261016-01/arrivals/second-arrival/`. Finished scratch
retires after analysis/CSV push and a complete before-deletion inventory;
two RT build roots remain.

After feature `3b1c5c641` and extracts were pushed, removed the finished
second-arrival scratch:2,341 files/354,535,586 logical bytes.
The complete per-file inventory preceded deletion. All281 canonical triples,
actual image, promoted tools, source/negative-input archive, full current and
before KVM and code readback remain. Two RT build roots remain.
[Retirement](../../archive/experiments/rt-live/second-arrival-data/retirement.csv).

Separately published EV evidence on the same281-entry handoff observes92
compiled originals (60 scheduler/59 canonical BusyBox members). Its existing
get_next_ino copies have medians130/60ns versus55ns native, and
has_pid_permissions130/130ns versus100ns native; other279 costs remain
unmeasured. This step adds no hit/timing observation. The full copy spread,
tracing overhead and ordinary accounting slowdown1.660–1.814x remain in
[WK's independent EV readback](../../archive/history/wk-runs/wk-runtime-progress-20261015/ev23-readback.md).
