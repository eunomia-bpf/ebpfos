# Retain and acknowledge offers before their first publication

**281 functions linked in place together, unchanged:237 kernel/sched and44
across11 other source modules;72 canonical BusyBox members/1,012.** This step
repairs dropped version offers and snapshot progress, adding0 distinct names.
All281 canonical rows and executable/authority/final-IR triples remain exact.
[Functions and blank cost cells](../../archive/experiments/rt-live/pending-arrival-data/functions.csv),
[modules](../../archive/experiments/rt-live/pending-arrival-data/modules.csv), [intake](../../archive/experiments/rt-live/pending-arrival-data/intake.csv).

The common controller previously ignored every later offer for a function
whose first graph was still pending publication. It neither verified the
replacement nor recorded its distinct offer tuple. The feeder waits for the
number of distinct tuples in a snapshot before publishing its successor, so
that missing receipt can block the next snapshot. Separately, a new tuple
selecting an already-active graph was also skipped before its receipt.
The [controller](ondemand_switch.cpp) now acknowledges each well-formed distinct
emitted offer before testing residency, verifies pending replacements through
the same loader and cold callable checks, and queues accepted graphs. At a
switch point it publishes every new pending entry, assigning its journal,
then prepares and switches accepted replacements in those existing journals.
This covers the final partial batch as well as a capacity-sized group.
No module-wide readiness barrier or per-function case is added.

The controls use the actual unchanged entity_eligible graph: an independently
copied initial graph followed by its byte-identical canonical graph before
publication. A separate pending unlock offer loads the actual lock graph,
which lacks the requested unlock export; no body or BTF is renamed. The final
snapshot also offers a different first graph with the already-active canonical
entity as its selected second graph. These are explicit version/intake controls,
not new compiler admissions or changed source behavior.

Raw:`results/rt-pending-arrival-20261016-01/`. Four fresh4-vCPU/2GiB KVM boots:
a before compiled control, then separate original native Linux, corrected normal
streaming activation and corrected injected workload failure. Before installs
and restores281 names with1405 matched entry observations and0
reported controller errors, but drops both pending offers, applies0 updates
and acknowledges only281 of283 distinct tuples. It keeps the initial entity
copy. This before control uses one final snapshot and completes; it does not
claim an observed infinite wait. The actual receipt281 is below the feeder's
required283 threshold. [Before/after](../../archive/experiments/rt-live/pending-arrival-data/before-after.csv),
[before bytes](../../archive/experiments/rt-live/pending-arrival-data/before-entry-bytes.csv).

Each corrected compiled arm consumes three atomic snapshots, publishes18
new functions followed by263, reaches281 active together and restores all281
through two journals. The queued canonical entity passes full load and one
actual L1 cold resolution/release, then the first journal's ordinary prepare
and direct-target switch. The queued missing export fully loads but refuses
locally with ENOENT; no L1 request or lease is issued for it, and the original
unlock binding remains. The already-active offer requires no extra load or
switch, but receives its receipt. Both arms acknowledge284/284 distinct tuples,
apply1 of2 attempted updates, retain1 cold update refusal and report0 controller
errors. All logical first graphs admit; source-body load refusals0, initial
entry refusals0. Total corrected matched entry-byte observations:**3,026**.
[Offers](../../archive/experiments/rt-live/pending-arrival-data/pending-offers.csv),
[receipt thresholds](../../archive/experiments/rt-live/pending-arrival-data/offer-receipts.csv),
[publication groups](../../archive/experiments/rt-live/pending-arrival-data/progress.csv),
[journals](../../archive/experiments/rt-live/pending-arrival-data/journals.csv),
[entry bytes](../../archive/experiments/rt-live/pending-arrival-data/entry-bytes.csv).

Native completes2 BusyBox blocks; normal completes
45,including2 at281;
forced failure completes42 plus
362 partial tail bytes. Every complete body equals
the separate native oracle; the before control also matches. A partial block
receives no completed-work credit. [Workload](../../archive/experiments/rt-live/pending-arrival-data/workload.csv),
[before workload](../../archive/experiments/rt-live/pending-arrival-data/before-workload.csv).

The collector now checks the observed distinct-offer receipt against the
actual snapshots, unique contiguous update attempt IDs and each load/cold/
applied counter against the update ledger. These checks catch the observed
lost offer; no signature or unrelated provenance gate is added. One read-only
replay on the prior actual cold-choice guests passes, preserving its exact281
canonical manifest; no extra guest. [Reader controls](../../archive/experiments/rt-live/pending-arrival-data/reader-controls.csv).
Three host-only diagnostics are retained: the initial setup assumed two historical
entity paths differed, but they were already the same canonical path, so the
control uses an explicit unchanged copy; the report's first syntax check found
missing whitespace in else284; the first machine comparison treated relocated local branch labels as different despite identical displacements. Corrected normalization requires a decoded local destination at an instruction boundary. None changes or reruns a guest.

All2 actual initial/selected compiled bodies have identical
instructions after known call/jump transfer-address normalization. Stock JIT/native root/helper dumps retain
494 decoded instruction rows. The aligned native static
caller search finds0 edges; no dynamic caller stack or source-inline replacement
coverage is inferred. Removed instructions0. The seven compared manager
executable/relocation/map/data/license/symbol sections are byte-identical.
[Loaded-body comparison](../../archive/experiments/rt-live/pending-arrival-data/loaded-code-comparison.csv),
[all instructions](../../archive/experiments/rt-live/pending-arrival-data/instructions.csv),
[extents](../../archive/experiments/rt-live/pending-arrival-data/code-counts.csv),
[transfers](../../archive/experiments/rt-live/pending-arrival-data/calls.csv),
[whole native callers](../../archive/experiments/rt-live/pending-arrival-data/native-callers.csv),
[manager](../../archive/experiments/rt-live/pending-arrival-data/manager-sections.csv).

The selected entity root is22 instructions/77B versus native4/18B; its compiled
vruntime_eligible helper is189/707B versus native32/109B. The root's18 additional
instructions are4 landing/frame instructions,3 nonnull-check/trap instructions,
9 native-address range/argument-selection instructions and2 return-frame
instructions. Its direct call replaces a native tail jump. The framework's
separate direct entry JMP remains1 instruction. Every root instruction and
origin is in [the attribution](../../archive/experiments/rt-live/pending-arrival-data/root-attribution.csv).
The original field read remains; pointer-contract guards are not removed
without the needed caller capability proof. Nothing in these machine bodies
is reduced by this cold-path repair.
The installed entry still has one5-byte direct JMP. Ordinary calls add no
controller, program-run wrapper, lock, atomic, lookup, ticket, counter or version
test; source synchronization and checks remain. No body reduction or speedup
is claimed. Per-function hits, source return/state differentials, failed
individual differential count and median/tail costs remain unmeasured here;
new timing samples0. Prior281 EV results remain92 observed originals and two
filesystem distributions in [their separate run](../../archive/history/wk-runs/wk-runtime-progress-20261015/ev23-readback.md).

No whole-image batch, compiler/kernel/verifier/JIT/budget/registration/KOperation
change occurs. Actual image:`results/rt-rebind-20261016-01/execution-image/`,
Boot-image SHA6d83e7d9698d74e344faa149337e50960726bc8917da48ee1bb6177110ce7481;
ELF SHA0593ceb3e614c2a99ca36175be9ff5090200ef376ae699ad4acc691879cb3783,
Linux7.1.8 build6 with1edf428f2 entry preparation and the older function-contract
header. LLVM18.1.3/BPFv4 source bodies and BPFv3 cold manager; historical2,048
subprogram cap stays, not pristine upstream256 evidence. The current WK image
and newer source-contract verdicts remain separate.

State/layout stay in place. Stock ftrace text writes precede the following
stop-machine publication point; not all writes happen stopped. Published old
graphs remain retained for suspended frames; full drain/reclamation, effect
undo and layout migration remain open. Immutable internal compiled calls keep
their bindings until their callers are re-emitted.

Canonical:`results/rt-pending-arrival-20261016-01/current-functions.json.gz`.
Raw before/current KVM outputs, JIT/native code, actual input snapshots and
exact original/corrected tools and sources remain. Capacity281 tools are
promoted under `.build/rt-whole-scheduler-20261016-01/arrivals/pending-arrival/`.
Finished scratch retires after analysis/extract push and a complete inventory;
two RT build roots remain.

After feature `913857f2a` and extracts were pushed, removed the finished
pending-arrival scratch:2,342 files/353,836,001 logical bytes.
The complete per-file inventory preceded deletion. All281 canonical triples,
actual image, promoted tools, source/controls archive, full current and
before KVM and code readback remain. Two RT build roots remain.
[Retirement](../../archive/experiments/rt-live/pending-arrival-data/retirement.csv).
