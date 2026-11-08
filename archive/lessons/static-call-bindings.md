# Static-call trampolines are mutable bindings

Linux static-call trampolines are small assembly stubs whose targets change at runtime. Treating their initial bytes as ordinary immutable functions loses updates and dependency edges.

## What happened

The [October 20 SHA component binding differential](../archive/experiments/rt-component-runtime/sha-init/bound-analysis.md)
finds a caller assumption surviving a successful BPF-to-BPF replacement.
Both implementations verify and attach, but LLVM has propagated the initial
body's constant result across a noinline call. All128 replacement requests
retain marker1 instead of2, while source state still matches. Compile the
caller separately from the mutable implementation through optimization and
bind through the existing ELF linker;384 requests then match separate native
KVM. BTF compatibility cannot recover an erased result use. This repair covers
the constructed boundary; affected original callers with prior LTO assumptions
still belong to the update set. Raw failed/fixed attempts and counts remain
linked from that analysis;no verifier rule or budget changes.

The [October 14 BusyBox reader repair/CSV](../history/wk-runs/wk-busybox-open-scoped-20261014-reader.md)
finds a binding target invalidated after discovery: native marking is followed
by a null `ValueAsMetadata` operand, while the old complete bit remains set.
Three real root inventories abort; a retained null-target control reproduces
the assertion. The reader must keep known targets and mark the missing target
obligation open, including when the binding is reached through a function
value. Twelve native-inventory and eight extraction controls pass after repair;
the old reader fails. This grants no caller KVM admission and changes no
verifier budget. Raw: `results/wk-busybox-open-scope-20261014/`.

The [October 12 key-mutation control/CSV](../archive/experiments/sc-static-calls/KEY-MUTATIONS-20261012.md)
finds the same incomplete producer ledger inside the key itself: ordinary
offset-zero stores were indexed, but atomics, partial writes and byte transfers
could leave the initial-only set marked complete. Twenty host controls correct
seven omitted target unions and thirteen false complete sets. Caller offsets
must resolve before excluding metadata writes; a shifted private argument can
write the function cell. Unknown extents and integer addresses stay open.
Raw: `results/sc-key-mutations-20261012/`. No KVM, original admission or APIC
closure is claimed; native/map authority and assembly effects remain obligations.

The [October 12 binding-body control/CSV](../archive/experiments/sc-static-calls/BINDING-BODY-EVIDENCE-20261012.md)
finds a reporting error at the same boundary: the census marked a binding
declaration as defined, and M2 omitted binding helpers from body obligations.
Three host controls accepted a caller with no entry body or no helper admission
receipt. Literal declaration status and separate actual auxiliary receipts
remove those false acceptances while retaining all candidate edges. Forty-three
Python controls and the existing static-call suite pass; source IR is unchanged.
Raw: `results/sc-binding-body-evidence-20261012/`. No KVM or original admission
gain is claimed. A closed target list establishes dependencies, not executable
entry code or its verifier admission.

On 2026-09-21 [ddecc546](https://github.com/eunomia-bpf/ebpfos/commit/ddecc5465665afc9115630e26d9610cdd8c8d50a) removed the old successor linker's projection of each static call to its currently configured target. Calls stayed routed through the mutable trampoline, so later updates were not frozen out. The patch also distinguished a function slot within a configuration object from a pointer to such an object; its host fixtures covered direct-slot resolution and refusal of opaque addressing. [e671d1a8](https://github.com/eunomia-bpf/ebpfos/commit/e671d1a8786a0a1ad7947a1f61ee44f58988df47) added a non-call address-reference control for `__static_call_update`, keeping it out of call-site discovery. These are committed source/host controls, with no new guest result or raw run named by either commit. The typed native portal and Python runtime generator used then are retired. Today the same Linux mutability is represented by compiled, BTF-typed runtime bindings whose updates republish the verified targets; initial-value projection still fails to preserve the update flow. [Current binding rule](../../docs/design.md).

The [SC archive](../history/2026-10-10-sc-static-calls-rounds.md) records 374 static-call entries among unavailable bodies and initializers, update sites and tracepoint registrations. [3ccb12e3](https://github.com/eunomia-bpf/ebpfos/commit/3ccb12e3), 2026-10-07, made static calls runtime bindings. [e9099476](https://github.com/eunomia-bpf/ebpfos/commit/e9099476) corrected dependency claims after typed field targets were traced; [M2 closure history](../history/m2-closure-measurement-rounds.md) retains that correction.

The earlier October 2 02:21 UTC [typed trampoline audit](https://github.com/eunomia-bpf/ebpfos/blob/cd0842b21d1895c0b0003989121d3c0f4bc4b61f/archive/experiments/p-planner/module-machine/typed-summary.md) already found this distinction in 240 retained executable assembly sites across ten candidate components. All 48 trampoline declarations matched the coarse ABI of their initial tracepoint iterator; 73 sites across 21 symbols had direct references in retained IR. Nevertheless, Linux's tracepoint update selects a sole registered probe or the iterator and patches the call target: zero of the 240 sites were ready KOperations. Pointer spelling and an initial ABI match did not establish pointer meaning, current targets, enable/RCU context or callable admission. This was a host inventory, with no new guest or stock-verifier result. Raw `results/p-machine-typed-20261002/`; the [recovered analysis](../history/data/p-machine-typed-20261002.tar.gz.md) and [small data extract](../history/data/p-machine-typed-20261002.tar.gz.diagnostics.csv) retain the named counters and site classifications.

The earlier [2026-10-03–04 I archive](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md), Steps 5–6, already showed why the current key matters. Fifteen canonical static sites retained broad matching-type candidate sets because updates were unresolved. A host key changed between two installed targets; the KVM fixture read the real `pv_steal_clock` key and rejected an unmatched target, without changing that Linux key. Extraction also dropped the named adapter inventory, so the repair transported reachable adapter metadata on call instructions. Inserting adapters before extraction shifted numeric selection IDs in an excluded failed run. Raw: `results/i-indirect-20261003/{invalid-static-ids,fixture-static-final-kvm,step5}/` and `results/i-indirect-20261004/fixture-extracted-query-kvm/`. Historical native-key reads/imports are retired; current compiled bindings still need complete source update flows.

The source-span recurrence was published on 2026-10-11 in
[89cc593b](https://github.com/eunomia-bpf/ebpfos/commit/89cc593bcf1769b85d6ff9f002608dea71bfd560).
Its [analysis and key CSV](../archive/experiments/sc-static-calls/CORE-REGISTRATION-SPANS-20261010.md)
retain both unresolved unregistration writes in canonical and WK `181917`
prepared IR. The two-body query does not reconstruct the unavailable
`__switch_to_asm` effects, unknown binding updates or other private callers.
Thirty queried writes per input are a diagnostic scope, not thirty resolved
permissions or a new whole-image census. Raw:
`results/sc-core-registration-spans-20261010a.tar.gz`.

The [scheduler span diagnosis and key CSV](../archive/experiments/sc-static-calls/SCHEDULER-SPANS-20261011.md)
on 2026-10-11 materializes two CORE writers and their six other direct callers
from the saved WK graph. Repeating source-view discovery leaves all 116
prepared store rows and printed IR identical. Twenty-eight stores still
reach outside a 24-byte tree-node subobject through enclosing/decoded parent
flows; two depend on CPU offset-table identities. A known child type cannot
replace the full incoming storage proof. The canonical/prepared difference
is not candidate credit, and this scoped query does not close whole-image
private inputs, binding updates or the write ledger. No product rule or KVM
result follows. Raw: `results/sc-scheduler-spans-20261011.tar.gz`.

The [caller-storage repair and CSV](../archive/experiments/sc-static-calls/CALLER-STORAGE-EFFECTS-20261011.md)
reproduce the same omitted-caller problem after export. With all three recorded
callers materialized, canonical `dequeue_entities` has 23 unresolved stores;
the WK-exported body previously had only two because its public linkage skipped
incoming storage domains. Checking known callers independently of value-set
closure restores 21 checks. Public primitive inputs still lack a storage
contract, and public callback values remain open. The old compiler fails the
new export control; the repaired suites and unchanged actual bodies pass.
This is conservative effect discovery, with no KVM result or admission credit.
Raw: `results/sc-core-cpu-select-effects-20261011.tar.gz`.

The [stored-value correction and CSV](../archive/experiments/sc-static-calls/STORED-CODE-20261011.md)
reproduce a source-effect omission: the direct-literal predicate missed a
function carried through an SSA merge before storage, allowing an erased
callback slot to appear data-only. The C++ repair retains every selected seed
through freezes, casts and integer encoding; its work limit protects storage.
Six store forms and 45 native-record groups pass, along with both existing
suites. Seven canonical CORE/binding writers retain all 218 classifications;
this repairs a compiler safety boundary without claiming closed image targets,
WK admission or KVM execution. Raw: `results/sc-stored-code-20261011.tar.gz`.

## Root cause

The [void NULL-state rule/CSV](../archive/experiments/sc-static-calls/STATIC-NULL-STATES-20261012.md)
represents HAVE_STATIC_CALL's void RET/NOP state as compiled code while
preserving the source key's NULL value and unconditional argument evaluation.
It cannot supply a non-void result or erase unknown producers. A draft NULL
selection used its state metadata without checking candidate membership;
the changed-metadata control selected an outside function. The repair uses
the same verified-set check as named selection. Both compiler suites pass;
APIC write's helper and recovered prototype verify in the eleven-body source
query, but both bindings remain incomplete. No admission or KVM differential
is claimed. Raw: `results/sc-static-null-20261011.tar.gz`.

The [APIC guarded-copy check/CSV](../archive/experiments/sc-static-calls/APIC-GUARDED-COPIES-20261011.md)
found another distinction on October 11: a field's NULL initializer is not
a NULL producer of a copy guarded on that exact loaded value. The old
compiler propagated it through both `restore_override_callbacks` stores,
despite LLVM proving their values non-NULL. Filtering only the immediate
summary would let field fixpoint propagation reintroduce NULL; the repair
retains the filter per dependency edge. Targets and unknown effects still
cross every edge, and an unguarded edge still carries NULL. The old compiler
fails the new control; both candidate suites and an eight-field paired
check pass. These are source/compiler diagnostics, not closed APIC storage
or admission: initial binding NULL states and unknown updates/writers remain.
Raw: `results/sc-apic-guarded-effects-20261011.tar.gz`.

Inference: source-byte availability was conflated with target-set closure. A trampoline’s initial jump cannot encode future registered callbacks.

The [core registration span check](../archive/experiments/sc-static-calls/CORE-REGISTRATION-SPANS-20261010.md)
retains the 24-byte probe copy and eight-byte terminator in unregistration as
unresolved writes. Allocation size uses one counting loop; the output index
uses a separate filtering loop. An allocator attribute or NULL guard alone
does not prove their relation. Two scoped LLVM queries agree with completed
WK's two source-writer rows; they reconstruct neither other private callers
nor the whole-image effect graph. APIC/clock still require the unavailable
scheduler effects and unresolved updates. No compiler or KVM gain is claimed.

## Options and trade-offs

Compiling eight-byte stubs is cheap but preserves only the current target and obscures type/update semantics. Treating every prototype-compatible function as a target is conservative but can explode closure size and include impossible edges. Binding analysis over definitions, updates and registrations takes effort, preserves Linux’s mutable-call behavior, and allows direct calls for single targets. It fits P5/P6 and still requires every actual target to be stock-verified.

Using the initial iterator's coarse prototype is a useful ABI screening step, but treating that agreement as a completed binding would omit Linux's later probe registration and context requirements. Following the existing update/RCU protocol in compiled code costs compiler/runtime work and keeps the actual callable contract; moving tracepoint policy into a native KOperation would violate today's single-instruction substrate. The static audit measured neither call latency nor a performance benefit from either choice. [October 2 limits](https://github.com/eunomia-bpf/ebpfos/blob/cd0842b21d1895c0b0003989121d3c0f4bc4b61f/archive/experiments/p-planner/module-machine/typed-summary.md), [current mutable bindings and KOperations](../../docs/design.md).

Inference from the [registration-span query](../archive/experiments/sc-static-calls/CORE-REGISTRATION-SPANS-20261010.md):
leaving the two writes unresolved costs closure progress but avoids inventing
an allocation/index relation. Following surviving/deleted probe counts
across the two source loops could recover that relation at compiler-analysis
effort; the allocator attribute and an isolated NULL guard cannot do it.
Masking the output index or selecting an assumed private caller would make
the proof simpler while changing or omitting source behavior. The chosen
diagnostic retains the unknown writes and open target sets. It adds no
compiler rule or stock permission, and measures no direct-call or runtime
performance benefit. Source-complete effect analysis and typed mutable
bindings still must fit [Design P2/P3/P4/P5/P6](../../docs/design.md#required-properties).

## Decision and rule location

[Design Linux’s own mutable call bindings](../../docs/design.md) binds verified BTF-compatible targets and publishes updates through the switching protocol.

## Notice it early

Follow keys, update sites and registration flows before marking a trampoline resolved; preserve NULL and ABI-mismatched targets as explicit obligations.

## Related lessons

[barrier dependency closure](barrier-dependency-closure.md), [indirect callx](indirect-callx.md), [effect ledger retirement](effect-ledger-retirement.md).

The [known-caller guard comparison/CSV](../archive/experiments/sc-static-calls/PUBLIC-EFFECT-GUARDS-20261014.md)
refines the earlier caller-storage recurrence: public linkage prevents closing
unknown inputs, but does not prevent evaluating one known caller's acyclic
write guard. A selected call frame supplies only that call's constants and is
then restored. Across all 431 recorded producers, two false unknown writes
leave the ledger; callback producer records and source operands stay identical.
Nine controls retain unknown public ranges and cyclic paths. The producer's
separate symbol failure and image target-set openness remain, with no KVM gain.
Raw: `results/sc-public-effect-guards-20261014/`.

## Publication pointers delayed valid native bindings, 2026-10-16

The [28-binding scheduler check/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-STATIC-NATIVE-20261016.md) finds two distinct stored-address obligations: generated publication-entry pointers and live source tracepoint initializers. Emit the former as the existing typed export references; keep the latter refused until normal kernel-storage lowering retires their source allocation. Retry the unchanged image/ABI/contract importer afterwards and refresh the actual native graph. All30 retained final units resolve their registered mutable trampolines, preserve executable IR modulo that validated alias and generate BPF objects. The80 importer controls retain live-initializer/ABI refusals. This is host compiler evidence; WK admission and closure remain pending. Raw `results/sc-binding-registry-20261016/`.

## Initial and selected registry states, 2026-10-16

The [complete scheduler state-field check/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-STATIC-STATES-20261016.md) removes56 remaining generated code addresses from28 publication records. Initial/selected states need typed references just like entries/candidate arrays; actual source keys and runtime users keep their stored-address obligations. Convert states after trampoline replacement so chained bindings retain their binding identity. Keep an opaque literal's exact source value in metadata and its publication refused; typed NULL carries the binding prototype. LLVM canonicalizes the opaque all-zero descriptor to ConstantAggregateZero, so readers use aggregate elements. Six state controls,12 publication-state checks,32 unchanged function bodies and unchanged30 live-initializer call records support the rule. Raw `results/sc-binding-states-20261016/`; no KVM/admission claim.


The [October18 bulk native prototype check/CSVs](../experiments/p-asm-files/static-prototype-bulk-20261018/analysis.md) finds three non-NULL keys whose initial target is generic __static_call_return0:its long(void) does not describe DECLARE_STATIC_CALL’s interface. Stop ELF-only selection before KVM;require retained source trampoline/initializer ABI agreement as well as the live ELF key,target and complete original BTF witness. All374 trampolines yield138 additions,222 existing and14 refusals,including11 NULL initializers. This preserves native mutability and supplies no closed callback-data,lifetime or synchronization proof.31 controls include a generic RET0 mismatch.
