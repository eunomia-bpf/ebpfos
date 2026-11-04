# Later verified versions on an active native-entry journal

**276 functions linked in place together:234 kernel/sched plus42 across11
other source modules;69 canonical BusyBox members/1,012. Count is unchanged.**
The framework now consumes later verified versions of resident names, rather
than skipping them. Two accepted arrivals replace entity_eligible through the
same276-entry journal, slots1→2→1. An incompatible sched_domains_mutex_unlock
offer refuses EPROTOTYPE and leaves its resident selected. All275 unaffected
bindings keep their exact rebased source selections and active JIT targets.
[Functions/cost columns](../../archive/experiments/rt-live/rebind-data/functions.csv), [modules](../../archive/experiments/rt-live/rebind-data/modules.csv),
[retained selections](../../archive/experiments/rt-live/rebind-data/retained-residents.csv),
[update admissions](../../archive/experiments/rt-live/rebind-data/update-admissions.csv).

`bpf_ebpfos_function_entries_prepare` checks and resolves an entire inactive
generation before changing that journal's target hash. It requires the same
native sites and original native BTF IDs, preserving each caller's ABI and
context contract even for address aliases. The active version must still
match the requested predecessor. Existing native-callable/global-verification,
layout, qualifier, bare-context and execution checks remain. Preparation
changes no text; the existing switch publishes the resolved generation. Old
program references remain retained for suspended frames. There is no new
verifier, JIT, code cache, KOperation, budget or source-call contract.
The kernel change is1edf428f29da53c0e8b4d88873e0b66198a9d125.

Each ordered, immutable snapshot offers every newly verified tuple. The
controller independently loads and resolves changed resident graphs, groups
accepted offers by their existing journal and switches once per affected
journal. Rejected offers do not remove admitted residents. New names continue
through existing arrival batches; no complete module is required. The feed
waits for cumulative distinct attempted tuples, fixing premature advance when
successive snapshots have the same names/count. Actual selected objects,
active slots and dump prefixes are recorded before rollback; readers follow
that receipt, including slot reuse, rather than assuming generation two won.

Raw:`results/rt-rebind-20261016-01/`. Three fresh four-vCPU/2GB KVM boots run
native Linux without activation, normal compiled switching and injected
workload failure, using the same final native image in separate boots. Each
compiled arm admits276 initial bindings, publishes them under one journal,
applies both later versions, retains the one rejected offer and restores all276
native entries. Controller/initial load/cold failures are zero. Stale preparation
returns ESTALE; an invalid final compiled ID returns EPROTOTYPE. Every active
entry remains unchanged after refusal and successful preparation, then targets
the selected JIT after switching. **6,624 entry checks pass.**
[Arms](../../archive/experiments/rt-live/rebind-data/arms.csv), [update controls](../../archive/experiments/rt-live/rebind-data/update-controls.csv),
[journals](../../archive/experiments/rt-live/rebind-data/journals.csv), [entry-check parts](../../archive/experiments/rt-live/rebind-data/entry-byte-parts.csv).

Native completes two BusyBox blocks; normal41, including two after the final
276-binding update; forced39 plus219 incomplete tail bytes. Every complete
body equals the separate native output. The partial tail receives no credit.
This is workload-output agreement, not an individual source-function state
or return differential. [Workload](../../archive/experiments/rt-live/rebind-data/workload.csv).

The first later graph delivers the already verified private-packet cleanup:
entity root24→22 JIT instructions/88→77B, with the189-instruction/707B
vruntime_eligible helper byte-identical. The second reorders ordinary graph
definitions without body changes: the root's loaded BTF ordinal changes41→65
and the helper63→40. Cold binding resolves the new export, with distinct JIT
addresses and unchanged native contracts. [Exports](../../archive/experiments/rt-live/rebind-data/updated-exports.csv),
[code counts](../../archive/experiments/rt-live/rebind-data/code-counts.csv), [delta](../../archive/experiments/rt-live/rebind-data/instruction-delta.csv).
This step adds no further compiler optimization. All496 before/after/native
instructions remain individually listed and annotated; residual overhead is
unchanged from the [packet analysis](packet-cleanup-analysis.md): checked
untrusted reads/null guards, stock frames, wide-arithmetic expansion, copies
and spills. Those safety checks are retained.
[Instructions](../../archive/experiments/rt-live/rebind-data/instruction-attribution.csv).

The complete surviving native yield_task_fair caller dump is retained under
raw code/. Native inlines entity_eligible; there are zero aligned direct root
callers, and no observed-stack claim. [Caller relation](../../archive/experiments/rt-live/rebind-data/source-callers.csv).
The installed entry still has one5-byte direct JMP outside the JIT body.
Invocation gains no manager, bpf_prog_run wrapper, lock, atomic, table lookup,
ticket, counter or version test. This is an additional transfer, not zero
extra instructions. Per-function execution hits, individual differentials
and median/tail costs remain unmeasured; all cost cells stay blank and timing
samples stay0. No new timing study or whole-image eBPF batch ran. Earlier EV
observations are not promoted to this276 cohort.

An additional KVM compatibility boot on the old f015 image uses the captured
predecessor controller (before its error-only selected-output guard) and the
new weak-symbol manager. All276 initial bindings load/switch/restore,1,380
entry checks pass and44 complete BusyBox blocks match native. This boot does
not exercise late preparation: absence of the new kfunc remains EOPNOTSUPP.
[Compatibility](../../archive/experiments/rt-live/rebind-data/legacy-compatibility.csv), exact binaries/source in
raw legacy-inputs.zip.

Preparation diagnostics are retained honestly. An actual first compiled boot
failed loading the manager because the reused base BTF lacked the older
entry API prototypes; it admitted/switched zero source functions. The native
arm passed. Preserve that failed image/source/transport in missing-api-kvm/
and missing-api-inputs.zip. Append all missing signatures from the actual
compiled C object using the frozen common BTF tool:19 functions/42 types,
retaining74,698 preceding IDs. The final link resolves all entry APIs.
Earlier native-image assembly variants were never booted. Source counter/line
changes also moved the initcall section name; regenerate Linux's initcall
selector from the final object before relinking. These repairs change no
verification rule. [Failures](../../archive/experiments/rt-live/rebind-data/preparation-failures.csv).

Actual tools: LLVM18.1.3/BPFv4 source emitter, BPFv3 cold manager, Linux7.1.8
build6 native aggregate. The historical2,048-subprogram cap is unchanged;
this is not pristine upstream256-budget evidence. The image uses the frozen
WK native base, SC registration/machine aggregate and this owned entry C
object; its frozen function_contract.h predates concurrent kernel work.
Loaded-source receipts/objects/headers, exact build commands, initcall order,
all three source snapshots, both offers and failed inputs are frozen in raw
archives. A later child git commit alone does not identify this mixed frozen
execution image. The separate native boot uses ordinary original Linux bodies
with activation off.

Runqueue/task layout and state stay in place. Stock ftrace batch text patching
precedes the stop-machine publication point; not all text writes occur with
CPUs stopped. Published old graphs remain retained. Full stack drain, physical
code reclamation, effect undo and layout migration remain open. Internal calls
inside immutable compiled graphs retain their existing direct bindings until
the caller is re-emitted; this change does not rewrite loaded JIT instructions.
Preparation replaces an existing fixed site set; it cannot grow that journal.
Multiple affected journals get separate switch points, not a global transaction.

Selected manifest:`results/rt-rebind-20261016-01/current-functions.json.gz`.
All276 selected object/IR/authority triples are durable outside finished
scratch,275 under base-artifacts/ and the updated entity under artifacts/.
Actual image is raw execution-image/{vmlinux,bzImage}; promoted controller and
manager are `.build/rt-whole-scheduler-20261016-01/arrivals/rebind/`.
Finished scratch and superseded pushed transport bulk retire only after this
analysis and its extracts are pushed, with a complete prior deletion inventory.

After featuref5a9a0363 and its extracts were pushed, retired finished rebind
scratch (7,211 files/2,883,863,847 logical bytes) and superseded pushed packet-
cleanup verifier/guest-transport bulk (1,106 files/7,421,100 logical bytes).
The complete per-file inventory preceded deletion; the
[summary](../../archive/experiments/rt-live/rebind-data/retirement.csv) totals8,317 files/2,891,284,947 logical
bytes, not measured filesystem reclamation. All276 selected triples, promoted
tools, current full KVM output, source/control archives and both final/failed
execution images remain. The failed image is retained under raw
missing-api-execution-image/. Only two RT build roots remain. No execution,
count or cost result changes.

After [ready277](ready277-analysis.md) featureab1e07809 and its extracts were
pushed, its inventory cleanup removed this run's main-arm superseded
verifier/transport bulk only:1,110 files/7,851,274 logical bytes. Late-upgrade
JIT/entry/journal records, negative and legacy controls, source/input archives,
all selected graphs and both actual images remain. Successor raw retains the
latest full KVM output. No result changes.
