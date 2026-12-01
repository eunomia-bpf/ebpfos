# Activate all completed scheduler arrivals with the retained RT set

**224 functions linked in place together:182 kernel/sched plus42 across11
other source modules.** The run retains all200 previous RT bindings and adds
all24 new names available from SCH's completed scheduler handoff in one
arrival journal. Canonical BusyBox membership grows56→60/1,012; these are
members of the bound set, not measured source-execution coverage.
[Every binding](../../archive/experiments/rt-live/union-data/functions.csv), [module counts](../../archive/experiments/rt-live/union-data/modules.csv),
[new names by source file](../../archive/experiments/rt-live/union-data/new-source-files.csv).

Raw: `results/rt-sched-union-20261016-01/`. Three owned four-vCPU/2GB KVM
boots run separate native Linux, normal activation and forced workload
failure. Both compiled arms independently load224, keep224 active together,
update both journals and restore224. They have zero load refusals, zero cold
link failures and zero controller errors. [Arms](../../archive/experiments/rt-live/union-data/arms.csv),
[progress](../../archive/experiments/rt-live/union-data/progress.csv), [journals](../../archive/experiments/rt-live/union-data/journals.csv).
All3,440 byte/target checks pass: every entry's direct JMP reaches the selected
compiled body, invalid later-wave preparation leaves the earlier200 intact,
and reverse rollback restores the original prefixes. [Entry bytes](../../archive/experiments/rt-live/union-data/entry-bytes.csv).
The positive arm has29 complete workload blocks, including two marked with
the224 cohort; forced failure has25 plus299 partial bytes. All complete
bodies equal the separate native arm's two complete bodies. Partial output
gets no complete-block credit. [Workload](../../archive/experiments/rt-live/union-data/workload.csv).

The existing workload keeps BusyBox fork/file/console/signal operations,
round-robin workers and CPU hotplug running while the cold linker prepares
and publishes. Existing direct multi-entry/stop-machine completion and old
graph retention are unchanged. Source runqueue/task layouts and storage remain
in place. Entry restoration does not reverse already executed source effects,
prove complete scheduler-stack quiescence or retire suspended old frames.
No whole-image batch, new kernel build, KOperation, verifier rule or budget
increase. This borrowed image retains its historical2,048-subprogram cap;
these results are not pristine upstream256-budget whole-image evidence.

The intake merges RT's200-entry manifest with the completed223-entry SCH
remaining-files handoff. SCH's handoff still lacks internal_add_timer; the
normal generic ready-set union keeps it. Five common source artifacts reside
at different paths but are byte-identical ELF/authority pairs; their resident
versions remain. [Merge counts](../../archive/experiments/rt-live/union-data/merges.csv),
[duplicate readback](../../archive/experiments/rt-live/union-data/duplicate-artifacts.csv). There are no manual
function cases or per-entry configuration in activation. All24 new ready
entries publish together at the next switch point over the200 residents.
These are new combined-runtime bindings, not24 new WK compilation/admission
claims. Some source bodies admit under the RT native-entry recipe while the
separate WK own-body fixture has a different verdict.

The retained source-file distribution is:

| Scheduler file | New bindings |
|---|---:|
| completion.c |9|
| deadline.c |4|
| idle.c |4|
| rt.c |2|
| wait.c |2|
| syscalls.c |1|
| stop_task.c |1|
| pelt.c |1|

The exact originals and original IDs are in [candidate receipts](../../archive/experiments/rt-live/union-data/candidates.csv).
`arrival-inputs.zip` retains every new ELF/owner-table/final-IR triple and the
actual cold runner sources. All24 new artifacts are fresh-load checked in
these guests. Bodies without a successful ready record stay native; this
switch does not retry SCH's other preparation/load refusals. The same
registered native prototypes and checked compiled exports remain authoritative.

The first host intake incorrectly required retired entry-sites.json diagnostic
reports beside each source triple and stopped before any guest boot. The next
ID join incorrectly used the WK own-admitted manifest, which omits
`task_woken_rt`; it also stopped before boot. Both diagnostics are retained as
`setup-initial-error.json.gz` / `setup-second-error.json.gz`. Original IDs now
come from the complete scheduler compiler checkpoint. The generic collector
requires the executable/authority/final-IR triple and copies the two old
optional diagnostic reports only when available. The actual consumed native
entry site is already in the ready manifest; fresh load/cold prototype and
entry-byte checks remain. All24 successful intakes lack both optional reports.
[Retained inputs](../../archive/experiments/rt-live/union-data/retained-inputs.csv). No source/code or kernel
check is replaced by a recreated diagnostic report.

Source-function execution hits, individual return/state differentials,
individual failed differentials and per-call median/tail cost are **unmeasured**.
Every cost column stays blank and each arm reports zero new timing samples.
Workload equality supplies no individual source proof. Activation still adds
one five-byte direct JMP, with binding resolution/version/quiescent work in
the cold path; the source-call path invokes no manager, lookup, ticket,
counter, lock or atomic added by activation. Source synchronization and
existing compiler/verifier checks remain part of the compiled bodies.

The actual loaded JIT roots/callees and corresponding native functions have
3,944 decoded instructions. Full native caller disassemblies retain11 aligned
static caller edges. [Instruction extents](../../archive/experiments/rt-live/union-data/code-counts.csv),
[every instruction](../../archive/experiments/rt-live/union-data/instructions.csv), [calls](../../archive/experiments/rt-live/union-data/calls.csv),
[native callers](../../archive/experiments/rt-live/union-data/native-callers.csv). Static call sites are possible
paths, not measured hit counts. Generated protected-read helpers have no native
symbol; their absent native body is not zero-cost native code. Existing
loop-progress and NULL checks remain; the code dump supplies no latency claim.

The complete wrapper is15 instructions/40B against native4/16B. Its eleven
extra static instructions are all identified: four padding/frame/second-entry
instructions, three NULL comparison/branch/trap instructions, two R13
save/restore instructions and two frame/non-tail-return instructions.
[Exact extra instructions](../../archive/experiments/rt-live/union-data/complete-extra-instructions.csv).
Native tail-jumps complete_with_flags; the JIT calls the same native entry
(which is also directly bound in this cohort), then returns. The trap is not
on the successful path; static instruction differences are not cycle counts.

A generic read-only ELF/JIT census finds the R13 pair in17 new roots,34
instructions total, with no other R13 use in their decoded JIT bodies and no
ordinary BPF R7 operand in those root symbols. R7 appears only as the low
payload nibble of an existing KOperation sidecar. The actual sidecar format
carries data there. [All callee-register mentions](../../archive/experiments/rt-live/union-data/register-mentions.csv),
[exact sidecar bytes](../../archive/experiments/rt-live/union-data/descriptor-encodings.csv). The code reader now
extracts this census for every newly linked root, without source-name cases.
No bytecode, operation, verifier decision or native instruction is rewritten.

P handoff: the current pinned kernel9bb7bc653's detect_insn_reg_usage scans
raw dst/src nibbles before detect_reg_usage separately merges the decoded
operation proof's register usage. Thus a sidecar payload nibble7 sets the
R7/R13 save bit even though it is not a register operand. This is the inferred
source of the observed unused pairs; the current scanner/sidecar definition
and proof-merging code are retained as jit-register-*-current.*.gz and
jit-sidecar-format-current.h.gz. Their source identity is the current pinned
kernel, not an asserted original-source identity for the older execution
image. A generic substrate repair must preserve actual operation/proof
clobbers while excluding encoded payload data from operand scanning. This
step makes no JIT patch, removal or few-nanosecond claim. Other remaining
work includes stock JIT frame/return glue, protected loads, argument moves and
existing loop gates; their exact instructions/callees remain in the tables.

The final224 manifest and its24 new ELF/authority/final-IR triples are retained
under current-functions.json.gz and artifacts/. They are the next cohort's
inputs. Old code graphs remain held and imported compiled dependencies remain
immutable; changing a provider still requires relinking its dependent graph.

After this analysis and its extracts were pushed, retire **197,452,871 logical
bytes across4,048 files**: the completed union build subtree and preceding
published200-entry KVM/code bulk raw. [Removal record](../../archive/experiments/rt-live/union-data/retirement.csv).
Keep this224-entry KVM/native/code evidence, all224 executable/authority/final-IR
inputs, arrival source archive, current scanner handoff, and the prior typed
source/refusal archives at their existing paths. Two RT build roots remain
for active artifacts and the shared borrowed SDK/provider/images. No foreign
workstream build, canonical input or active guest input is removed.

After the230-entry successor pushed, the [descriptor-step removal inventory](../../archive/experiments/rt-live/descriptor-data/retirement.csv) retires this run's published verifier/transport bulk. Its actual JIT/export dumps, code/source sidecar handoff,224 source triples and committed extracts remain; the successor retains current KVM output.
