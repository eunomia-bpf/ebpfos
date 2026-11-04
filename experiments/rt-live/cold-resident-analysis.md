# Keep eligible residents when offered updates fail cold linking

**267 functions linked in place together:225 kernel/sched plus42 across11
other source modules;68/1,012 canonical BusyBox members.** No new name or
source body is added. The same offered update leaves266 active with the old
controller and267 with the fix. [Functions and cost columns](../../archive/experiments/rt-live/cold-resident-data/functions.csv),
[modules](../../archive/experiments/rt-live/cold-resident-data/modules.csv), [before/after and negative controls](../../archive/experiments/rt-live/cold-resident-data/refusal-controls.csv).

The earlier [load-refusal repair](resident-refusal-analysis.md) preserved a
resident only when the offered graph failed loading. If both graphs loaded
but the offered pair failed cold linking, the controller still discarded the
independently eligible first graph. It now retries that first graph through
the same native-entry, export, prototype, ABI and context checks, and uses it
for both journal generations only if those checks pass. Original offered
cold failures get their own result column and summary count; the collector
selects the actual retained artifact and marks the offered update unaccepted.
A failed transport or cold release stops publication if clean resolver
ownership cannot be established. No check is relaxed and no function-specific
activation code or configuration is added.

The diagnostic reverses complete LLVM definition order before ordinary llc
emission. It changes no body, function type, source write authority or native
import. All three emitted function bodies are byte-identical, including the
load entry and native forwarding body. [Body comparison](../../archive/experiments/rt-live/cold-resident-data/unchanged-bodies.csv).
The mutex export's BTF ordinal changes2→63. The current L1 pair interface
accepts only one compiled ordinal, so the old controller refuses `-95` and
links266 despite both loads succeeding. The fixed controller records that
same refusal, then independently cold-checks the original graph and links267.
Actual first/selected JIT buffers, export tables and targets are identical in
both compiled arms. This does not claim the reordered offered version was
accepted. P: independent immutable graphs can assign different ordinals to
the same ABI-compatible export; the one-ordinal pair interface remains an
update limitation. Resolve each graph's export separately at cold link time
while retaining all native contract checks.

Raw: `results/rt-cold-resident-20261016-01/`. Five owned four-vCPU/2GB KVM
boots run the old-controller control, separate native Linux, repaired normal
switching, repaired forced failure and an ineligible-first control. The main
compiled arms freshly admit267 pairs, retain one resident, keep267 active
together and restore267. Both report one offered cold refusal, zero selected
cold failures, zero load failures and zero controller errors. Two journals
hold234+33 entries from the ready snapshot; no module completion or
whole-image batch is awaited. [Arms](../../archive/experiments/rt-live/cold-resident-data/arms.csv),
[progress](../../archive/experiments/rt-live/cold-resident-data/progress.csv), [journals](../../archive/experiments/rt-live/cold-resident-data/journals.csv).

All4,074 entry-byte checks pass: actual E9 targets, invalid-wave preservation,
both selected versions, reverse rollback and native-byte restoration.
[Entry checks](../../archive/experiments/rt-live/cold-resident-data/entry-bytes.csv). Separate native completes
two BusyBox blocks. Normal switching completes35, including two at267;
forced failure completes32 plus362 partial bytes. Every complete body equals
native; the partial tail gets no complete-block credit.
[Workload](../../archive/experiments/rt-live/cold-resident-data/workload.csv). The old control restores266 with
zero controller errors. The negative control presents a loaded graph without
the requested schedule export: both loads succeed, both cold attempts refuse
`-2`, and it stays ineligible while the one valid control binding switches
and restores. This verifies that retry does not promote an unchecked first
graph. [Old control](../../archive/experiments/rt-live/cold-resident-data/before-control-arm.csv),
[negative control](../../archive/experiments/rt-live/cold-resident-data/negative-control-arm.csv),
[control workload and byte checks](../../archive/experiments/rt-live/cold-resident-data/control-workload.csv).

All267 selected ELF/authority/final-IR triples and the ready manifest are
unchanged from [the267-entry intake](ready267-analysis.md).
[Resident triples](../../archive/experiments/rt-live/cold-resident-data/resident-triples.csv). Membership flags
come from that committed cohort; no new BusyBox path census is inferred.
The actual retained mutex JIT, native bodies, loaded callees and static caller
paths are dumped again with execution-image address resolution:898 decoded
instructions and two aligned static oracle caller edges. The retained root
stays17 instructions/66B against native9/44B; its slow-path forwarding body
stays nine instructions/27B. The [prior instruction attribution](../../archive/experiments/rt-live/resident-refusal-data/remaining-instructions.csv)
still applies; native __mutex_lock contributes423 static instructions in each
image, not423 instructions of framework overhead.
[Code extents](../../archive/experiments/rt-live/cold-resident-data/code-counts.csv),
[every instruction](../../archive/experiments/rt-live/cold-resident-data/instructions.csv),
[transfers](../../archive/experiments/rt-live/cold-resident-data/calls.csv), [callers](../../archive/experiments/rt-live/cold-resident-data/native-callers.csv).
This cold-path repair removes no body instruction. Source entries still use
one direct JMP; it adds no per-call lock, atomic, lookup, version check,
ticket, counter, argument adapter or eBPF program-run wrapper. Existing
compiled imports and compiler-generated frames remain.

Per-function execution hits, return/state differentials, failed individual
differentials and median/tail costs remain unmeasured here. Cost columns are
blank and new timing samples are zero, as requested. The earlier native-global
trust refusal and its forwarding body remain open; no few-nanosecond latency
claim follows from static code or workload equality. Existing publication
uses stock text patching and a stop-machine publication point; old graphs
remain retained. Complete suspended scheduler-stack drain, physical retirement,
source-effect undo and layout migration remain open. No compiler, kernel,
verifier, JIT, budget, capacity or KOperation change is made. The image keeps
its historical2,048-subprogram cap, not pristine upstream256 evidence.
Already-seen names in later snapshots remain deduplicated; this repair covers
paired preparation, not a general later-snapshot version-update protocol.

After the result/CSV push, removed352159929 logical bytes across3309 files: finished cold-refusal scratch and pushed prior ready267 verifier/transport bulk. All267 selected triples, exact offered inputs/source/controllers, actual JIT/export/code and the latest complete KVM output remain. Operational controller:`.build/rt-whole-scheduler-20261016-01/arrivals/controller-cold-resident`; selected manifest:`results/rt-cold-resident-20261016-01/current-functions.json.gz`. Two RT roots remain. [Inventory](../../archive/experiments/rt-live/cold-resident-data/retirement.csv).

After the [independent-export successor](export-symbol-analysis.md) pushed, its [inventory](../../archive/experiments/rt-live/export-symbol-data/retirement.csv) retires superseded verifier/transport bulk here. Actual JIT/export/code, exact source/controls, every artifact triple and original mutex loaded/refused logs remain; the successor retains the latest complete KVM output. An interrupted inventory leaves exact prior deletion totals unknown.
