# Repeated narrow contracts signaled a memory-model gap

The [scalar-field writer comparison/CSV](../experiments/p-asm-files/scalar-object-writers-20261020/analysis.md) distinguishes a complete source byte object from nominal identity needed by unrelated pointer members. Require the full bounded-access proof and a mandatory incoming-object access before selecting the bounded writer ABI; explicit, optional and pointee-access profiles remain intact. Typed callers must still expose stores through the existing writer inliner. The canonical kernel accepts two deliberately invalid caller controls, while the existing L1 call-contract checks reject both; keep canonical compiler coverage separate from strict L1 validation. Strengthening the nominal requirement alone made no closure gain and was withdrawn. The [NULL-slot follow-up/CSV](../experiments/p-asm-files/null-slot-writers-20261020/analysis.md) adds complete unowned NULL stores to the bounded byte contract, with 15 new canonical and strict L1 admissions. A cleared representation supplies neither pointee authority nor reference release; pointee reads and live pointer copies, tagged or partial slots, atomic pointer clears and optional accesses keep their prior profiles. The unchanged original initializer preserves padding in all 257 native/BPF KVM cases. The [memory-intrinsic follow-up/CSV](../experiments/p-asm-files/memory-intrinsic-contracts-20261020/analysis.md) repairs the required-object proof for nonempty constant fills and transfers, including both transfer operands; zero/dynamic lengths, lifetime markers, prefetch and paths without accesses add no such fact. The [numeric-read follow-up/CSV](../experiments/p-asm-files/numeric-record-reads-20261020/analysis.md) separates complete unowned numeric reads from pointer-write permission; loaded bits grant no result pointee authority, and atomics, escapes and qualified slots remain excluded. The [whole-copy follow-up/CSV](../experiments/p-asm-files/retained-record-layouts-20261020/analysis.md) recovers layouts after inferred argument roles and captures copy-only memory contracts before native field-width lowering; retained extents alone cannot justify changing a reader role. The [incoming-observation follow-up/CSV](../experiments/p-asm-files/incoming-record-bits-20261020/analysis.md) closes numeric incoming-address uses over complete unowned slots. Recovering only the destination profile leaves nominal source roles and rejects scalar callers; recheck those inferred roles and apply the existing address-word transport before linking.

The [October 19 pipe verifier readback](../experiments/wk-whole-kernel/pipe-current-refresh/baseline-pointer-provenance.csv) exposes a misleading diagnostic: `pointer store: destination is not writable` also labels scalar atomic updates. `alloc_pipe_info` at instruction 16 already uses stock current-task helper 158, then `task->cred->user` loses trust before a 32-bit refcount add; `free_pipe_info` at instruction 14 loads `user` through an independently trusted pipe and fails a 64-bit scalar accounting add. Read the actual destination state and operation before proposing pointer-value or getter fixes. A field-span grant and trusted outer object do not establish the nested object's writable/lifetime capability. This reopens existing KVM receipts with zero new loads; the new complete pipe cut remains separate.

The [October18 alias-writer correction](../archive/experiments/u-imports/writer-aliases-20261018/analysis.md)
finds that stripping aliases before checking their linkage hides a weak binding's
replacement point. Three field and three global-cell controls wrongly close
under the earlier classifier. Check the actual binding before using its local
body to account for writers; optimization memory attributes cannot close it.
Separate native/compiled KVM records match 2,048 cases, including 1,024 affected
by actual linker replacement. This corrects proof accounting, with no field
read promotion or claimed whole-image admission gain. The [native-effect follow-up](../archive/experiments/u-imports/native-source-effects-20261018/analysis.md) finds the same binding trap in retained provider bodies: a weak empty body is not the selected strong writer. Ordinary call memory attributes also cannot close a source writer graph. Inspect actual callees before imports delete their bodies, retain intrinsic and lifetime obligations, and withdraw the old empty effect summary. Native provider interface inference likewise requires an exact definition before deriving or composing a summary; a replaceable weak body cannot supply the selected provider’s memory facts ([Native provider PoC](../experiments/u-verifier/x4-native-provider-contracts/analysis.md)). The actual host strong binding changes a callback result1→2; no incorrect BPF is executed and no field read fact is issued.

The [corrected scheduler callback replay](../archive/experiments/u-imports/scheduler-callback-regressions-20261017/analysis.md) confirms that making an address-taken BPF function static removes a linkage stop but does not make its address a native callback value. Nine complete scheduler graphs still reject that code-pointer store. Check native code identity, prototype and lifetime before storing into native callback fields; a field-write grant cannot turn PTR_TO_FUNC into a typed data pointer. The final manifest-aware linker now has fresh KVM evidence; the earlier ELF mismatch is confined to BTF records after restoring the type image, without assuming those records are equivalent.

The [capture-source write comparison](../archive/experiments/u-imports/source-access-authority-20261017/analysis.md) recovers46 exact worker-owned declarations from complete source aggregate GEPs,advancing13 of77 bodies with no admission or loss. Their captured pointers still need the verifier's actual write/lifetime proof. Keep this source-layout fallback out of all-writer inference; a declared field is not a live linked-node capability. The final control also withdraws an unbound global declaration: aggregate spelling cannot replace a symbol's allocation/mutability binding. No unsafe kernel admission is inferred from that metadata counterexample.

The [discarded union-store restriction](../archive/experiments/u-imports/union-store-negative-20261017/analysis.md) shows why accepting scalar union representation writes is not evidence of a pointer safety defect. The actual reload remains scalar and its dereference refuses. Rejecting every alternate pointer view loses11 of20 admitted real bodies without justifying a stronger read fact. Preserve valid representation writes and distinguish field permission, stored-value checks and actual read facts before changing the verifier. The candidate was discarded; the initial control oracle is explicitly corrected. The [pointer-union writer follow-up](../archive/experiments/u-imports/union-pointer-writers-20261018/analysis.md) finds the compiler declares integer representation stores but omits ordinary pointer stores to the same union bytes. Restoring only exact source destinations advances23/admits3/links2 with unchanged executable objects;20 real cases retain stored-value refusals, including incompatible pointees and expired/untrusted values. The missing declaration and the later value proof are separate obligations.

The [mixed packet/object correction](../archive/experiments/u-imports/sized-object-contracts-20261017/analysis.md)
finds a prototype-wide inference exclusion behind the scheduler ownership
class: one sized buffer suppressed requirements for unrelated object inputs.
Keep each buffer's existing memory contract and compose the other native
arguments independently. Every global caller still checks the stronger object
requirement; a missing producer remains a caller refusal, and a field reload
gets no trust. The complete39-body scope advances5,admits4,loses0 with all
authority tables unchanged. This closes an argument transport gap, not the
initialization/writer/lifetime obligations of a field hint.

The [opaque-writer correction/CSVs](../archive/experiments/u-imports/opaque-writer-closure-20261017/analysis.md)
finds a closure shortcut in generated field evidence: read-only ordinary call
attributes could omit an opaque writer, while the pointer-cell analysis already
kept ordinary opaque calls unresolved. Three complete host counterexamples
withdraw six unsupported non-null/scalar-bound candidates; they never promoted
a read. Share the source-body/intrinsic-definition rule rather than trusting
mutable call or declaration attributes. The paired complete-source census adds
5,348 unresolved obligations in3,571 functions (354 in192 scheduler functions),
retaining every authority row, stored-value observation and existing qualifier.
These are metadata measurements, with no new KVM or in-place gain; every field
phase and unknown writer remains an obligation under the existing model.

The [assembly value-effect follow-up/CSVs](../archive/experiments/u-imports/assembly-value-effects-20261017/analysis.md)
keeps opaque writers open without mistaking every compiler barrier or read-only
instruction for a stored-value assignment. Complete constraint binding and MC
encoding/decoding remove10,290 such obligations across3,881 bodies; memory
clobbers and read-only call attributes are not effect proofs. Unknown bundles,
frame changes and unresolved machine effects still refuse. The source and all
write permissions remain unchanged; this supplies no phase or read capability.

The [locked stack barrier follow-up](../archive/experiments/u-imports/atomic-stack-values-20261018/analysis.md)
removes361 more false writer obligations without closing any field graph. An
unlocked identity update may overwrite a concurrent change; an arbitrary-address
identity update may trigger MMIO semantics. Restrict the value proof to concrete
locked native-stack scratch instructions and preserve every real operation.
The16-bit control also requires retaining the decoder's operand-size override;
unsupported semantic prefixes still refuse. All22 newly bounded return summaries
remain source facts, not publication or live-object capabilities. Separate KVM
private records match2,048 cases but complete neither field-hint nor loop PoC.

The [constructor-effect correction/CSVs](../archive/experiments/u-imports/construction-source-effects-20261017/analysis.md)
finds the same shortcut in sequential field summaries: an early read-only AA
filter skipped source calls, and MemorySSA could forward a saved cell past an
attributed writer. Check those calls from source before accepting either result.
Opaque declarations and unretained definitions stay open; intrinsic semantics
and actual instruction effects remain evidence. The complete-source comparison
withdraws63 summaries and recovers3 across19 real functions, without promoting
reads. Three saved-cell counterexamples reject the old forwarding; separate
native/eBPF KVM guests retain2,048 private-construction records. That fixture
does not establish a live kernel field invariant or complete either acceptance PoC.

The [original-caller retention control/CSV](../archive/experiments/u-imports/boundary-nullability-20261014/analysis.md)
finds two source-proof losses: aggregate call-return pointer members were
ineligible even under an exact source guard, and the native boundary erased
caller bodies before inference. Retaining original-image address facts fixes
one of20 ownership bodies in scoped KVM. It supplies no field or RCU lifetime;
actual callers still satisfy the stronger typed interface. Scalar-buffer
controls preserve their existing memory role, all20 authority tables stay
exact, and four invalid callers reject load-only. No annotation is added.

The [conditional forwarding correction/CSV](../archive/experiments/u-imports/checked-nullability-inputs-20261014/analysis.md)
finds a recurrence in argument descriptions: the native-forwarding rule still
used LLVM's optimization `nonnull` attribute to emit a trusted non-null
interface, although the shared field/argument source proof refuses it. Removing
that shortcut preserves all20 original objects and verdicts; the corrected host
counterexample refuses the inferred trusted tag. Source-required accesses and
guarded nullable forwarding remain. Forty-seven controls and2,048 fresh
separate-native representative records pass; no new original admission or
unsafe-execution claim follows.

The [private construction follow-up/CSV](../archive/experiments/u-imports/private-construction-20261013.md)
recovers seven normal-return allocator pointer values, six source-checked
non-null, by separating self-links from publication. A nocapture formal alone
does not establish confinement when the callee can reload the same address
from a self-link; complete source reads/writes must exclude those cells.
Both real allocator bodies still reject, and every effective nullability
table remains exact. Preserve this distinction before converting a sequential
constructor result into a published reader contract.

If each new source record needs another narrow write or pointer contract, the compiler may be adapting to a model that cannot express the intended in-place typed kernel memory.

The [allocator constructor check/CSV](../archive/experiments/u-imports/allocator-writer-layout-20261013.md)
finds the same distinction in writer accounting: an opaque allocation call
lost the enclosing function's original returned-record layout, omitting
both chunk constructors' metadata-array stores. Recovering that checked
layout records7/6 pointer writers but retains28/29 unresolved aliases and
every nullable field. The scoped allocator still rejects at60 and its real
caller at53; the private constructor matches2048 separate-native records.
Declared layout is not exclusive allocation, publication or a non-null read
contract. The governing model remains [memory-model.md](../history/idioms/memory-model.md).

## What happened

The [native producer source readback/CSV](../../experiments/v-verifier/NATIVE-ARGUMENT-REGISTERS-20261014.md) confirms that importing a pointer-valued native global via `.ksyms` still gives read-only raw memory under `__check_pseudo_btf_id`; only a struct-valued variable takes its typed-object path. The cell's loaded bits need a real pointee/lifetime producer. A typed local allocation also cannot replace the published caller stack frame used by the two walk regressions; the existing nominal-input control in [synthetic entry contracts](synthetic-entry-memory.md) already rejects that substitution. Inspect the variable kind and original allocation before proposing either repeat. This is source readback, with no new KVM or admission claim.

The [October 13 read-address ordering check/CSV](../../experiments/v-verifier/READ-ABI-BEFORE-LOOPS-20261013.md)
finds three formerly admitted bodies whose closed source read graphs become
unprovable after their arguments enter loop callback storage. Outlining reads
earlier alone recovers none. Applying the existing checked address-value ABI
before that storage recovers all three in scoped KVM, including a real caller
and callee. This preserves read-only address bits; it supplies no writable
pointer, field lifetime or rbtree parent provenance. Raw:
`results/v-read-before-loop-20261013/`; containing WK delta remains pending.

The [October 15 read-slice comparison/CSV](../../experiments/v-verifier/READ-SLICES-BEFORE-CAPTURES-20261015.md) finds the related loaded-field graph lost before callbacks. Earlier argument-packet lowering alone does not close those reads. Moving the existing C++ read pass ahead of capture gains three of65 scalar failures in a complete matched KVM scope; reversing its selected reads restores all67 original/support IR bodies exactly. No incoming memory requirement or stored-pointer lifetime is promoted. Both trusted-frame walk regressions remain rejected; this ordering supplies no typed frame producer. Raw: `results/v-scalar-read-slices-20261015/`.

The same rule also repairs the read-only map-metadata caller interface before
nominal BTF recovery selects a 320-byte callee contract against its caller's
zero-sized untrusted memory. All five real bodies admit in the paired scoped
load; only the root was rejected in WK's completed table. The other four
callees get no additional credit. Raw:
`results/v-read-forwarding-regression-20261013/`, cited by the same analysis/CSV.

That follow-up also recovers the battery-table caller and retains its real
callee: the baseline incorrectly presents an untrusted read-only input to a
writable generated-step interface and rejects write-authority erasure. The
existing address-value conversion before context creation keeps it read-only;
the scoped load admits at4,343 instructions. The callee was already admitted
in WK and receives no additional credit. No write-authority check is removed.

Current at fixed source `e155f9f0`, 2026-10-10: the generic checked rule has
landed in kernel `094d11884`, published with the parent in
[ffb7a7a9](https://github.com/eunomia-bpf/ebpfos/commit/ffb7a7a95956c2b2d099098e4bd4a0d3d73ab6e5).
The [landing assessment and CSVs](../archive/experiments/u-imports/typed-store-landing-20261010.md)
cite `results/u-typed-store-landing-20261010/`: 12 admissions, 38 rejections
and two unmeasured prerequisites in four-vCPU KVM, with unchanged limits.
Canonical two-level reads and source-checked insertion each match 64 separate
native cases. A new eleven-instruction unsafe RCU publication admits before
correction, never executes, and stops writer execution. Direct and parent-walk
variants now reject at seven/nine instructions because an ordinary field
would erase the stored pointer's modeled lifetime. Construction/publication,
non-null promotion and canonical list/tree barriers remain open; annotations
and read promotions both remain zero. These dated results supersede the
preparation states retained below, while WK's full rule delta is pending.


The 2026-10-09 [kernel-write design](../history/idioms/kernel-writes.md) and [U archive](../history/2026-10-10-u-imports-rounds.md) record optional writers, constructors, pointer markers, record links and targeted stock controls. The archive freezes new narrow contracts while testing the operator-approved typed-object memory model; the `init_rt_rq` pilot had a native run but zero eBPF cases after a wrong BTF name. [Implementation U](../../docs/implementation.md) assigns BTF-typed pointers, pointer-chain reads and L1 field authority as the deciding control. The original lessons explicitly calls this a model question.

The earlier [2026-10-06 scalar-write pilots](../history/toolchain-before-end-state/m2-native-field-routes/WRITE-PILOTS.md) already separated field permission from pointer facts: exact five scalar-field declarations admitted both complete source bodies only with the retired borrowed native-context entry. The independently checked global `linux_binprm` argument still rejected as untrusted despite its exact field grant; absent declarations and wrong-width declarations also rejected. Paired KVM executed 46 compiled calls across the two pilots with matching BusyBox output. The declarations were explicit reviewed input, not inferred ownership; source synchronization and lifetime remained native. Raw: `results/m2-write-pilots-20261006.tar.gz`. This preserves the negative control without importing the retired entry mode into today's compiled-kernel design.

## Stock control added on 2026-10-10

The [typed-memory control](../../tests/typed-kernel-memory/README.md) admits
ordinary typed pointer chains and a real per-CPU field write, but the same L1
field hook also admits scalar `7` into a pointer slot (six processed
instructions). The unsafe program was never executed and the candidate patch
was reversed. The upstream hook has neither the stored-value register nor the
current subprogram; field identity alone therefore cannot establish safe
pointer updates or per-function authority. Deprecated walked BTF pointers
also do not establish destination lifetime. Keep this as an open model problem,
not a new narrow contract or a union of functions' permissions.

The control's setup and emission findings have their own files: [configuration/layout cohort](configured-btf-layout-cohort.md), [named BTF parameters](unnamed-btf-function-parameters.md), [userspace oracle stack alignment](native-oracle-module-stack-alignment.md), [source read width/alignment](source-load-width-and-alignment.md), and [typed helpers versus emitted instructions](typed-helper-versus-instruction-emission.md). The unsafe admitted pointer-store recurrence is recorded with the [field-value safety lesson](px2-field-authority-value-type.md).

Evidence: [84fbdb97](https://github.com/eunomia-bpf/ebpfos/commit/84fbdb97), `results/u-typed-memory-20261010.tar.gz` (failed attempts, corrected serial/verifier logs, configuration identity, BPF and JIT exports), retained `results/u-typed-memory-20261010/summary.json`.

On 2026-10-10 [5e82142b](https://github.com/eunomia-bpf/ebpfos/commit/5e82142b) records the [memory-model options](../history/idioms/memory-model.md) and [evidence CSV](../history/idioms/memory-model-evidence.csv). Corrected archived U logs independently validate trusted/untrusted globals; PX2's earlier optional-BTF static fallback does not establish those contracts. Valid-object `device_is_bound` outputs match 64/64 separate native/BPF cases. U did not execute invalid pointers; type bounds alone still establish neither lifetime nor native fault equivalence.

Published [PX3 fault reads](../../experiments/proto/archive/native-abi/untrusted-btf-faults/analysis.md) on a different image measure zero recovery versus native sentinel/flag; [dependent-store controls](../../experiments/proto/archive/native-abi/fault-conditional-store/analysis.md) measure 384 missed and 768 extra stores when fault status is guessed. Their constructed private-memory protocols establish neither global argument contracts nor general lifetime safety. The [fault-status lesson](fault-status-store-effects.md) owns the detailed finding; this update integrates published evidence without a new execution.

The 4,216 first-failure candidates are a screening pool from completed WK 001808, not expected admissions, and overlapping blocked closure ranks cannot be added. The options publication itself implemented and authorized none of them; the later operator decision below is distinct.

On 2026-10-10 [84d7786f](https://github.com/eunomia-bpf/ebpfos/commit/84d7786fcd7a4180c8c558034b4069d5f6130988) records the operator's approval of option (b), one generic, upstreamable typed-pointer-store rule. It checks the destination and stored value, active function's field authority, pointee compatibility, nullability, address space and lifetime wherever references, RCU or transfer are modeled. It changes no budget. Lifetime outside those modeled cases follows preserved Linux discipline and is explicitly not proven in general. [Design decision](../../docs/design.md), [memory-model decision and decisive matrix](../history/idioms/memory-model.md), [AGENTS.md](../../AGENTS.md).

[6f6937df](https://github.com/eunomia-bpf/ebpfos/commit/6f6937df5c69c455406fe35261b306aee3635145) removes the stale hold and starts preparing that control. At this review's source `83dbaf1f`, the matrix is still explicitly unexecuted: approval is no safe-store admission, whole-image gain or implemented-rule proof. The removed destination-only candidate remains unsafe evidence rather than the approved implementation. [Frozen decision](https://github.com/eunomia-bpf/ebpfos/blob/83dbaf1f/docs/idioms/memory-model.md).

## Root cause

The [October 11 qualified-global control and CSVs](../archive/experiments/u-imports/qualified-arguments-20261011.md)
find the same qualifier loss at the independent global boundary: correct
program TYPE_TAGs on struct, int and void formals still admit 24 ordinary-pointer
calls in both canonical-config Clang and GCC diagnostic guests. None executes.
Walking qualified fields safely did not repair formal decoding or entry-state
initialization. L1 `9613b4be0` retains address-space restrictions in both and
checks every pointer call; an RCU formal rejects until independent lifetime is
modeled. The same-config GCC pair has nine admits/25 rejects, including a
matching actual per-CPU pass and rejected direct read. The ordinary canonical
atomic differential matches separately; qualified/invalid execution and
whole-image gain remain unclaimed. No annotation or read promotion is added.
The canonical Clang production replay also passes all 34 argument and 15
primitive-field cases, with a separate-native atomic differential.

The same control then finds lifetime loss at that boundary: direct live RCU
and acquired-reference publication into ordinary `task_struct.last_wakee`
rejects, but a trusted global writer admits both because independent entry
verification erases `MEM_RCU`/reference identity. Neither unsafe program executes.
L1 `abcf8e9b6` refuses that erasure for writable contracts; two read-only
untrusted borrows retain admission. GCC #29 checks six cases and the 34-case
argument matrix, then matches the separate-native atomic differential. The exact
pushed canonical Clang image also passes all 55 focused cases (15 admit/40 reject)
and that differential; its configuration delta is empty, without a fixture.
Initial `group_leader`/`parent` destinations were RCU-protected and therefore
valid calibration admissions, not counterexamples. Two early read-only controls
stopped before verification with EINVAL: zero authority count requires a zero
authority pointer too. Their raw attempts remain distinct from the corrected
six-case control. Source field qualifiers and a real verifier log must determine
what a verdict establishes; load failure alone cannot establish the rule.

WK's [saved-control readback/CSV](../history/wk-runs/wk-20261011T115921Z-contract-boundary-readback.md) confirms the 24 corrected argument cases used the exact C6 image of the active full batch; eight original argument admissions remain. The two lifetime-publication corrections use the intermediate 9613 image as their before arm. The three queued-image arms total 55 cases (15 admit/40 reject), with no case entry execution. Their raw case records match U's extracted verdicts. These focused counts disclose the active image's known contract limitation without claiming an original-function or closure delta; the full frozen run and repaired-image handoff remain pending.

The [October 11 `is_x86_event` regression diagnosis/CSV](../../experiments/v-verifier/X86-EVENT-REGRESSION-20261011.md)
reads WK's saved `0326` KVM checkpoint. An unchanged source unit moves from
scalar-address reader calls to an untrusted typed argument and `pmu` reload;
the reload remains nullable and the following source field read rejects.
The earlier reader admission establishes no nonnull field/phase fact for
the typed body. Correct source offsets alone cannot repair that missing
obligation. No new execution, annotation or pointer contract is introduced;
the regression remains open under the approved model and pointer-work hold.

The same analysis/CSV now reads completed WK `052645Z`: `is_x86_event`
still rejects the nullable typed reload, while all four earlier V repairs
remain admitted. Recovery of the earlier losses does not retire this later
regression. The NULL writer below still excludes a blanket non-null field
annotation; no additional rule or KVM run follows from this readback.

The [October 11 field-argument screen/CSV](../../experiments/v-verifier/FIELD-ARGUMENT-SCREEN-20261011.md)
corrects V's later blanket hold: the original decisive criteria permit
separately rejected real bodies. U's landing matrix records the required
safety controls and valid insertion differential; its two unmeasured
prerequisites do not undo those results. This readback permits the approved
model's compiler work but proves no missing `pmu` use-phase fact.

The same regression's writer-table readback finds a real NULL assignment to
`perf_event.pmu` in `perf_try_init_event`'s error path (source line 13118).
U's archived accounting records two writes, one NULL and one maybe-NULL,
with `effective_nullable=1`. This defeats a blanket field annotation;
correct recovery must distinguish a checked use phase from initialization
failure. The existing regression report/CSV cite the saved writer tables;
this is host evidence, with no new compiler rule or guest execution.

At fixed source `a554703c`, the 2026-10-10
[list/tree phase record](../history/data/proto-list-tree-writer-phases-20261010.md)
adds a native KVM counterexample to a blanket field invariant. A single-vCPU,
4-GiB canonical Linux #10 guest observes temporary NULL `next` links during
`list_sort`, poisoned links after `list_del`, reset hlist links and nullable
tree children with masked integer parent encodings. The C++ census separates
direct stores, atomics, initializers and expanded bulk writes; its phase labels
are inferred from source names, not proved state transitions. Opaque writes
and unresolved identities leave the universal writer argument open. This is
native fixture evidence about Linux states, not stock admission or concurrent
kernel coverage. [Phase cases](../history/data/proto-list-tree-writer-phases-20261010.native-phases.csv),
[writer coverage](../history/data/proto-list-tree-writer-phases-20261010.coverage.csv).

The later [2fd4a2c8 control](https://github.com/eunomia-bpf/ebpfos/commit/2fd4a2c8761e07c8cdaea8b0ff3c817d375bde28) executes the decisive matrix after the earlier `83dbaf1f` boundary. It rejects the specified scalar/type/authority/expired-reference negatives, but admits NULL into stock-never-NULL `task_struct.group_leader` at seven processed instructions. That wrong-value program is never executed; the diagnostic patch is removed and rollout stops. Valid loaded-pointer insertion and the real independently checked LRU writer still reject on unmodeled persistent publication. The 64/64 matching read outputs are neither a writer nor topology result. The distinct [read-side-facts lesson](typed-store-read-facts.md) owns this further trap; [analysis and three extracts](../archive/experiments/u-imports/typed-pointer-stores-20261010.md) preserve actual image #34, LLVM 18.1.3, four-vCPU identities and failures.

Inference: local pattern coverage was growing around the same provenance and write-authority mismatch. The contracts’ scoped successes do not establish a general shared-memory model.

## Options and trade-offs

More narrow rules are practical for closed fixtures but increase effort and exclusions without necessarily preserving general Linux sharing. Broadly trusted memory is convenient and unsound without type, extent, lifetime and exact source writes. A coherent typed-object model with a small stock KVM control clarifies feasibility before compiler rollout; it fits P3/P4 and avoids copies, but acceptance and performance remain open.

The options make the design conflict explicit. Generic contracts using existing stock pointer/reference rules preserve the earlier unchanged-verifier requirement, but their whole-kernel reach is unknown. The approved value-aware, lifetime-aware extension aims to preserve Linux addresses/layouts and plain accesses without extra instructions for ordinary accesses; verification and resource-operation costs remain unmeasured. Arena confinement alone protects neither field values nor lifetime and changes storage/addressing assumptions. BPF-allocated objects/kptr slots enforce particular reference transfers but change allocation/layout operations and do not type every ordinary pointer field. Each costs substantial compiler/safety work; all admission fractions remain unmeasured. The positive/negative KVM matrix is still required, and any wrong-value or expired-reference admission defeats the chosen option. [Options and control](../history/idioms/memory-model.md).


The [October 10 destination decision](https://github.com/eunomia-bpf/ebpfos/commit/85b558850eca7850251ae2fb79c99765cbb76775) adds compiler work to collect every field writer and carry a field's nullability through reloads. Relying only on preserved Linux destination invariants would avoid that analysis but narrow the stated safety guarantee; the decision instead retains checked destination facts. When inference is incomplete, a separately justified type/field annotation can add a property every store must prove. Treating it as an unchecked nonnull promise would repeat the missing proof. This preserves source addresses/layouts and unchanged budgets; verification effort and runtime performance effects are not measured by the policy update. [Current verification boundary](../../docs/design.md#verification).

The landing makes the model's separate obligations observable: a source NULL
check can establish an address without authorizing publication beyond RCU.
Allowing any live RCU value into an ordinary field is convenient but loses the
lifetime on its next read; requiring the destination's read contract to retain
that protection adds generic type/lifetime analysis and preserves the tested
negative. Blanket same-allocation restrictions would instead block ordinary
borrowed Linux publication beyond the approved modeled-lifetime boundary.
Source synchronization still carries lifetime outside that model. The valid
64-case insertion does not establish canonical LRU execution, fault behavior
or a runtime speedup. Kernel value/lifetime checks and pre-load field binding
implement the approved [design verification rule](../../docs/design.md#verification);
the private execution-fixture patch remains under tests, outside the product.
[Landing and counterexample extracts](../archive/experiments/u-imports/typed-store-landing-20261010.md).

A blanket non-null field declaration avoids analysis but contradicts the
measured sorting/deletion phases. A conservative nullable fact preserves those
Linux writes and leaves destination uses dependent on actual source checks;
it can therefore keep valid but insufficiently proved routines rejected.
Phase-specific construction/publication facts could recover more admissions,
at the cost of proving each transition and every store, including bulk and
opaque effects. An unchecked phase label or field annotation would replace
that proof with an assumption. These are inferred design alternatives;
neither admission gains nor runtime overhead were measured in this native
control. The approved rule's checked field facts remain in
[the memory model](../history/idioms/memory-model.md), with no inserted source checks justified by this evidence.
[Native phase assessment](../history/data/proto-list-tree-writer-phases-20261010.md).

## Decision and rule location

[Implementation lane rules and U memory-model task](../history/2026-10-25-implementation-before-organization.md) require the half-page rule and stock control; [design function/type authority](../../docs/design.md) remains the required property.

The operator's [typed-store decision](../history/idioms/memory-model.md) selected option (b); current approved rules are recorded in [design changes](../../docs/design/changes.md). The unsafe destination-only candidate remains removed. The decisive matrix must independently validate real global contracts and reject wrong values, incompatible pointees, unrelated authority and expired references before landing or rollout; successful valid execution and WK coverage remain separate evidence.

The failed-candidate/question stage remains historical evidence at [f299940e](https://github.com/eunomia-bpf/ebpfos/commit/f299940e32acf0b22f2e6d99db78793a080250c0), where WK retained its stock guest. The later [October 10 decision at 85b55885](https://github.com/eunomia-bpf/ebpfos/commit/85b558850eca7850251ae2fb79c99765cbb76775) selects strict destination nullability for the approved generic typed-store rule and continues its implementation. The [nullable-reload lesson](nullable-reload-is-not-a-valid-write-destination.md) owns the distinct invalid-destination control. Today's [memory-model decision](../history/idioms/memory-model.md) requires facts from all field writers, nullable reloads checked before destination use, and any supplementary type/field annotation checked at every store. Those are additional obligations, not trusted assertions or per-function exceptions. At the [reviewed cutoff](https://github.com/eunomia-bpf/ebpfos/blob/89d4549b219403a863ca3dce8252529a95156db1/docs/idioms/memory-model.md), the temporary patch remains removed and no product rule, rollout or WK gain is claimed. The compiler/OS obligation remains **open**; the October 6 borrowed-entry controls do not satisfy it.

The later [strict-destination retry](../archive/experiments/u-imports/typed-store-nullable-destination-20261010.md), published in [e2039bcf8](https://github.com/eunomia-bpf/ebpfos/commit/e2039bcf8), supplies 48 diagnostic KVM verdicts: twelve admit, 36 reject, with two prerequisites unmeasured. The former NULL-reload write now rejects; the explicitly source-checked insertion admits and matches 64/64 native topology/effect snapshots. Two-level reads separately match 64/64. Canonical LRU now rejects at an unchecked nullable destination, hlist deletion has no verdict because `kfree` is unresolved, and rbtree integer parent pointers retain scalar refusals. These distinctions prevent carrying the earlier LRU admission into the stricter rule. The image-wide facts and construction/publication analysis remain unfinished; the private execution fixture must not land as L1. This is diagnostic safety evidence, with no canonical source guard insertion, product rollout or WK gain. Raw: `results/u-nullable-store-20261010/`; [key verdict CSV](../archive/experiments/u-imports/typed-store-nullable-destination-20261010.csv).

The generic rule subsequently lands in kernel `094d11884` on 2026-10-10 while
the shared kernel checkout still contains uncommitted private execution-fixture
changes. The [WK committed-image preparation/CSV](../history/wk-runs/wk-typed-store-image-094d11884.md)
builds the pushed archive, excluding `memory_control.c` without changing those
foreign edits; canonical configuration has no difference after olddefconfig.
This is host preparation, with no new L1 verdict. The sole-controller handoff
waits for the current complete stock named audit, freezes that compiler, then
freshly compiles against matching L1 descriptor BTF for the paired measurement.
121 host tests include completed/incomplete-arm, configuration-change and
already-L1 controls. A generic commit alone does not make an existing private
fixture image the corresponding product image.

## Notice it early

When another contract repeats the same bounds/provenance shape, compare the actual stock pointer kind against the intended kernel object model. Do not count a prepared fixture as execution.

Check both sides of each pointer store, including the current writer and the modeled lifetime after transfer or RCU exit. A destination-only success cannot discharge value safety; a compatible pointee cannot discharge an unmodeled lifetime. The [decisive matrix](../history/idioms/memory-model.md) keeps those obligations separate from approval and from valid-case execution.

In the negative matrix, cross a source NULL condition with live scope,
post-unlock use and publication into ordinary versus RCU-preserving fields,
including a parent walk. Keep accepted read controls, accepted writers and
actual effect comparisons separate; missing bindings remain unmeasured.
These are discriminating cases from the [landed control](../archive/experiments/u-imports/typed-store-landing-20261010.md),
not a general Linux lifetime proof.

Before promoting a field to non-null, inspect initialization, transient
algorithm states, unlinking and reconstruction as well as the normal linked
state. Keep layout candidates, inferred phase names and observed nonzero
values separate from universal type/lifetime facts. The recorded control's
temporary NULL and poison states are early counterexamples to the shortcut;
the census's unresolved writers explain why a positive sample cannot close
the proof. [Native cases and coverage](../history/data/proto-list-tree-writer-phases-20261010.md).

Query source nonzero evidence at the store instruction, with dominance:
a check on a different value, another path or a later instruction does not
establish the stored value's address. Linux's address-zero-permitted LLVM
model can suppress ordinary nonnull inference even for an explicit source
NULL comparison. The [guarded-writer control/CSV](../archive/experiments/u-imports/guarded-writer-facts-20261012.md)
retains that initial failed inference, checks the comparison separately and
passes 31 fact controls plus 2,048 separate-native KVM effect records. The
evidence still establishes only nonzero bits, with every effective field
nullable and no core admission gain.

## Related lessons

[loaded pointer is scalar](loaded-pointer-is-scalar.md), [percpu delta](percpu-delta.md), [function type safety units](function-type-safety-units.md).

[9dd339fb](https://github.com/eunomia-bpf/ebpfos/commit/9dd339fb)'s 2026-10-10 update integrates the published fault-status and dependent-store observations into the model options; it executes no new test and authorizes no verifier change. The later-in-this-review [warmed-PTE control](pte-fence-versus-tlb-invalidation.md) supplies a separate native distinction: PTE bytes, memory ordering and effective translation are different facts. Type/layout bounds alone establish neither current physical destination nor complete object lifetime. That control tests no compiled KOperation or pointer-store contract and therefore does not select a model option.

## Red-black membership and reuse, 2026-10-11

The [rb-node reuse prototype](../../experiments/proto/archive/typed-memory/rb-node-reuse-phases/analysis.md)
adds native field-phase observations, not a store-rule implementation. One
KVM guest completes 732 private, exclusively owned tree cases (seven sizes,
three insertion orders, every victim, erase/replace), with 2,928 topology,
parent/color and black-height checks and zero failures. All objects stay live.
Erase and replacement leave every victim's parent/color and child fields
unchanged, and all victims still report `RB_EMPTY_NODE == false`. Zeroed
allocations also report false, despite NULL parent and children.

`RB_CLEAR_NODE` writes the self encoding in all 732 cases; it changes no child
field. 348 cleared nodes retain at least one child, including 342 with two.
The source marker test makes both cleared-node walkers return NULL. Reuse
through `rb_link_node` resets both children to NULL before rebalancing in all
cases. Selected linked roots have NULL parents in 42 cases; cleared parents
are self in all cases. `__rb_parent_color` remains an integer encoding.

Membership, the marker, child initialization and readable live tree relations
are separate facts. Neither detachment nor a self marker grants a fresh-record
contract, reader exclusion or a typed parent from a nonzero integer. A child
non-null annotation would conflict with actual link initialization and leaves.
This extends the earlier phase counterexamples; U owns checked phase inference.
No universal field fact, BPF admission, concurrent-reader reuse or WK gain.
[Cases and grouped counts](../../experiments/proto/archive/typed-memory/rb-node-reuse-phases/README.md),
raw `results/proto-rb-node-reuse-phases-20261011/corrected/`.

## Literal NULL versus nullable-pointer flags, 2026-10-11

[The ACPI bitwise control and CSVs](../archive/experiments/u-imports/atomic-bitwise-20261011.md)
retain a stock admission of a literal-NULL call into an independently checked
`arg:nonnull` global with an unconditional atomic write. It was never executed.
`check_mem_reg` deliberately accepts NULL for nullable memory arguments; the
subsequent contract check inspected only `PTR_MAYBE_NULL`. Scalar zero has no
such flag. L1 ef7172974 checks both representations and rejects the same call
at two instructions, retaining valid independent admission and 4,128 matched
separate-native execution records. Budgets and permissions are unchanged.
This is a caller-validity obligation in the existing memory model, not a new
pointer origin or a per-function contract. Check both literal NULL and a
maybe-NULL pointer when testing any non-null interface. Raw:
`results/u-atomic-bitwise-20261011/`; added selftest harness cases are unexecuted.

WK's [replacement image startup/CSV](../history/wk-runs/wk-typed-store-image-ef7172974-start.md)
withdraws the older pending `743b4ca42` descriptor request and builds the pushed
repair with the canonical configuration. The current frozen baseline retains
its actual earlier verifier identity; prior named-body admissions are not
retroactively reclassified as checks by the repaired verifier. The replacement
is consumed after the complete baseline audit and queued timing replay, with
fresh matching descriptor compilation and source write tables. This is a host
handoff action following U's observed counterexample, not another KVM verdict.

### Address-space loss through walks, globals and aliases, 2026-10-11

[The qualifier control and CSVs](../archive/experiments/u-imports/qualified-loads-20261011.md)
retain three never-executed counterexamples: eight qualified read/global
admissions after the walk cleared address space; four global admissions after
only the walk was repaired; and an original per-CPU VAR classified as ordinary
because the containing-area DATASEC omitted its alias. The final generic checks
retain qualifiers, reject incompatible untrusted calls, and classify vmlinux
templates from their actual section. Twenty fixture-qualified controls pass;
production raw/selected symbol cases reject/admit at two/seven instructions.
The GCC BTF lacks two canonical qualifiers, so their paired controls use a
removed metadata-only fixture. Initial stock globals stopped on ambiguous BTF;
that setup failure is not a qualifier verdict. Canonical ordinary-memory
replay matches 4,096 sequential pairs and 32 separate-native four-CPU rounds;
it proves neither qualified writes nor fault fidelity. No annotation is added.

### Primitive pointees still erased address spaces, 2026-10-11

The struct-walk repair did not cover `WALK_PTR_UNTRUSTED`: primitive/void
pointees lost their field tags and became ordinary read-only probe memory.
A 15-case focused KVM control on actual canonical fields admitted six
qualified direct reads/global calls before repair; none was executed. Scanning
all pointer tags and retaining user/per-CPU address spaces in this ABI makes
all nine qualified cases reject while four ordinary reads/calls still admit.
The private metadata fixture is removed before the product build. A separate
original-Linux valid-memory replay matches 4,096 pairs and 32 four-CPU rounds;
it proves neither native source-tag availability nor phase/fault fidelity.
BTF void is ID 0: an initial control-tool refusal stopped after nine cases;
that incomplete output remains evidence, not a verifier rejection.
[Analysis and every message/identity](../archive/experiments/u-imports/qualified-primitives-20261011.md),
raw `results/u-qualified-primitives-20261011/`. No new field annotation or read
promotion. The generic check lives in [the memory rule](../history/idioms/memory-model.md).

The [canonical-configuration follow-up and CSVs](../archive/experiments/u-imports/canonical-qualification-20261011.md)
reproduces all six primitive qualifier counterexamples without a metadata
fixture on the existing Clang/full-LTO L1 image. The repaired committed image
passes the same 15 cases; the ordinary valid-memory native differential still
matches 4,096 pairs and 32 four-CPU rounds. Kernel Kconfig makes
`PAHOLE_HAS_BTF_TAG` depend on `CC_IS_CLANG`, and `compiler_types.h` additionally
requires that config and the compiler's `btf_type_tag` support. Thus the earlier
GCC image's missing source tags cannot establish canonical tag availability.
This follow-up does establish those native tags, without proving compiler
qualified-global emission or general destination phases. Annotation delta 0.

### Trusted per-CPU global argument classification, 2026-10-11

The [loaded-operand control and CSVs](../archive/experiments/u-imports/percpu-operands-20261011.md)
uses correct program BTF and the production canonical Clang image. Two required
trusted per-CPU global positives still reject at two instructions:
`R1 type=percpu_ptr_ expected=ptr_, trusted_ptr_, rcu_ptr_`. Matching address
space is necessary but the stock BTF-argument type class still excludes it.
Untrusted globals pass the call boundary but reject CPU selection; a selected
ordinary pointer rejects the qualified call. Static read/update cases admit
with caller-derived types and the required field authority. Their 1,024-read
native comparison does not establish independent global admission. No verifier
check is weakened to bypass this remaining ABI obligation. Raw:
`results/u-cpu-bindings-20261011/final/`.

## Qualified global classification repair, 2026-10-11

[Focused control/messages and CSVs](../archive/experiments/u-imports/percpu-global-contracts-20261011.md)
retain a valid trusted per-CPU global rejected before its GS instruction:
`R1 type=percpu_ptr_ expected=ptr_, trusted_ptr_, rcu_ptr_`. Exact space
matching alone did not make helper-oriented pointer classification a complete
global contract. Kernel 5c4c21634 compares underlying classes only after exact
space matching, then runs the ordinary native pointee/offset checks against
the unchanged register. Helper checks, lifetime and nullability restrictions
remain. Wrong pointee, scalar/NULL stores and foreign authority reject; global
read/update and global-to-global reads admit. Three read paths match 3,072
separate-native GS records; no actual current-task or CPU-number writer runs.

The first GCC replay also correctly reported absent native primitive tags:
its diagnostic primitive loads differ from canonical Clang and cannot establish
qualified-field safety. The strict assertion failed after both guests completed;
raw `results/u-percpu-global-contracts-20261011/controller-first.log.gz` and
`gcc-candidate-outputs.tar.gz` retain every result. GCC's 62 required controls
are separate from 15 unqualified diagnostics. Final canonical Clang replay
passes all 77 cases (21 admit / 56 reject), with native field tags and no
configuration delta; three read paths match 3,072 separate-native records.
This repeats the existing configuration/layout cohort trap, with no unchecked
annotation or qualifier promotion.

The additional literal-NULL control keeps the value in the independently
checked writer body. Passing literal zero only through an `ARG_ANYTHING`
formal makes the callee see an unknown scalar: its refusal proves stored
value typing, not the non-null annotation. The revised body rejects with
`NULL violates read-side nonnull field`; the adjacent CSV distinguishes
the initial and literal-body six-case controls. Both are load-only. This
repeats the independent-entry fact-erasure trap; no rule change was needed.

[Typed operand-store writer accounting](../archive/experiments/u-imports/cpu-pointer-stores-20261011.md)
finds that an opaque scalar-returning GS call can still write a pointer field.
The compiler now consumes its exact source footprint and preserved stored
operand, including literal NULL, in the pointer/nullability table. Its widened
scalar ABI is not the write width; an arithmetic amount is not a new pointer
value. Both pointer writers remain effectively nullable. The first execution
harness's wide observation read also crosses BTF member bounds and correctly
rejects; exact-width observations repair the diagnostic, not the verifier.

[Bounded array writer accounting](../archive/experiments/u-imports/bounded-pointer-writers-20261012.md)
finds the same split between destination identity and stored-value evidence:
the loading table already enumerated array members while the pointer-fact
walk omitted their NULL writes. LLVM-proved signed index ranges now join
those writes under the declaring field, once per source instruction; every
possible span remains in the diagnostic table. Unrestricted, negative,
out-of-array and partial writes remain unknown, with unchanged loading
permissions and effective nullability. An `inbounds` GEP alone does not prove
the index range. Nine new and 25 existing host controls pass; 2,048 separate
native/KVM private-storage records match. The two real core loads retain
their old refusals; the fact repair supplies no admission or publication proof.

V's October 12 [reader screen/CSV](../../experiments/v-verifier/WK-TYPE-READBACK-20261012.md) finds 59 nominal read-only argument matches in writing bodies, without a new rule or guest. In the actual `buffer_pipe_buf_get`, LLVM marks `pipe_buffer *` read-only while a loaded integer field is reconstructed as `buffer_ref *` and used for volatile and atomic writes. The existing native-object use walk stops at that integer load; its positive result alone does not close the transitive effects. Whole-function read-only filtering therefore cannot simply be replaced with the formal's `readonly` attribute. An enclosing hybrid-PMU cast in `nvl_latency_data` independently requires a construction-phase proof. Retain these source obligations before claiming an admission repair; raw queries and original instructions are in the cited compressed follow-up.

### Indexed CPU store template displacement, 2026-10-12

The [indexed store rule/CSV](../archive/experiments/u-imports/indexed-gs-stores-20261012.md)
first passed an original symbol's constant section offset in the template
operand. Stock CPU selection rejects that modified pointer even when the
source proves the variable index zero. Put constant symbol/field displacement
in the existing instruction payload and retain only the original variable
terms in the template operand. The corrected source families match 2,048
separate-native records; deleting the source index condition still rejects
variable template access, and missing writer authority rejects before storage.
Binding a global and preserving an index supplies neither its bounds nor a
field span or pointer lifetime. The original cache body compiles but its real
slow-path callee is missing from the standalone load, so its own admission
remains unmeasured. Initial products and rejection logs remain compressed.

[Indexed arithmetic regression/CSV](../archive/experiments/u-imports/indexed-cpu-arithmetic-20261012.md)
finds the same split in GS RMW: finite source-choice lowering existed, but
the pointer fallback refused a bound original global. Reusing the store's
constant-payload/variable-operand rule restores compilation without certifying
the index. The real original still rejects signed unbounded CPU arithmetic;
the source-guarded private family matches 1,024 separate-native records, while
its unchecked variant rejects and never executes. Identical pure GEPs in
read/write constraints may bind before CSE; different offsets or separate
volatile loads cannot share that equality. Keep a compilation recovery
separate from own-body admission and call-graph closure.

### A constructor store is not a publication proof, 2026-10-12

[Normal-return analysis and CSV](../archive/experiments/u-imports/constructor-postconditions-20261012.md)
show the real `prb_init` field stores followed by writes through other formals.
Without disjointness, those writes can overlap the ring object. Recording only
the first descriptor/info assignment would overstate its final value. The
compiler now joins all return paths and discards possible clobbers, partial
writes, opaque effects and stale loop SSA values. The boot zone initializer
has two nonzero source-address results; dynamic setup/reset remain unresolved.
Neither result certifies a published reader state or allocation lifetime.

Twenty-five host cases retain later NULL, alias, skipped-path and integer
counterexamples. Existing 31 writer controls and all old table bytes remain
unchanged. A private constructor's 2,048 address-word/NULL/marker observations
match native Linux separately; no pointer is dereferenced or promoted. Its
sequential result does not prove concurrent publication, core execution or
whole-image admission. Keep construction values separate from linked/deleted
phase and all-writer facts; no new annotation is used.

### An address declaration still needs its logical user type, 2026-10-12

[Copy register contracts/CSV](../../experiments/v-verifier/REGISTER-COPY-20261012.md)
retain WK's rejection `arg#2 address requires an otherwise unqualified user pointer`.
The first directional clone copied the original void-pointer prototype and
added only `arg:address`; the verifier correctly refused it. The repair carries
the caller's user domain qualifier while preserving pointee, wrappers and
physical signature. Other domain/lifetime tags refuse. It grants no user-memory
access, extent or runtime limit; twenty host expectations pass and WK measures
the actual containing call.

## Probe-only pointers do not establish non-null caller facts, 2026-10-12

The [shared nullability contract/CSV](../archive/experiments/u-imports/image-nonnull-20261012.md) found that `bpf_rdonly_cast(NULL, type)` and old untrusted global formals can lack `PTR_MAYBE_NULL` while still representing NULL. Fault-safe reads explain that historic abstract state; it cannot satisfy the new explicit non-null caller obligation. The final generic contract refuses these probe-only origins without granting trust or changing old probe behavior. Real KVM controls reject both the cast and NULL/scalar forwarding through an old global. A NULL guard on a native typed field passes, while an unchecked field rejects. The field's construction, lifetime and publication remain separate obligations governed by [the memory model](../history/idioms/memory-model.md).

## Distinct construction objects still need complete write footprints, 2026-10-12

The [actual-constructor analysis/CSV](../archive/experiments/u-imports/construction-calls-20261012.md) initially queried disjoint allocation roots before bounding a write. That overreached for unknown offsets/counts and crossing spans. The corrected source analysis clears a clobber only when its complete constant span fits the actual object; otherwise the field value stays unresolved. Fifty-five helper controls and unchanged default tables retain that distinction. The three real ring fields remain unresolved because allocation identity and publication are still missing; sequential constructor values grant no reader permission under [the memory model](../history/idioms/memory-model.md).

The [original member equality proof/CSV](../archive/experiments/u-imports/address-equality-20261012.md)
checks signed offsets with wider arithmetic and requires the final address
inside the complete object. A dominating comparison to an embedded member can
justify `container_of`; a variable zone index still needs its own bound. The
canonical count stays 813 and both priority functions remain unresolved. Do
not confuse a non-null containing address with a published non-null field.

The [closed global-cell check/CSV](../archive/experiments/u-imports/global-pointer-cells-20261012.md)
found two distinct boundaries: a genuine all-writer source address fact still
needs actual verifier pointer flow, and a source initializer alone cannot close
machine writes or published target fields. Its initial load-only prediction
was wrong because the backend forwarded the stored pointer instead of reloading
bits; the saved trace and final control retain that valid admission. Unresolved
external calls cannot be waived by optimizer memory attributes. Volatile loads
and fences require their actual read/ordering semantics, while nonordinary
accesses to the cell itself remain refused.

The [shared store/caller source proof and CSV](../archive/experiments/u-imports/field-source-nonnull-20261012.md)
found another recurrence of the same gap: the old field table accepted an
optimization-only LLVM `nonnull` formal as field evidence, although the caller
rule refused it. Both now use exact source branches, checked argument roles and
closed caller/cell facts. The counterexample changes from one non-null candidate
to a maybe-NULL writer. Nine optimization-only normal-return address claims
are withdrawn while all ten exact source values remain resolved. Earlier NULL
checks must be followed through the dominator tree; the nearest condition alone
misses independently checked select operands. Boolean implications preserve
edge truth, and a new load cannot reuse an older load's check. No field read,
publication, lifetime or trust fact follows from these address candidates.

The [conditional-check follow-up/CSV](../archive/experiments/u-imports/null-select-20261012.md)
finds the same source implication represented by an i1 selection. Every
possible selected arm reaching the observed branch must justify the exact
pointer value. An unchecked arm or a later reload cannot borrow another
arm's fact. Arguments and stores now share that proof; effective fields
still require every writer and the publication phases. The first execution
fixture became an AND under ordinary frontend metadata and therefore did
not exercise the new case. Disabling optimization-only noundef analysis
produces the actual selected condition; old/new source facts are0/1 and
2,048 separate-native records match. Inspect the fixture's actual source IR
before assigning a successful run to a new inference rule.

The [nullable-join follow-up/CSV](../archive/experiments/u-imports/null-joins-20261012.md)
finds an earlier refusal: an original PHI/select with a NULL arm failed
origin eligibility before its actual NULL branch was examined. The field
table's separate origin classification repeated that refusal after the
shared proof was repaired. Both now retain the valid nullable alternative,
then require the exact use-site source check. An unchecked NULL arm remains
nullable and literal NULL never becomes non-null. All44 field controls stay
effectively nullable; the66-instruction global fixture matches2048 separate
native records. A new BusyBox-traced argument fact belongs to an already
admitted body, so it cannot be counted as a new admission.

The [optional instruction-buffer repair/CSV](../../experiments/v-verifier/OPTIONAL-INSTRUCTION-BUFFERS-20261013.md)
finds a qualified, NULL-sensitive input left at one byte despite an existing
eight-byte protected load. A decoded scalar footprint supplies a minimum
caller-checked span independently of address observations; it never proves
allocation or non-nullness. Retain the original pointee size, qualifications,
annotations and NULL branches. Literal dead IR arms first inflated the console
requirements to24/40 bytes; following constant branches yields16/32 without
source assumptions. The old measurement entry still allocated one byte before
lowering: prepare the real bodies before constructing its checked arguments.
Console's own body admits, but its real strcmp callee then rejects a loop at341.
All27 reader controls preserve these distinctions;2,048 separate-native pairs
cover NULL and actual reads. Body success is separate from full-load/closure
success. Raw: `results/v-console-regression-20261013/`.

The [fixed-prefix formatted-call report/CSVs](../../experiments/p-asm-files/formatted-prefix-20261014.md) catches a real additional character pointer in `logfc`: the format is the last fixed formal, while an earlier pointer has its own nullable/string requirements. A C char-pointer spelling supplies neither extent nor nullability. The generic exporter refuses that prefix and buffer-writing/noreturn interfaces instead of granting a contract; it retains actual device pointer types in seven new entries. Eight refusal and eight mismatch controls,8,192 host result/store comparisons and compressed `logfc-export.log.gz` retain the evidence. Existing KVM load controls and registration do not establish new Linux body admission.

The [current ownership caller check/CSV](../archive/experiments/u-imports/ownership-callers-20261014/analysis.md)
retains a concrete conditional-NULL case: returning when a filename is NULL
and a descriptor is nonnegative leaves the negative-descriptor NULL caller.
All152 source controls preserve that distinction. The nineteen-root check adds
no admission; open assembly/callback callers and stored lifetimes remain
obligations. A partial NULL exclusion must not become an incoming non-null
contract, and an empty ordinary callback caller list cannot prove one.

The [scalar storage authority follow-up/CSV](../archive/experiments/u-imports/scalar-storage-authority-20261014/analysis.md)
recovers six omitted source write spans with identical original bytecode and
gains two of three bodies/full loads. Existing bitfield masks must prove
preserved neighbors, and every scalar union alternative must exclude pointers.
A zero-fill's destination authority does not waive pointer-value/nullability
checks. Rcu_qs then exposes its maybe-NULL RCU-node argument; the store repair
provides no lifetime or field-read promotion.

## Actual tracefs entry needs its containing allocation, October15

The [RT preparation differential/CSVs](../archive/experiments/rt-component-runtime/native-entry/owner-analysis.md) selects WK-admitted original set_tracefs_inode_owner. Its exact source authority covers inode UID/GID at offsets8/12, four bytes each, but the actual native BTF parameter describes only a504-byte inode. The original also reads tracefs_inode flags at520/8. The actual entry rejects that read after151 processed instructions with the initial hold diagnostic and97 in each final version without it. Keeping the original two writes and authority does not establish the enclosing allocation, its aliases or lifetime. No oversized parameter, pointer erasure, invented source guard or verifier relaxation is added. Compiled C instead reverses two accepted unpublished timestamp descriptors on that real refusal, rejects stale inverses and preserves eight active journals; seventeen existing originals still switch and match separate-native BusyBox results. The writer receives zero publication/execution credit. Raw attempts results/rt-busybox-owner-20261015-01/ through -05/ retain preparation and actual-entry failures; complete caller/containing-object proof remains open.

The [early native-contract scope/CSV](../../experiments/v-verifier/NATIVE-CONTRACTS-BEFORE-READS-20261015.md) changes five of67 objects but gains no admissions. A real current-task BTF input reaches `task_struct.real_cred`, which remains maybe-NULL. `exit_creds` actually clears this field, so a universal nonnull annotation would reject a legitimate deletion writer. Live-reader admission needs the construction/publication/deletion and lifetime proof; earlier argument inference alone cannot replace it. The candidate is withheld and no differential runs.

The [context-argument comparison/CSV](../../experiments/v-verifier/CONTEXT-ARGUMENT-CONTRACTS-20261015.md) finds that treating every function-level BTF tag as a parameter contract suppresses existing bounded-memory requirements on synchronization entries. Keeping the source context tags while composing independent argument checks advances seven of67 nullable-cohort functions in138 paired KVM loads, with zero admissions/losses. Five previously unchecked entries reach their body; two nullable stops reach later lock/scalar failures. All69 source instruction bodies remain exact. This supplies no field lifetime, typed global producer or write authority; raw: `results/v-context-memory-contracts-20261015/`.

## Indexed writers retain checked inputs, October15

The [nominal writer comparison/CSVs](../../experiments/v-verifier/INDEXED-NOMINAL-WRITERS-20261015.md) separates an input requirement from body validity. Matching native pointer-bearing record writers can require checked nominal arguments even when indexing, pointer-producing calls or a pointer return prevents closed read inference. The final126 paired loads advance7/admit0/lose0, retaining four admissions and identical source write-authority tables. Bounds, writable destinations and stored-pointer type/lifetime still reject; two private-map callers stop earlier and receive no progress credit. No return contract or field permission is invented.

The [October15 U source-storage write rule](../archive/experiments/u-imports/scheduler-source-storage-writes-20261015/analysis.md) recovers CPU-instance coordinates before helper lowering and ordinary globals before/after their field-at-zero representation is exposed. Native allocated VAR identity, complete source layout and immutable offset storage justify write coordinates; they do not justify a runtime CPU index, a loaded pointer capability or an initializer/non-null fact. Restricting the new recovery to the pre-load write-declaration path retains byte-identical scalar/pointer/nullability facts for38 inputs. Four authority failures admit with the exact same BPF objects; the unbounded index and stored-value/return failures remain. Source timing/representation must not decide whether an actual source write is described.
The same fixture initially used its unmodified ELF after the encoder updated only detached BTF; two intended positives correctly stayed absent. Its failed table and corrected detached-BTF controls remain in raw. The actual metadata consumer must receive the encoded representation being tested.

The [linked scheduler typed-storage continuation/CSVs](../experiments/proto/archive/native-abi/sched-typed-set-binding/README.md) clears the private-map runqueue caller by retaining actual Linux allocations and current-CPU typed producers. Three KVM loads of identical3476-slot bytecode expose two independent metadata losses: source writer rows omitted after physical ABI lowering, then a native VAR typedef stripped from its writer declaration. Retaining both advances the refused prefix to113 selected/14 support independent checks. The next set_sched_topology pointer store still rejects its untrusted/expired value; destination identity and write authority supply no stored-value lifetime. Zero whole-object admissions or publication. Raw: results/proto-sched-typed-set-binding-20261015-01/.

The [WK typed-image scheduler cut/CSVs](../history/wk-runs/wk-sched-compiler-refresh-20261015T113914Z/completion.md) checks all827 originals and retains503 exact KVM receipts:548 compiled/190 own-admitted/70 closed. Its27 non-trace gains coexist with12 lost own admissions and22 lost closures. Six own losses stop in linked real-storage preparation, including the separately RT-executed `__accumulate_pelt_segments`; two lose field authority, two fail modified per-CPU pointers, one fails a cpumask offset and one fails stored-value lifetime. The12 compilation losses are a different named set. All190 admitted and12 failed final typed inputs are retained and hash-read. Moving to real Linux globals does not preserve old private-storage admissions automatically; compare each phase and exact input. Compiler and image both change, so the pair assigns repair classes/lanes without unique causal-commit attribution. Older-image RT execution remains a separate observation. Raw: results/wk-sched-compiler-refresh-20261015T113914Z/sched/.

The [generated caller storage repair/CSV](../archive/experiments/u-imports/program-storage-20261015/analysis.md) separates newly allocated diagnostic input maps from original Linux objects during linked-source publication. All17 scheduler preparation failures advance; five bodies recover admission and five admitted controls remain. An initialized local compiler allocation with no original or retained source variable metadata keeps its ordinary map role. A marker on a source-backed object still fails the actual guard; no pointee/trust/nullability/lifetime fact follows. Twelve later pointer/index/ABI failures remain. Frozen tools and identical diagnostic ELF bytes isolate the metadata repair; no replacement execution is claimed.


## Escaping record views still have scalar observations, October15

The [scheduler trace scalar class/CSVs](../../experiments/v-verifier/ESCAPING-RECORD-SCALARS-20261015.md) lowers39 fixed scalar reads across18 original members, advancing13/admitting0/losing0 in the paired scope. A loaded header pointer also reaches native formatting, so its complete use graph is not read-only. Keep that pointer and every source store/call; only scalar reads beyond its nominal extent use the existing checked untrusted reader. Pointer-valued loads remain typed and still reject at four later or unchanged bounds sites. Native formatting then exposes real write/pointer obligations; do not call those bodies admitted. Added checks/slots are16/401 summed over separate objects, not a measured runtime price. The4,096-case actual-task differential includes a real helper escape; a local volatile pointer store was not discriminating because the existing representation-storage rule already accepted it. Both variants and exact KVM/hash evidence are retained under results/v-trace-record-views-20261015/.

The [bound scheduler object-consumer check/CSVs](../archive/experiments/u-imports/bound-object-consumers-20261015/analysis.md) distinguishes real permanent object addresses from ten loaded-pointer lifetime failures. Reusing the checked native-member forwarder clears all five direct global/CPU address stops; balance_push_set and one governor initstub admit, three roots reach pointer-return checks, and three paired admissions remain. Native calls keep their prototype and exact synchronization annotations/formal names. NULL and byte-map bridge inputs still reject. The five advances do not establish loaded-field trust or real-entry execution; nine two-slot helpers add code and their per-call price remains unmeasured.

The [argument-field publication comparison/CSVs](../archive/experiments/u-imports/argument-field-publication-20261015/analysis.md) distinguishes an incoming stored pointer from its destination: the source runqueue value stored into another record formal still needs a checked nominal value contract. Exact native/source prototype and constant field matching add that call requirement without granting destination authority or stored-value lifetime. All10 scheduler fixed-memory members and eight earlier-stop regressions are checked together; dl_server_init advances from its caller to a scalar callback-address store, with zero admissions/losses and identical instructions/write tables. NULL passing its nullable contract does not imply the independently checked body admits. A byte-buffer caller and an untrusted forwarder both reject; retain those distinctions when a test assertion expects too much.

The [flexible native-storage check/CSVs](../archive/experiments/u-imports/flexible-kernel-storage-20261015/analysis.md) separates a C record size from its static flexible-array allocation. Exact ELF/BTF coordinates and a unique full nominal root can prove the larger tail without resizing the record or guessing nested identities. Keep the actual allocation bound in the compiler: the ordinary BTF flexible-array walk does not retain it. Direct constant accesses must fit; unknown offsets remain refused pending checked lowering, including prefix-only extern declarations. Six host cases and seven KVM loads move __schedule to indirect-call checking with no admission/loss or added body instructions. Metadata views/coordinate rebasing and string-table changes must be reported separately from preserved nominal type graphs.

The [default flexible-allocation continuation/CSVs](../archive/experiments/u-imports/fresh-flexible-storage-20261015/analysis.md) fixes the same extent rule in fresh native image preparation, not only retained projection. Reusing the libbpf-only check keeps the actual C record/VAR linkage and larger DATASEC extent, with alias/extern and unsupported-tail refusals. Eleven scoped roots remove one storage error while an unused per-CPU declaration still masks phase progress; report the removed instance separately from zero phase/new-admission gain. Both old rwlock interface controls now admit in both arms, so those observations confirm an existing repair rather than establish a new-rule gain. The later upstream Kbuild `resolve_btfids` storage normalizer must retain the same distinction: pahole describes the nominal C record, while ELF includes its initialized flexible tail. Matching the two sizes literally drops real `init_mm` and `init_struct_pid` VARs before the compiler can apply its existing rule. Keep the nominal type, use the exact distinct ELF object extent, and grow the DATASEC bound to the actual section size when needed. A final zero-bound array needs complete fixed-stride elements; aliases and invalid strides still reject. The compiler carries the same allocation bound through finite PHI/select joins by retaining a displacement interval from that single object. Every possible access must fit; mixed origins, unknown offsets, cycles and partial-object escapes remain refused. This proof changes no source operations. See [P producer configuration](../../experiments/p-compiler/c5/flexible-native-config.json).

The [October15 completed BusyBox delta/CSVs](../history/wk-runs/wk-busybox-open-scope-20261015T215234Z-result/completion.md) loses only clear_inode own admission at the fixed-memory/typed-write-authority check, instruction36. Its SHA-checked previous formal has required.memory.extent504; the current formal omits that attribute and retains a BTF pointee. Image-local numeric type IDs do not establish changed nominal layouts, and an opaque extent is not a substitute for typed field-write authority, owner or source lifetime. Retain both actual inputs for V/U; do not recover a count by copying the older admitted contract onto a different image. Six disassemblies and current/previous declarations remain compressed under the linked completion readback, with no compiler/KVM replay.

The [completed scheduler refresh/49-regression handoff](../history/wk-runs/wk-sched-compiler-refresh-20261015T225224Z/regression-owner-handoff.md) exposes46 earlier generated-caller refusals for fixed-memory erasure of typed write authority, including seven of eight lost own admissions. All49 current typed inputs and16 actual old/current lost-admission interfaces are retained. A restored opaque entry span cannot replace nominal field-write and stored-value/lifetime obligations. Compiler and image both change, so current cause routing to U/V is not unique commit attribution; the one scalar-body loss remains separate.

RT’s [composed-cohort refusal and PX2 lock-cost readback](../history/wk-runs/wk-runtime-progress-20261015/frontier-readback.md) independently reaches `_raw_spin_unlock` fixed-memory typed-write rejection at1098 processed instructions after four earlier unavailable-instruction loads. No enlarged cohort activates. Three newly timed old-RT lock bodies likewise fail before their body check in the new WK compiler/image pair; their old-image timings do not repair current typed writer transport.

The [October16 record-input comparison/CSVs](../archive/experiments/u-imports/record-inputs-20261016/analysis.md) catches stale native argument positions after register packing: an unchanged count of opaque pointer registers does not preserve the original C prototype. The type pass and write-table tool must both use the revised physical source formals or refuse; otherwise an actual cpumask output can acquire task_struct write coordinates. Paired controls reproduce and remove the wrong type/write descriptions. Final eleven write sets remain equal, the missing-permission negative rejects, and two original body checks advance without any newly loadable complete object. Unrelated pointer producers and pointer returns also cannot suppress an otherwise closed argument-use proof; all call, NULL, lifetime and stored-value checks remain.

The [October16 source-static storage comparison/CSVs](../archive/experiments/u-imports/source-static-storage-20261016/analysis.md) recovers one renamed file-static read in the complete scheduler audit, reducing seven live unbound allocations to six without losing a binding. Numeric compiler suffixes are not declaration identities: require matching source-file checksum, C name and line, file scope in both debug descriptions, one real persistent unaliased native allocation, and all existing physical type/extent checks. A function-static declaration whose native lexical scope was lost then remained refused. That initial identity path was restricted to non-escaping reads; it supplied neither write authority nor loaded-pointer lifetime. The two retained WK regression logs still expose untrusted rq.rd consumers after the checked CPU-instance producer, so a NULL check alone cannot restore the prior trusted/writable state.

The completed W4 storage failures include function-local static arrays. The
original declaration-based name lookup accepts file statics only. Extending it with the
enclosing function's checksum, line and source name works for ordinary and
nested C statics, but the prepared kernel exposes another case: LLVM emits
`arithmetic_requirements.semantics` under an unnamed `DW_TAG_subprogram` after
fully inlining its enclosing function. The actual allocation and the variable's
own source declaration survive. Do not infer a function identity from its
compiler-generated symbol spelling or select another same-shaped allocation.

The default native preparation pass retains each surviving named local C
allocation's final linkage name in its ordinary debug declaration. The source
IR and native DWARF then carry the same explicit identity. The binder checks
the source checksum, declaration line and C name. A function static also
uses that linkage or an available enclosing-function declaration. Every case
still requires one exact native allocation with matching layout and lifetime. Only requested source
declarations enter its location cache; automatic variables do not populate a
whole-kernel cache. Header instances with an optimized-out competing allocation
remain ambiguous. Constant merging also leaves real C objects under private
LLVM labels that disappear from ELF. Keep internal linkage for a constant
pool carrying a named local C declaration; anonymous literals remain private.
The native BTF encoder must select file statics by the same exact DWARF
address, section and extent rule as function statics. Publishing their lexical
C names instead loses renamed allocations during storage finalization, even
when the ELF symbol and source identity already match. Source declaration,
allocation overlap, type and lifetime checks still apply. Host tests compare
native text and constant bytes unchanged and require the actual ELF name in
BTF. Focused compilation and KVM outcomes, including the initial unnamed-scope
and missing-VAR refusals, are retained in
[P's lane CSV](../../experiments/p-compiler/results.csv).

The [October18 complete source-static class comparison/CSVs](../archive/experiments/u-imports/source-static-uses-20261018/analysis.md) separates declaration identity from address uses: calls, stores and publication do not change which original native allocation a declaration denotes. Retain the same unique source/native identity and full physical layout checks, then check every actual access and stored value normally. A header static can have one allocated native instance and another optimized-out declaration; dropping the latter falsely makes the first unique. Retain all undecodable or unlocated matching declarations as unresolved. The native host counterexample returns 1 and 2; the old lookup selects the wrong instance, while the corrected strict lookup refuses without emitting an object. The incorrect BPF is never executed. Eighteen paired controls pass. The complete 780-root class plus 52 controls resolves 473 live refusals in 469 roots and advances 462, but later native bindings and verifier checks leave admissions at 41 in both arms. No field read hint, pointer capability, writer authority or verifier limit follows from storage identity.

The [October16 encoded-native storage comparison/CSVs](../archive/experiments/u-imports/encoded-native-storage-20261016/analysis.md) distinguishes physical integer bytes from their logical debug value. A one-byte native allocation with an int declaration can encode the value as1−byte; matching its width alone would silently reverse source meaning. Describe only an exact persistent unaliased cell through the existing physical type vocabulary, and retain an uncomposed value contract until source decoding and writes are proved. The original identity predicate remains strict. All38 eligible native descriptions include both scheduler candidates, but the complete831-body early-source audit retains284 storage refusals and no new admission. Actual BTF finalization preserves the five representative contracts and refusal; host metadata ELFs with re-added BTF sections are not boot images.

The [October16 encoded-value compiler follow-up/CSVs](../archive/experiments/u-imports/encoded-values-20261016/analysis.md) composes five retained two-state encodings with full-width reads, explicit invalid-bit exits and canonical full-width stores. The load-time write consumer repeats source/native representation checks and checks every current store; a retained debug witness alone grants nothing. Ten stores yield six destination declarations, while ordinary writer facts stay absent and six invalid consumer cases refuse. Both real scheduler candidates have already lost their logical expression and C type in canonical IR, so the complete831-body comparison preserves406 bindings and284 early-source refusals. Native BTF presence also does not establish ORC support: the actual host metadata image refuses stock exception insertion, and the positive format-marker fixture establishes no runtime unwinder. The eight latest WK storage regressions are function-static allocation/table identity failures; a nullable field check still supplies no destination authority or loaded-pointer lifetime.

The [October16 fresh native-storage comparison/CSVs](../archive/experiments/u-imports/fresh-local-storage-20261016/analysis.md) finds that an existing exact DWARF/type/allocation encoder cannot recover omitted statics when the default fresh image path never calls it. Completion must consume the newly detached BTF and finish before resolving numeric IDs; retained-image mode keeps its separate unchanged-ID path. Six representative objects bind and four missing scalar/array write declarations recover while an earlier record declaration remains. The full24-root scheduler storage class and co-owned bodies gain51 typed globals with no binding loss; five regression allocations bind, two complete record matches still refuse. Fresh type renumbering is not an ABI change, and a previous retained image with stale section coordinates is not the fresh-emitter comparison. No verifier admission or runtime execution follows from these host metadata checks.

The [October16 anonymous native-storage comparison/CSVs](../archive/experiments/u-imports/anonymous-native-storage-20261016/analysis.md) finds anonymous DWARF records through named native field edges, including nested type definitions placed beside members. Compare those exact edges and every member; type definitions consume no member slot. Carry the named-record context through recursion and its cache key, while keeping anonymous roots and ambiguous named interfaces refused. Both remaining scheduler static allocations bind, but the complete91-root BusyBox check gains only the same co-owned scheduler bindings, with zero direct BusyBox-root progress. Host type recovery and unchanged write declarations establish neither verifier admission nor pointer lifetime/write authority. Retained ambiguity controls and fresh deduplication controls must be separated: normal fresh finalization can merge deliberately duplicate fixture IDs.

The [October16 native union-storage comparison/CSVs](../archive/experiments/u-imports/native-union-storage-20261016/analysis.md) separates a union's represented prefix from its byte tail. Match an actual native alternative and the full allocation extent, then check the tail against every alternative; a pointer overlapping that interval still refuses, including later array elements. The whole-object scalar test remains separate, so this representation rule supplies no argument erasure, stored-value trust or field permission. All91 original BusyBox storage failures reproduce before the change;40 allocation instances disappear across24 roots,21 pass storage, and all769 destination declarations remain. Host compiler-stage progress is not verifier admission. The existing writer suite's escape assertion fails in both arms with57 equal emitted contracts; retain that failure without claiming its unexecuted assertions pass.

The [October16 native enum-storage comparison/CSVs](../archive/experiments/u-imports/native-enum-storage-20261016/analysis.md) compares enum width, signedness and every enumerator instead of recovering an integer from object size. A matched enum graph supplies a storage description only; contracts, pointer annotations, allocation identity and field authority remain separate obligations. Nine representative objects recover and three real native local descriptions are added, but neither the827-function scheduler cut nor the complete91-root BusyBox class advances. Retained native IDs stay fixed, while appended metadata IDs can shift; compare the complete target type graph before calling a binding or write declaration lost. Here all770 write declarations remain equivalent, with one appended type-number projection and no new permission.

The [October16 stored-pointer-array comparison/CSVs](../archive/experiments/u-imports/stored-pointer-arrays-20261016/analysis.md) checks the complete array storage and its pointer qualifiers while preserving named pointee identity. An unused pointed-to record is not embedded in the array. Keep complete checks for direct pointer arguments and anonymous array targets; include the outer-object mode in the recursive comparison key. The actual pointer-use walk still rejects incompatible dereferences/writes and grants no new writer fact. This removes12 of14 source-layout failures across all91 BusyBox storage roots, without newly clearing a root with other failures; the827-function scheduler cut gains one real-global binding. All769 class and3775 core write declarations remain equal. Forty object-argument controls per arm pass; the separate writer suite retains its earlier escape failure with57 identical emitted contracts. These are host compiler-stage results, not KVM admission or runtime cost.

The [October16 retained native-storage completion/CSVs](../archive/experiments/u-imports/retained-native-storage-20261016/analysis.md) applies omitted-variable recovery on the default retained-image path as well as fresh preparation. Consume allocation/DWARF evidence from the actual new machine ELF and retained vocabulary from detached BTF, keep original IDs, and reject missing/resized/ambiguous existing allocations before publication. Metadata omissions and uncomposed contracts are distinct causes:24 missing-VAR instances disappear across18 of91 roots, but five advance to explicit contracts and only three newly pass storage. Preserve all old write declarations and compare their full type/multiplicity; a function/offset/width key alone can alias different destination types. Do not read a compiler output while its producer is rewriting it: an observed empty-module diagnostic was excluded and rerun after publication. These host checks add no admission, real-entry or cost credit.

The [October16 native pointer-tag comparison/CSVs](../archive/experiments/u-imports/tagged-native-storage-20261016/analysis.md) matches Clang pointer annotation children against the complete ordered native BTF tag chain, including void pointers and multiple tags. Missing/extra/changed/reordered tags and uncomposed declaration contracts keep their refusals; retaining a type description grants no trust, non-null fact or write authority. Seven PoC shapes and one actual native VAR recover, but all113 BusyBox roots and827 scheduler bodies retain their storage outcomes: report advanced0/admitted0 observed/lost0 rather than turning an earlier type-comparison stop into a function gain. Existing963 class and3,778 core write declarations remain equivalent after15 complete appended-type projections. A declared pointer target is the next separate type obligation, and scalar-tail argument transport can still reject after globals bind.

The [October16 declared native-target comparison/CSVs](../archive/experiments/u-imports/declared-native-storage-20261016/analysis.md) distinguishes a pointer target declaration from an embedded object. Require an explicit sizeless/fieldless C declaration with one native name/kind; preserve qualifiers, type/field contracts, duplicate-name refusals and full checks for complete definitions. Include pointer-target context in the recursive comparison key so a declaration match cannot prove an incoming layout. Seven PoC shapes and six real native mutex descriptions recover; the827-body source cut removes two storage errors while all113 BusyBox root outcomes stay unchanged. One scheduler root still has an earlier native ABI stop, so two storage-object advances are not two new compilations. All963/3,778 write declarations remain equivalent; metadata does not add write authority or admission.

The [October 16 stored function-prototype comparison/CSVs](../archive/experiments/u-imports/function-native-storage-20261016/analysis.md) matches complete return and ordered parameter types, pointer qualifiers/tags and variadic shape for stored C callbacks. Non-default calling conventions, unprototyped functions and uncomposed prototype/parameter contracts remain refused. Seven representative objects and 19 native ELF descriptions recover, including two prototype-capture objects; this grants no indirect-call authority. The 827-body scheduler cut and complete 113-root BusyBox group retain their storage outcomes. The next init_mm mismatch is an unsized array, with allocation extent still separate. Preserve complete write type graphs and distinguish a type-comparison advance from compilation, verifier admission or execution.


The [checked scheduler CPU-offset prototype/CSVs](../experiments/proto/archive/typed-memory/sched-cpu-offset-checks/analysis.md)
separates bounded indices from pointer capabilities: constant table selection
leaves the loaded CPU offset unrestricted, while standard helper153 produces
an actual nullable, read-only per-CPU object pointer. A CPU bound and NULL
check admit update_rq_clock, but two deadline bodies next require trusted
pointers. The writer compiler derives two additional source rows; neither is
installed, and a field row would not make the helper result writable. Retain
the original writes and the helper restriction. The source section-root IR
type is an empty placeholder; its existing byte-extent description selects
the real BTF global, while the helper checks the actual template capability.
No layout name or extent check supplies trust, lifetime or write authority.

The [October16 original-pointer-path comparison/CSVs](../archive/experiments/u-imports/pointer-write-paths-20261016/analysis.md)
withdraws an address-equality substitution: equal bits do not prove LLVM
allocation provenance. Retain actual source operands on separate paths instead.
Two of21 scheduler writers advance to a later store, with0 admissions/losses;
source field authority stays exact and nullable writer reports stay conservative.
A stale prototype table caused six false earlier stops; compare the actual
per-load table bytes, exclude those receipts and rerun the corrected pairs.
Kernel same-instruction pointer refusals compare register state/modifier kinds,
so differing record names alone do not identify that cause.
The [WK independent readback/CSVs](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/pointer-paths-readback.md)
checks52 actual ELF and permission-table byte hashes,46 accepted named logs and
the6 excluded wrong-table receipts;corrected3 before/3 after pairs replace those
receipts. The29 withdrawn exploratory probes remain outside the46 final
comparisons. Cause equality hides the two PC53→69 advances;retaining each failed
source store prevents treating those later same-class stops as no movement.
Both are among the prior6 advancing originals,not two more distinct functions.

The [October16 private pointer-spill comparison/CSVs](../archive/experiments/u-imports/private-pointer-spills-20261016/analysis.md) distinguishes an address saved in a closed local native-call frame from a reference published into kernel storage. Complete source/native layouts and the existing use walk still precede the typed interface; IR reloads and external frame escapes remain unresolved. Keeping the original untrusted pointer description advances one consumer and three core caller graphs without changing instructions or authority tables. It does not establish the lifetime required by the later `_task_rq_lock` call, or make a NULL native argument non-null. Caller-root admission remains separate from the real callee's rejection. All26 selected units are compared, but25 unchanged ELF/table pairs are not25 fresh named-body KVM verdicts.

The [October17 compiled interior-argument comparison/CSVs](../archive/experiments/u-imports/interior-object-contracts-20261017/analysis.md) distinguishes a complete incoming object from unused definitions behind its stored pointers. Compose an already checked consumer offset with the actual source GEP, and carry the resulting requirement to every caller; this supplies no loaded-field lifetime or new annotation. All55 selected scheduler roots are screened, but13 changed contracts are not13 admissions. Paired KVM recovers dequeue_task_fair and advances eight original caller graphs, with zero losses/new links. Five wrappers keep their own admissions while their real intermediary advances to a later lifetime rejection. A synthetic-entry instruction shift before the same update_curr_dl call is zero progress. All actual per-load authority tables match, and the32 logical loads retain32 receipts across three real boots.

The [October17 retained fixed-memory comparison/CSVs](../archive/experiments/u-imports/required-memory-inlining-20261017/analysis.md) composes checked input requirements before exposing original callee operations. Inlining first removed the only consumer supplying two inferred input descriptions and moved checked bodies back to entry refusals; the phase-order correction restores both. A changed destination table is not automatically new authority: every added row must identify its original source write and exact native containing-object coordinates. All old rows remain here;56 added field/scalar rows have witnesses. The complete29-root class advances10/admitted1/lost0 in68 final logical loads/70 actual receipts, retaining all seven baseline admissions; a new own-body verdict does not add a link when RT already links that function through a different graph.

The [October17 loaded-storage comparison/CSVs](../archive/experiments/u-imports/loaded-storage-calls-20261017/analysis.md) distinguishes a retained pointee description from verifier authority: it can choose ordinary source inlining but proves no pointer identity, NULL state or lifetime. Complete C pointee size supplies the default memory-interface case only when no extent was supplied; a host counterexample caught the first candidate overriding an explicit zero extent. Preserve explicit argument/type/function contracts, including context and user qualifiers. All68 table comparisons retain old rows and witness nine original additions. The29-root KVM class advances2/admitted0/lost0; __schedule then reaches Linux's literal NULL logging argument, which cannot justify non-null inference. The2,048 separate-native private-frame comparisons establish the fixture behavior, not scheduler lifetime or execution.

The [WK CPU-rule operand readback](../history/wk-runs/wk-cpu-offset-rule-20261017T041505Z/store-contexts/analysis.md) joins17 actual rejected stores without a new load. The nine non-BTF values are seven function tokens,one scalar callback formal andone bounded-memory argument;all seven non-writable destinations are untrusted andstore scalar/immediate values. The pointer-store diagnostic prefix is not a value-kind classification. Callback C ABI/lifetime,nominal data publication,anddestination trust remain distinct obligations;write-set metadata grants none ofthem. The missing-authority case separately retains a16-byte aggregate-copy intrinsic in the preceding source unit. This readback supplies no admission/link credit.

The [October17 memory-contract repair/CSV](../archive/experiments/u-imports/memory-contract-inlining-20261017/analysis.md)
found that selecting ordinary inlining for a typed actual could erase an
explicit non-null obligation, including one on a different formal. Check the
whole retained interface. Only source proofs or actual checked failure edges
can discharge it; inferred object roles may themselves disappear when their
bodies are later inlined. A cloned failure edge must also invalidate obsolete
caller effect promises. The final34-root KVM pair retains all8 admissions and
advances5; a direct invalid caller now rejects unless an explicit matching-image
failure edge is present. No stronger field read or lifetime is inferred. The [October20 pointer-contract repair/CSV](../experiments/p-asm-files/pointer-contracts-20261020/analysis.md) finds the same loss in caller-state linkage and stack-result inlining. Retain formal descriptions from debug intrinsics/records before inspecting contracts, then discharge the exact non-null obligation at every direct call selected by function-wide inlining. Other explicit function, type and return contracts keep their global boundary. The invalid-call fixture now refuses; the valid fixture matches257 native results on existing L1, with canonical admission checked separately. Image coverage remains pending.

The [generated field-hint batch/CSVs](../archive/experiments/u-imports/generated-field-hints-20261017/analysis.md)
keeps source-writer inference, Linux qualifiers and image proposals distinct.
A closed source census is not a checked writer or phase contract. Metadata
records keep read promotion disabled until those obligations are discharged.
A qualifier two pointer indirections away must not become a property of the
outer field; harvesting stops at that boundary. Existing exact source write
sets remain independent of the proposed field invariant.

The [nested memory-call comparison/CSVs](../archive/experiments/u-imports/nested-memory-calls-20261017/analysis.md)
shows that one ordinary inlining round can leave an eligible helper hidden
behind another helper. Close newly exposed calls after input composition,
checking explicit contracts and source writes at every round; do not repeat
the early phase that would erase the native consumer evidence. Repeated
final passes must be stable. A resulting scalar-store rejection through an
untrusted destination is still a real lifetime/authority obligation.
Separately, a refusal at the diagnostic entry's call to an original root
does not check that root's body; inlining the root into that driver supplies
no independently checked original-entry contract.

The [normal-return control batch/CSVs](../archive/experiments/u-imports/field-return-control-20261017/analysis.md)
shows a further constructor trap: an opaque assembly transfer can bypass a
later store, so killing a memory fact and then recovering that store does not
prove a value at every return. A native KVM control returns before that store
on all1,024 calls. Check retained definitions and the complete machine-control
obligation before enumerating source returns. A decoded store is insufficient
for control closure: it can overwrite a return slot through a derived stack
address without defining RSP. The final conservative proof refuses that case;
no stack-corrupting control executes. This changes source evidence, not typed
store semantics or lifetime/publication obligations.

The [symbolic field-effect comparison/CSVs](../archive/experiments/u-imports/symbolic-field-effects-20261017/analysis.md)
distinguishes unresolved data operands from unknown machine effects. A complete
read-only opcode proof can discharge the former while concrete KOperation
binding still refuses the address. Do not weaken the concrete encoder or drop
layout/section/explicit-relocation directives to obtain that proof. Restored
wait-entry self-links remain sequential values, not initialized/lifetime or
all-writer read contracts. The current-task record still exposes unresolved
values and remains nullable despite fewer false assembly-writer obligations.

The [pointer-word writer comparison/CSVs](../archive/experiments/u-imports/pointer-word-evidence-20261017/analysis.md)
distinguishes an unchanged pointer representation from an invented integer
address. Width and all SSA alternatives must be checked, including unseeded
cycles and freeze of poison; source origin and a NULL proof remain independent.
Recovering `__switch_to`'s pointer operand does not prove that `current_task`
is initialized or stable. An older GS-base exclusion control still fails in
both arms with five identical output tables; retain that open destination
obligation rather than relabeling the suite a pass.

The [CPU writer-root repair/CSVs](../archive/experiments/u-imports/cpu-writer-roots-20261017/analysis.md)
fixes that GS-base regression without changing its expectations: the source
decoder retained the segment but writer inference had treated its operand as
an ordinary object address. Require template evidence at the source write.
Retain existing Linux per-CPU qualifiers on loaded fields/formals as type
obligations; a declaration-only restriction would lose183 valid permission
rows in three VM-stat bodies. The final rule preserves all permissions and
field values, passes the original21 controls, and still requires actual
selection/NULL/bounds/lifetime checks. Neither a qualifier nor a writable span
closes initialization, unknown writers or publication.

## Real compiled dependency versus caller lifetime,October17

The [WK capability closure attempt/CSVs](../../experiments/wk-whole-kernel/callee-closure/analysis.md) compiles the actual81-instruction`cap_capable`body and includes it as a global after the real`__sched_setscheduler`. Six scheduler load logs still admit their roots,but the call now refuses`modeled lifetime cannot be erased at global call`:the incoming credential is RCU scoped,and the independent global contract cannot erase that fact. PCs121/111 and processed137/128 are unchanged from the preceding native-call stop;the cause change is not instruction progress. The separate capability root refuses its native trace helper atPC73/76 processed on the user_namespace argument contract. Two KVM boots,4 emitted roots,3 own admissions and0 complete objects/closures/links demonstrate that supplying the real body alone does not supply the required lifetime or native pointee contract. Every limit remains1,000,000. Raw:`results/wk-callee-closure-20261017T162604Z/`.

The [retained-consumer batch/CSVs](../archive/experiments/u-imports/field-readers-20261018/analysis.md)
separates an inferred object role from an explicit source requirement after
contract composition. A trusted non-nullable result may still encode an
original explicit non-NULL annotation; do not mark the combined interface as
entirely inferred and erase that requirement by inlining. The mixed-contract
control catches this unpublished variant. Real consumer bodies expose their
ordinary checks without promoting loaded fields. An earlier offset stop in
`__migrate_task` leaves its old native trust obligation unvisited; it is not
a cleared failure merely because its first message changes.


The [October18 whole native-binding tail/CSVs](../experiments/p-asm-files/binding-tail-20261018/analysis.md) repeats the distinction between a complete prototype and caller provenance. In the native verifier, get_kfunc_ptr_arg_type selects nominal matching for actual PTR_TO_BTF_ID registers; stack/bounded-memory registers still require the scalar-memory alternative. A complete record name cannot convert the latter into a live kernel object, and UNKNOWN void pointees cannot be repaired as forward declarations. The full class replay keeps these later typing, lifetime and authority stops visible after binding recovery;no provenance cast or weakened contract is introduced. See its actual receipt and later-stop tables;this source inspection is not acceptance of the mixed-context PoC.

The October 18 [complete ownership comparison](../archive/experiments/u-imports/ownership-class-20261018/analysis.md) finds a contract-ordering trap: nominal read descriptions expose a stronger native-consumer requirement only on the next inference round. A callback then receives that stronger requirement while its original caller retains the weaker one. Settle the source argument analyses before capture; every BPF caller still checks the resulting requirement. The 928-function comparison advances/admit/links one perf body with no losses; all authority and replacement-body code bytes remain unchanged. This repairs an argument interface, with zero field read promotions and no proof of complete loop failure semantics.

The [October18 bounded-record observations/CSVs](../archive/experiments/u-imports/scalar-observations-20261018/analysis.md) show that a native type name does not recover pointer capability from a bounded-memory formal: thread_group_cputime loads signal as scalar bits. Select independent scalar observations through the existing checked untrusted reader while preserving every writer and native consumer. The full173-root class advances4/admitted0/lost0;8 additional IR NULL checks and helper-call costs are reported, not treated as zero overhead. A register rename at the same offset and an earlier exposed pointer read are not advances. No read-only observation closes field writers, publication, trust or lifetime, so field hints and both acceptance PoCs remain unaccepted.

The [October18 pointer-observation comparison/CSVs](../archive/experiments/u-imports/pointer-observations-20261018/analysis.md) extends bounded-memory reads to unannotated pointer representations without recovering a pointer capability. The independently checked reader returns bits; every native consumer, source qualifier and writer retains its original obligation. The complete250-root class advances23/admitted0/lost0 while all25 prior admissions and200 write tables retain. Eight later pointer reads remain scalar failures, so removing15 first-stop instances is not23 admissions. Forty-one additional final reader calls and24 NULL checks carry unmeasured per-call cost. Private-record equality controls prove neither original Linux lifetime nor field publication; hints remain zero.

The [complete scalar-allocation comparison/CSVs](../archive/experiments/u-imports/global-spans-20261018/analysis.md) extends bounds from one word to the actual complete native VAR. A nominal pointee still supplies no allocation. Known-bit choices alone can introduce impossible record offsets that a later write census mistakes for extra field authority. Retain the source integer range and stride when nonwrapping arithmetic proves them;the final302-root class admits11/links10 with all283 write tables unchanged. Preserve atomic instructions and source qualifiers;no read hint or lifetime follows from an allocation bound. Multi-index relations can remain unresolved and keep a real verifier refusal.

The [October19 checked-address writer replay/CSVs](../experiments/v-verifier/ENTRY-SPAN-READBACK-20261019/analysis.md) finds that retaining a NULL-guard dependency with empty tied-register asm hid the original pointer from source field analysis. Follow only that exact pointer identity and preserve the original destination, displacement and unresolved-writer status; it grants no pointer, lifetime or read fact. Same-header KVM checks on32 roots advance2/admit1/lose0 with28 identical program ELFs;the recovered RCU body runs139 times,while the linked-name union gains0. Clang C asm adds default flag clobbers,so the compiler control explicitly constructs the pass's exact LLVM constraints instead of treating general asm as an identity.

The October26 [source-written type scan/CSV](../archive/experiments/u-imports/written-types-20261026/analysis.md) catches a type-level authority counterpart: an enclosing-object write at offset 200 is reached through a 32-byte `vfsmount` view. A leading pointer type does not identify that write’s owner. The generic optional collector now leaves fixed spans outside the leading object unresolved, while retaining source-described dynamic record indices. All 20,965 functions retain byte-identical default declarations; 12 source controls pass. This is input collection for option F, with no granted permissions or new verifier admission; destination bounds and stored-value checks remain independent.

The [type-level authority continuation/CSVs](../archive/experiments/u-imports/type-authority-20261026/analysis.md) consumes that independently recovered type set before loading, rather than reconstructing it from successful exact declarations. Actual source controls can therefore grant a requested field after an indexed original write whose exact span was unknown. The differential checker still refuses the changed field effect. Eight KVM load verdicts separately admit a scalar and correctly typed pointer with F authority while refusing a forged pointer, a partial pointer and unrelated function/type grants. None is executed. All 3,111,102 saved permissions remain, but neither exposed whole-image request gains a row; the candidate is not integrated by default pending whole-image gain. The first guest lacks CONFIG_EBPFOS and refuses metadata with EOPNOTSUPP before verification; use the existing component-capable image and retain the failed setup. Authority, stored-value safety, source effects and actual admission remain separate.

The [U contained-type continuation](../archive/experiments/u-imports/scope-embeddings-20261026/analysis.md) projects two measured per-CPU-layout destinations into the same functions' original source-written BTF records. Both F loads still reject: an unbounded per-CPU offset and a merged two-byte access crossing the end of a one-byte member. Containment supplies write permission only; it cannot repair either destination or access-width proof. The final candidate keeps only the two measured grants, retiring an unused 2,642-row full-width diagnostic table while retaining that guest and its refusals. No F admission or source-body execution follows.

The [U helper/selector continuation](../archive/experiments/u-imports/helper-closure-20261026/analysis.md) traces the hrtimer two-byte failure back to separate source IR stores whose widths were merged by code generation. All exact one-byte permissions already exist. The optional selector-root adapter reuses the existing scalar-width rule and admits one fresh paired input without any F grant; F alone still fails the member bound, and the CPU-offset negative control still rejects. Eleven source functions are affected, three had compiled, and eight stop earlier. The fresh control differs from saved WK instructions; the result supplies no whole-image gain or default integration.

The [matched WK continuation/CSVs](../archive/experiments/u-imports/matched-inputs-20261026/analysis.md) resolves the preceding fresh-input limitation: linking the complete source closure places the test entry before lowering, while the independent-unit diagnostic placed it afterward. Replaying the actual closure and placement yields four byte-identical saved control objects. The optional width adapter then admits the hrtimer root with its original permissions; F alone still fails the member bound and the offset controls still reject. The three compiled class members are all included; eight earlier compiler stops are not rerun. Three changed lowered-IR effects comparisons remain unresolved, so neither the matched admission nor write authority grants a changed-native-source publication allowance. Whole-image acceptance and default integration remain pending.

The [U wave10 authority comparison/CSVs](../archive/experiments/u-imports/wave10-20261026/analysis.md) adds one source-justified F permission for acpi_resource_to_address64, type 27017 byte 52. All 3,110,433 original declarations and the two earlier grants survive. Four loads of the identical saved WK ELF repeat the authority refusal twice with original permissions, then twice reach a separate one-byte pointer-member refusal with F. The 60-byte source-written type justifies permission, not a partial access to resource_source.string_ptr. The generic diagnostic reader now names pointer-member accesses separately from field authority; it also recovers one previously unclassified B case without changing its verdict. Three E bodies admit in the same report, but only one complete load admits. Zero new F admissions or source-body executions follow.

The [U wave12 A readback/CSVs](../archive/experiments/u-imports/wave12-20261026/analysis.md) retains mnt_idmap_get and llist_add.15339 destination-is-not-writable refusals. Their actual store states are untrusted_ptr_mnt_idmap and untrusted_ptr_llist_node. The existing kernel check refuses these states before searching field authority; type-wide permissions under F cannot make an untrusted destination writable. The first function has a source-written mnt_idmap type while the second remains unresolved, and neither yields a new F request. Both raw KVM triplets reproduce; the prior complete permission table and seven requests/three grants remain unchanged, with no new F guest or admission. The [next U readback](../archive/experiments/u-imports/wave13-20261026/analysis.md) adds the two fileattr writers: both source-written types resolve to file_kattr, and both rejected four-byte stores already have exact common and local authority declarations. Their actual untrusted_ptr_file_kattr state still fails before field-authority lookup. This supplies no new request or grant; both raw store states and the full retained permission table reproduce.


## Missing precondition proofs cannot be replaced by run-time guards, October 27

The [U wave36 compiler correction/CSVs](../archive/experiments/u-imports/wave36-20261027/analysis.md) traces an apparent E annotation/code-order discrepancy to typed-memory helper inlining. The old types pass inserted a NULL branch and invalid-opcode trap before inlining a helper whose precondition lacked a source proof. E happened to retain its checked call. A full old-output reproduction locates the first real difference at that pass; the earlier alloca-only LLVM comparison was incomplete. The corrected generic inliner retains the actual checked call when a proof is missing, without assuming non-nullness or discarding other contracts. This implements the existing no-added-check rule in AGENTS.md; it adds no new rule.

All 114 observed guarded WK closed preparations are rebuilt and loaded in real KVM. Removing the guards loses ftrace_test_record's independent root proof and complete load at typed-write-authority erasure. Two other old zero returns had no root proof and must not be counted as lost admissions. The audit covers all individual compilation logs but only the retained closed-load type logs; reused option inputs cannot be declared clean from missing logs. Keep the published A–D totals labelled as historical recipes until a corrected whole-image run replaces them. The repaired kmsg plain/E streams and permissions match, allowing E rule attribution, but the admitted root still cannot complete loading because prb_next_seq uses a nullable pointer. Write permission cannot repair that pointer or the erased authority contract. Source-effects allowance does not establish lowered-code equivalence or native protocol progress.


The [wave37 post-option F replay/CSVs](../archive/experiments/u-imports/wave37-20261027/analysis.md) freshly reproduces fourteen historical controls and tests all eight source-justified proposals. Every requested authority refusal clears, but all candidates still fail CPU-offset bounds, hrtimer member bounds or ACPI pointer-member access; permission is not an admission gain. Three historical generated-entry inputs with added guards remain excluded and source-unjustified. A direct compiled leaf also has no repeated types log: its published-contract driver record and the complete absence of the inliner’s invalid-opcode call identify that preparation path. The corrected compiler retains all nine preceding matched E gains, while the earlier ftrace_test_record loss remains explicit. Fresh source controls still refuse both changed-field effects despite type-level permission, so the wider permission does not supply a differential allowance.


## Native prototypes omit memory and resource preconditions, October 29

The VERIFY2 prototype-only diagnostic admitted a call that passed one stack
byte to a native function reading two bytes. This load-only counterexample
was never executed. A native prototype describes the ABI, but a pointer type
does not describe every buffer extent or target-specific requirement. The
direct-call rule therefore requires a complete memory interface declared by
the native provider's kernel BTF, except for zero-input calls returning only
scalars or void. The caller's declaration cannot supply the provider tag.
Native body safety remains a stated mixed-tier trust assumption.

Argument-only resource checks also miss implicit current-task and global
arguments. The retained load-only counterexamples release RCU or put the
current task without an explicit argument. Direct native calls reject while
the verifier tracks references, locks, RCU, IRQ or preemption resources; those
effects need registered contracts. Checking only that immediate state missed
a real composition gap: independently checked global wrappers began with an
empty resource state and admitted the implicit put and RCU unlock. Neither
load-only counterexample executed. The repair records held resources at
global call sites and closes Native effects over visited local calls and
explicit callback addresses with a linear worklist before acceptance. Pure
globals and resource-free Native chains remain allowed. Existing registered
hook/filter rules and typed-callback checks remain independent. Raw inputs
and failures stay in `results/verify2-native-calls/`.

The October30 provider inference exposed a second boundary: an LLVM formal
with no SSA use can still be read from its incoming ABI register by inline
assembly. The first inference gave a void-pointer argument an address-only
contract and the real verifier admitted the NULL caller. That control was
load-only and never executed. Opaque assembly, calls without a proved source summary and unsupported machine/frame
intrinsics now withhold the inferred interface; the Native function still
compiles. Unit controls preserve machine instructions, and the final KVM
control rejects the caller. Raw admissions and the repaired result remain in
`results/verify2-native-contracts/`.


F8's context contracts require continuity as well as matching end states.
A lock or RCU scope released and reacquired under the same name is not the
same inherited protection; a released reference cannot be recreated as the
same owned token. The C checker now checks inherited tokens at every source
step and call continuation, and Lean proves their presence at reached source
points. Local tokens created inside a function can still be balanced in a
loop. Focused regressions cover locks, references and RCU, including separate
Native exit/enter calls. The real task/softirq/hardirq guest also loads an RCU
exit/re-entry variant through the ordinary verifier, then refuses its
composition before publication even though its final held state would match.
It never executes that variant. Opaque Native contracts promise continuity;
their internals and source coverage remain assumptions. Evidence:
`results/formal-f8/`, with the completed item in
`archive/experiments/formal-f8/analysis.md`.
