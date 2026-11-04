# Component grouping could not define safety authority

Grouping Linux functions by subsystem or ops table is useful for loading and performance, but cannot grant memory write authority or decide all users of a shared layout.

F7 reproduced the same boundary error in shared-state admission on October 29:
two separately valid contract families named one object, but one writer left
values outside the other reader's table bound. Independent family checks
reached the publication stub in the host control. The C rule-link checker and
V's Python admission now compare every fragment naming that object with its
first original contract; unrelated domains retain their own original.
The real ext4 inode/socket KVM control rejects the unsafe split and keeps the
active rule and data unchanged. The finite-domain Lean check covers their
combined source-user set. Evidence and trust limits are in
[F7's completed report](../../experiments/formal-f7/analysis.md), with the
before-fix failure retained in `results/formal-f7-domains/before.log`.

## What happened

[b741552c](https://github.com/eunomia-bpf/ebpfos/commit/b741552c) on 2026-10-06 described functional components with owned data; [7a03732b](https://github.com/eunomia-bpf/ebpfos/commit/7a03732b) the same day made functions and types the safety units. The [M3 discovery history](../history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md) records ambiguous writers and field-name corrections. Current [design Components, data and versions](../../docs/design.md) explicitly says grouping grants no safety authority. Its Safety item 3 still uses component-owned-field wording; that residual wording is a documentation inconsistency, not evidence of a different implemented permission model.

## Root cause

Inference: a coarse partition could assign authority not justified by a function’s own source, while shared types cross otherwise reasonable groups.

## Options and trade-offs

Components as safety boundaries offer simple packaging but make poor grouping a correctness risk. Function-specific source write sets and type-specific layout users require finer IR analysis; they preserve Linux sharing and make grouping affect convenience/performance only. Keeping hot edges together recovers inlining without expanding authority. Stock proof of actual field access remains required under P3/P4/P5.

## Decision and rule location

[Design Components, data and versions](../../docs/design.md) owns the function/type rule; [kernel-write idiom](../history/idioms/kernel-writes.md) details source writes. The residual Safety wording should be read against the explicit function/type rule and remains visible for design review.

## Notice it early

For any permission, identify the function’s actual source writes; for layout change, enumerate every reader/writer and inlined user. Do not infer either from a component name.

## Related lessons

[typed memory model](typed-memory-model.md), [live object ownership](live-object-ownership.md), [stale pointee layouts](stale-pointee-layouts.md).

The October14 [RT directory/accounting analysis/CSVs](../../experiments/rt-component-runtime/native-entry/setup-analysis.md)
retains a combined-header refusal for two inode BTF records: identical tags
and504-byte sizes do not merge their different complete graphs, including
after libbpf structural deduplication. Using original source function names
for C ABI normalization repairs an earlier adapter-name write-contract stop,
without granting an inode writer extra fields or non-null pointers. The final
new group keeps exact source contexts and per-function mm authority; neither
its grouping nor WK own-body admission supplies missing entry pointer facts.

The October 14 [RT VMA group/CSVs](../../experiments/rt-component-runtime/native-entry/merge-analysis.md)
repeats the combined-header problem with `vma_merge_struct`: its pointee graph
receives distinct libbpf names while the original source retains its own
tags. The existing source-type comparison refuses despite matching registers
and outer size. Separate BTF-generated adapter source units retain their
original graphs and pass the same comparison before linking into one
component object. Eight-entry KVM execution and mapping differentials pass;
no type comparison or field authority is relaxed.

The [scheduler priority-loop timing prototype](../../experiments/proto/archive/performance/sched-priority-loop-cost/analysis.md) exposes a false aggregate gate on October15. Inlining the generated source step into its callback removes the unused generated function, so841 entries apply from the unchanged842-row authority table. All135 original functions still check normally, including their source writes; the fixture aborts only after successful verification because it insists on842 live rows. Remove that literal count condition while retaining authority preparation before load and the verifier's per-function checks. The early admitted object has zero source calls; the repaired fixture supplies the measured comparisons. Table totals describe the emitted function population and do not grant or prove authority.

The October15 [RT compiler-frontier scheduler run](../../experiments/rt-live/frontier-analysis.md)
finds seven own-admitted roots reaching missing scheduler bodies. Its generated
closed selection retains the refusals instead of adding native fallback. The [capability/accounting batch](../../experiments/rt-live/capability-accounting-source-batches-20261022/analysis.md) likewise stops three query roots before BPF emission on retained assembly calls while publishing the nine verified members. Its verification collection contains all twelve selected roots, including not_compiled records; interpret each verdict and actual load attempt rather than treating collection membership as admission.
A complete write table still cannot make a static BTF function independently
global, or permit a writable byte-memory parameter to erase a typed runqueue's
field authority. The final bound rows expose an older linked libbpf that
silently omits authority transport; preserve source/compiler refusals and
transport failures separately. Actual KVM refusals stay visible; grouping and register
ABI compatibility grant neither contract. Duplicate equal record views need
an existing allocation or consistent native interface endpoint in addition to
complete storage-layout equality.


The [scheduler argument readback/CSVs](../../experiments/sc-static-calls/SCHED-ARGUMENT-READBACK-20261015.md) compares all four WK183356 fixed-memory own-loss pairs: original code bytes and normalized ELF relocations agree, while their generated callers differ. A changed whole-object hash alone did not locate a changed original computation. The typed kernel input cannot be downgraded to byte memory to erase its field authority. Existing inference also sees two2944-byte52-field `rq` records whose complete native graphs differ; three nominal pointer candidates do not match the complete source graph. Sizes, record names and module grouping cannot choose that interface. This additional missing proof is not isolated as the sole reason for inference0. Five terminal probes introduce no repair, admission or verifier change. WK retired its live unit files during initial preparation; recover SHA-checked terminal inputs from its retained ZIP rather than treating missing live files or diagnostic crashes as compiler failures.

The [RT context-compatible scheduler group](../../experiments/rt-live/context-analysis.md)
shows why emitted helper IDs alone do not describe a bare call's context:
Linux's stock timed-loop fixup inserts `arch_bpf_timed_may_goto` after
verification. Two such functions make the whole loaded graph fail a cold
context check. Attribute actual translated calls, preserve the stock timeout,
and propagate unsupported function dependencies when preparing a subset;
never erase the loop guard. The unchanged-kernel fallback binds103 entries
as one group, with55 actual authority records and explicit three-entry ABI
refusals. Group installation still grants no extra field or caller contract.

RT's emitted-entry audit also checks the final ELF BTF, after memory-contract
lowering: a source-compatible `unsigned long *` can become a 24-byte window,
an `rb_node *` a 240-byte enclosing window, or a pointer result a scalar address.
The original DI/register audit cannot establish those final native call
contracts. Plan from the emitted types, retain these refusals, and let L1
re-check the loaded globals; do not create an adapter or relabel the memory.

Opaque-pointer LLVM linking can also resolve a specialized caller declaration
to an incompatible original definition without failing LLVM verification.
The refreshed scheduler's `entity_eligible` passes `(scalar, pointer)` to a
`vruntime_eligible` definition expecting `(pointer, scalar)`. Audit physical
call types and conventions before emission and propagate that caller refusal;
source names and a valid individual body do not establish a static-library ABI.

The [118-entry runtime group](../../experiments/rt-live/timed-group-analysis.md)
also separates installed entries from executed functions. CPU hotplug and RR
workers observe 15 compiled functions, but the two new timed-loop entries get
no calls: this image omits cgroups and defaults RT_PUSH_IPI off without debugfs
control. Retaining a native export and matching its prototype does not create
a caller under that configuration. Keep their cost cells empty rather than
substituting a synthetic entry or counting workload completion as execution.

The [135-entry refreshed scheduler group](../../experiments/rt-live/cohort-analysis.md)
also finds a runtime counterexample to treating registered dispatch as complete
closure: the136-entry candidate faults in `sched_cgroup_fork`'s checked callback
failure branch under BusyBox. Its admitted body and registered handler ABI do
not prove that every valid source target is accepted. Preserve the guard and
propagate the unestablished target-set refusal; do not whitelist the function,
fall back to a native body, or silently reduce an opened group through per-entry
probes. Binding rollback succeeds here but cannot undo earlier stores or locks.

The [October15/16 scheduler/BusyBox library preparation](../../experiments/rt-live/union-preparation-analysis.md)
separates compiled-call eligibility from patchable native entries. Propagating
a missing ftrace site through the compiled call graph discarded seven valid
previous entry candidates; retaining the internal bodies recovers all seven
before execution. It does not make their own native entries patchable.
BTF availability also does not establish context-specific registration: the
199-entry candidate rejects an existing per-CPU store descriptor before body
checking. A subsequent whole load reaches a typed spinlock call and refuses
an anonymous fixed-memory writer contract. Preserve both real stock failures
and their dependent roots; neither own-body admission nor equal physical
register/layout shapes establishes every actual caller contract. U's real
global storage cannot repair an incompatible compiled formal by itself.

The [October16 scheduler instruction review](../../experiments/rt-live/machine-code-analysis.md)
finds an ABI-identical native forwarding wrapper whose removal still changes
admission. Both direct-call library copies reject `_raw_spin_lock` because
`bpf_per_cpu_ptr` plus a real subobject offset lacks referenced/trusted origin
at the native call; the intervening typed compiled boundary had supplied a
contract. The optimization stays diagnostic. Preserve actual subobject trust
through inlining before removing such boundaries; matching registers, source
object addresses and unchanged native call metadata alone do not provide it.

The [October16 whole scheduler source link](../../experiments/rt-live/module-analysis.md)
retains all827 originals and their owned tables as one source unit, while the
ordinary compiler still refuses328 unbound real allocations. Filtering unrelated
LLVM used-list registration roots removes image-wide retention without dropping
actual module references. Native declarations must exclude the whole inside
module at once; a per-function or preparation-only catalog does not describe
that boundary. Check required definitions after successful compiler stages.
Packaging all source bodies neither grants write authority nor establishes
real storage, final ABI closure, verifier admission or all-CPU quiescence.

The [October16 complete scheduler storage replay](../../experiments/rt-live/storage-analysis.md)
also separates unknown assembly effects from a blanket liveness assumption.
The existing complete MC analysis can establish that a retained instruction
names only explicit LLVM pointer operands, even after the normal pass has
retargeted the module to BPF. Hidden symbols, implicit CPU/stack effects and
unknown accesses stay opaque; actual global operands stay live. This removes
316 earlier storage stops without admitting the complete module or granting
pointer authority. The12 live refusals and later selector retention/alias
validity defects remain explicit.

The follow-up [whole scheduler selector repair](../../experiments/rt-live/storage-analysis.md)
retains all owned data through ordinary DCE without fabricating compiler-used
data references. Per-CPU lowering can turn such a reference into an illegal
nonzero GEP. Unreferenced outside aliases also must not root unrelated image
allocations whose definitions later become native declarations. Retain real
source requests, inside aliases and all actual references; restore original
linkage after selection. Both diagnostic units become LLVM-valid and retain
827 originals; all860 lowered function bodies compare equal, while12 real
storage refusals still prevent admission and activation.

The same whole-unit follow-up also repeats native linker-array resolution after
storage binding. Definition-owning source units become native declarations
only during that walk. Reuse all object, extent, layout and loop checks at the
later point; do not guess a boundary allocation. Three scheduler-class loops
then advance and ten real storage failures remain. The23 array controls keep
missing VARs, gaps, aliases and source-contract refusals, with512 host-only
comparisons; whole-module admission and activation remain zero.

The [scheduler provider-argument repair/CSVs](../../experiments/sch-file-link/provider-abi-20261016/analysis.md)
extends the opaque-pointer recurrence: all four physical registers can be
pointers while source positions differ and one carries a compiler-private
packet. Native import discarded the declaration's packet marker, so a later
bare LLVM join lost the chance to prove the mapping. Keep available compiled
providers out of native import until the C++ packet join; refuse unresolved
native packets and audit call/definition packet roles after linking. Only needed
provider definitions participate in ambiguity checks; unrelated diagnostic
loader copies supply no source dependency. Five mismatches occur in three
refused originals, with none in272 resident artifacts. The repair advances
cputime to real field-authority/trust failures, rather than granting those
facts. Final KVM links/restores273 including one new deadline entry; source
function hits and return/state equivalence remain unmeasured.

The [embedded helper write check/CSVs](../../experiments/sch-file-link/embedded-writes-20261016/analysis.md)
then reproduces the cputime refusal with the helper's two relative declarations
already present. The verifier retains `task_struct` plus the member offset,
so those declarations alone do not name the actual checked destinations.
Deriving the same two source stores in the direct caller's proven containing
coordinates removes that refusal with identical object bytes; both final KVM
arms link/restore276. Equal-sized nominal overlays, unknown addresses and
unrelated caller fields remain excluded. The memory-model document records
the compiler rule; no field permission is treated as pointer or lifetime proof.

## Pure-view entry contracts include argument requirements, 2026-10-16

The [PP publication check/CSVs](../../experiments/pp-process-versions/argument-analysis.md)
adds a cold argument-requirement comparison beside existing register/layout
checks. A global's verified domain can include a scalar maximum, byte-count
pairing or interior offset not established by an equal native prototype.
Three harmless constant-return controls verify, then six single/mixed table
publications refuse;6,144 old-policy calls remain correct. No mismatched
control is invoked natively. The check belongs at publication, with no extra
per-call selection. Native lifetime obligations still follow Linux's discipline.
The272-object metadata census also finds three compiler-inferred CPU bounds
absent from native BTF; argument compatibility is not admission, and the new
restriction is applied to pure views rather than silently regressing RT's
existing compiler-audited entry path. Exact contract matching is conservative;
carrying caller-derived facts is separate future work. Raw final controls:
`results/pp-argument-controls-20261016-03/`.

The [typed operations binding compiler](../../experiments/pp-process-versions/table-analysis.md)
extends this boundary to construction-time stores. BTF uses separate function
prototype records when parameter names differ: the retained slot and original
function have identical return/argument type IDs but different prototype IDs.
Compare those type IDs while ignoring parameter names; do not reduce pointees
to equal register widths. Argument declaration contracts or reserved parameter
naming need caller evidence beyond a field prototype and remain refused. The
emitted C also checks the consumed header's full slot type and layout. This
compiles attachment stores; it establishes neither object ownership nor that
an arbitrary callback's policy is correct for its callers.

The [constructor-store follow-up](../../experiments/pp-process-versions/constructor-analysis.md)
finds that parsing two modules into one LLVMContext renames an identified record
even when its source identity and layout agree. Use the source record declaration
and the linked record layout rather than comparing those temporary IR names.
An equally sized unrelated record still refuses. A read-only pointer projection
can also be rooted in a global rather than the constructor object: the earlier
compiler actually accepts that counterexample. The repaired argument-origin
walk refuses it and leaves the valid native constructor object byte-identical.
This supplies no ownership proof; the owner still establishes the table and
view lifetime.
The [P record-link replay](../../experiments/p-asm-files/self-record-contracts-20261021/analysis.md) reuses a bounded-memory interface only after proving every stored address stays inside the same complete source record, with no external pointer, owned slot or later dereference. Preserve the stores and caller checks; merely strengthening a typed parameter supplies no typed producer. Declare integer address observations as well as pointer fields when comparing private records across separate native and eBPF allocations.
The [literal-marker follow-up](../../experiments/p-asm-files/literal-record-contracts-20261021/analysis.md) also needs the existing literal-value proof and complete unowned-slot coverage before selecting that memory interface. Literal choices supply no pointee authority; dynamic or loaded values, atomic stores and ownership annotations keep their existing obligations.
The [untrusted-address follow-up](../../experiments/p-asm-files/untrusted-record-contracts-20261021/analysis.md) retains that qualifier while closing numeric uses and complete unowned slots. It adds no trust: dereferences, escapes and additional ownership tags still refuse the representation-only interface.
The [qualified-padding follow-up](../../experiments/p-asm-files/qualified-record-padding-20261021/analysis.md) uses qualified types only to establish member extents. Intersecting accesses keep their original permission checks; nonzero padding controls distinguish this rule from the existing zero-span proof.
The [empty-member follow-up](../../experiments/p-asm-files/empty-source-members-20261021/analysis.md) shares the existing clear-proof check with scalar and union analyses: only complete empty C structs with mutable, unannotated storage qualify; missing layouts, zero-length arrays and const or tagged members retain their exclusions.
The [retained-address replay](../../experiments/p-asm-files/retained-address-packets-20261021/analysis.md) closes prepared numeric-only address uses through the existing caller-owned scalar packets after compilation, preserving source callable registers and ownership exclusions. Apply the same compiled-unit phase to leaves, retain only actual provider imports, and retire stale changed-body receipts; a pointer-to-integer cast alone preserves verifier pointer state. Reapplying that phase is idempotent; re-extracting final linked output as source units still rejects its retained source signature. The [RT component replay/CSV](../../experiments/rt-live/retained-packet-batches-20261021/analysis.md) also needs the complete compiler-unit phase before native-register restoration. Plain LLVM linking leaves unsized arguments; replaying only scalar packets still leaves rejected typed-pointer and widened member stores. The common linker applies the existing memory and address lowerings together and admits all three additions at the unchanged L1 limit. Their live call counts remain zero; this is admission and lifecycle evidence, not live-state execution or general pointer-producer support.
The [source-cohort refresh](../../experiments/p-asm-files/source-cohort-refresh-20261021/analysis.md) finds that rescanning already packed units missed mandatory memory requirements present before packing; recompilation through existing C++ passes recovers them. Reuse the matching whole-image prepared input and refresh required ABI providers: raw canonical source and retained provider interfaces refused linkage during this run. The [object-contract composition follow-up](../../experiments/p-asm-files/object-contract-composition-20261021/analysis.md) preserves non-NULL requirements when introducing trusted roles: `arg:nonnull` selects bounded memory, whereas a trusted object is non-NULL unless explicitly nullable; combining the roles refused entry before the caller's real pointer mismatch became visible. The [writer-stability follow-up](../../experiments/p-asm-files/user-writer-stability-20261021/analysis.md) retains user-slot layout proofs through checked non-NULL and inferred output roles, while preserving exact domain, mutability and ownership exclusions. The [whole-image pointer replay](../../experiments/p-asm-files/pointer-cohort-20261021/analysis.md) also requires current whole-module preparation before extraction: stale cursor-result and scalar-tail conventions introduce 13 link refusals and a six-argument lowering failure. Retire affected call receipts using the actual emitted-call census: unchanged call-free units can retain their body evidence even when M2 follows referenced data to changed functions; every original source-closure edge remains required. The [numeric-exchange follow-up](../../experiments/p-asm-files/atomic-slot-contracts-20261021/analysis.md) exposes checked full-slot exchanges and retains mandatory access extents before nominal object inference and scalar-packet guards obscure the source descriptions. Scalar-only writer analysis reuses the unowned numeric-slot span while retaining atomic order and granting no pointee authority. The [required typed-input follow-up](../../experiments/p-asm-files/required-entry-spans-20261021/analysis.md) turns mandatory accesses into checked caller obligations, without assuming any caller satisfies them. Required and optional inferred roles must recover the same source layouts and private caller context; settle role and storage inference together so a repeated pass cannot change the interface. Explicit source roles and component exports retain their checked requirements. The [saved read-cursor follow-up](../../experiments/p-asm-files/saved-read-cursors-20261021/analysis.md) closes cursor observations in unowned output slots; inferred memory extents and read-only object roles must compose with the resulting address-word transport, or independently compiled callers and callees choose different physical prototypes. The [cursor-reload follow-up](../../experiments/p-asm-files/cursor-reloads-20261021/analysis.md) recovers optimized local slots from an exact `dbg.value(address, deref)` at a matching fixed stack allocation and reuses scalar storage spans for numeric observations in mixed records; neither description establishes pointee authority. The [read-result forwarding follow-up](../../experiments/p-asm-files/forwarded-cursor-reads-20261021/analysis.md) closes returned uses in both read-graph consumers and retains the existing primitive read contract before scalar packing hides the forwarding graph; after a compile failure, stop fixture construction and require the freshly compiled target and provider units before crediting execution. The [scalar-result follow-up](../../experiments/p-asm-files/scalar-data-results-20261021/analysis.md) separates ordinary integer results from address-return contracts; test state snapshots must bind only declared original globals, preserving synthetic input-map definitions and sections. The [relative-reader follow-up](../../experiments/p-asm-files/read-address-offsets-20261021/analysis.md) factors only an existing checked load’s global base and numeric offset, preserves its footprint and grants no writable or trusted authority; private original globals provide differential inputs without writing live per-CPU state. The [composed finite-result follow-up](../../experiments/p-asm-files/composed-symbol-results-20261021/analysis.md) reruns the ordinary result lowering after provider decoding; only descriptor offsets already checked against a complete data object become inbounds, and loaded or computed dynamic pointer results remain excluded. Differential extraction must retain generated readers and referenced source data initializers. The [loaded address-offset follow-up](../../experiments/p-asm-files/loaded-address-offsets-20261021/analysis.md) separates genuine integer displacements from narrowed pointer origins and recovers complete source cells through inferred read roles without changing authority. Private-object comparisons normalize only declared address words. The [record-view follow-up](../../experiments/p-asm-files/record-writer-views-20261021/analysis.md) composes a complete unowned address slot with its closed checked-read graph when recovering a scalar-storage writer ABI. The ordinary read pass must lower the pointee reads; full-object extents, scalar writes, explicit source roles and exclusions for atomic or protected slots remain checked. Its matched typed frontier and KVM byte observations separate completed closures from the later barriers. The [address-copy comparison](../../experiments/p-asm-files/address-copy-writers-20261021/analysis.md) also recovers complete unowned copies of closed address representations. When other formals become byte-memory interfaces, a remaining NULL-observing typed writer still needs its real private caller state: independent verification otherwise checks an unsupported native write branch even for a NULL caller. The linker retains entry/export contracts and rechecks actual private call obligations; the KVM regression and its repair remain in the CSV. The [derived-cursor follow-up](../../experiments/p-asm-files/derived-cursor-copies-20261021/analysis.md) checks every loaded origin when a saved cursor suffix has no reads of its own. A failed candidate must clear its temporary read list before trying the original fallback; otherwise a rejected origin can supply stale observations, as the fabricated-arm control demonstrated. The [checked-reader follow-up](../../experiments/p-asm-files/checked-reader-inputs-20261021/analysis.md) retains mandatory source input extents before argument packing obscures them; lowered reader calls still count as read observations, and only an actual full-word reader supplies loaded address bits. These descriptions preserve checked call requirements and grant no pointee authority. The [read-only packet follow-up](../../experiments/p-asm-files/readonly-packet-context-20261021/analysis.md) rechecks inferred scalar-read roles and generated artificial packet formals before choosing ordinary memory interfaces or caller-state verification. Explicit source contracts and entry/export bounds still apply; private-helper admission is not independent global-body evidence. Annotation arrays contain tuple nodes: inspect their operands instead of casting them to DINodes. The [RT live-entry follow-up](../../experiments/rt-live/rtmutex-atomic-batches-20261021/analysis.md) retains `rt_mutex_init_proxy_locked`'s source-prototype refusal and proxy unlock's unnamed source-storage mismatch: admission and private object-byte equality do not establish their interfaces to actual Linux callers. Two related initializers admit but stay unreached in contended PI-futex tests, which receive no compiled-body execution credit.

The [BTF projection follow-up](../../experiments/pp-process-versions/projection-analysis.md)
exposes a second declaration-walk trap: stripping every derived debug type
collapses `record **` into `record`, allowing a field load from the wrong
allocation. The retained earlier compiler accepts that counterexample. Consume
exactly one pointer at the constructor argument, then only aliases and supported
qualifiers before the record; apply the same distinction at each path member.
The corrected compiler refuses it without changing the valid constructor or
projection bytes. Selected field offsets are checked against source declarations;
the explicit final `void *` owner bridge still supplies no ownership proof.

The [RT selected-export context class](../../experiments/rt-live/context8459-analysis.md) finds16 whole-graph-admitted exports refused because an unreachable diagnostic entry calls bpf_find_vma. Native context eligibility now starts at the ABI-checked export and follows stock-resolved direct calls and every function-address callback; it keeps all reached helper/private-stack checks and refuses unknown tail/exception closure. Seven paired cold controls distinguish unused diagnostic code from direct/callee/inlined-callback/address-callback helper dependencies;3 safe controls open only inactive journals and4 reachable-helper cases still refuse. The initial map-lookup control had no retained helper after stock inlining and supplies no negative-control evidence. All16 original executable/authority pairs stay exact;normal and failure KVM link338 and restore338. Group membership and diagnostic scaffolding grant no field or execution-context authority.

## PP source discovery, 2026-10-17

The [PP source-allocation follow-up](../../experiments/pp-process-versions/owner-analysis.md)
finds multiple BTF records named `file` in the actual image. A global name
lookup refuses the otherwise valid publication. Follow the specific record
reached by the constructor's real pointer loads, then match the selected source
member and byte offset; do not merge all equal names into one identity. The
factory association requires a direct allocation with source `noalias` and
constant `allocsize`, a typed embedded table address and a publication store
of that same value. Multiple supported associations refuse. This discovers
an association, not object ownership or a view-lifetime proof.

## Source-selected constructor publications, 2026-10-17

The [PP publication follow-up](../../experiments/pp-process-versions/publication-analysis.md)
retains four inputs accepted by the prior constructor compiler: casts into a
scalar field, another record pointer, an interior byte and a dynamic offset.
Finding the constructor argument underneath a store does not establish that
the destination is its operations field. The shared C++ source analysis now
requires a constant direct field address, complete pointer storage and the
table's declared record identity and size. Both explicit and inferred selection
refuse those inputs. Unique extracted constructors and table publications can
be selected without supplied names; ambiguous choices refuse. These are source
association checks, not ownership, initialization or lifetime proofs. The valid
Linux projection and constructor bitcode and object remain byte-identical.


The [October19 numeric-entry audit/CSVs](../../experiments/v-verifier/ENTRY-ADDRESS-DOMAINS-20261019/analysis.md) separates observing a full address from consuming its pointee layout. A closed numeric graph can carry the original register into an existing checked scalar native boundary;it supplies no embedded offsets or pointer capability. Enable this only in ABI comparison,keeping typed-object inference strict. Across the whole200-name argument class,10 of16 field-audit stops advance to the real native-void/typed-context refusal;195 body admissions retain andnew links0.108 controls preserve the inference negatives and513 host native result/state pairs match. The real shared KVM workload has0 active targets,so its matching output is native fallback,not a representative compiled-body differential.


The [October19 zero-extent entry batch](../../experiments/v-verifier/ENTRY-PROBE-WORDS-20261019/analysis.md) initially closes no new read graph:count_strings_kernel carries its address through generated loop state. A solely untrusted void/primitive formal already has zero extent;scalar transport grants no pointee capability. Retain every use and reverify normally instead of inventing a loop-state pointer contract. Across262 argument refusals,3 inputs change,1 cold refusal newly links and0 admissions arelost. The120-slot native-call body isbyte-identical;onlythe admission wrapper adds1 load.22 host controls/1283 state pairs pass,but0 witnessed target calls leave the representative KVM differential open.


The [October19 closed-read entry replay](../../experiments/v-verifier/ENTRY-READ-CASTS-20261019/analysis.md) finds that a local void-pointer cast alone imposed a trusted-object contract on eight callbacks, even though every use stayed inside the existing checked read/representation graph. Reusing that complete proof before inferring trust advances all eight, links six new names and witnesses 2,052 compiled should_flush_tlb calls with native-equal shared-mm traffic. Two callbacks still lack entry sites; five newly linked bodies have no observed calls. Writes, native object consumers, escapes and explicit contracts retain their obligations (133 host controls). Address bits do not gain type, extent or lifetime from this decision. Checked read helpers add guards: terminal module NULL tests total16→37; cycle cost remains unmeasured. Body admission stays37→37, so this is entry coverage rather than a new whole-image verifier count. Compressed raw: results/v-entry-caller-inputs-20261019/; adjacent CSVs retain every outcome.

The [October21 RT processor-state batch](../../experiments/rt-live/processor-state-batches-20261021/analysis.md) retains seven admitted source register-state units refused by image linking: five name bpf_reg_state and two use an anonymous source storage type. Their complete object layouts do not match the actual L1 BTF, so none reaches guest admission. Six alternative processor/interrupt units match and publish; their sampled entries remain unreached. This is a source/image type boundary, not a compiler or verifier rejection of the source bodies; the initial preparation and matching failures remain in the raw extract. The [RT log-state batch](../../experiments/rt-live/log-state-batches-20261021/analysis.md) reaches the same boundary for inat_get_avx_attribute: kernel-global binding reports physical array-layout mismatches and aborts with live Linux allocation lacks real kernel storage. Retain that LLVM diagnostic as a host preparation refusal; the decoder never reaches guest admission, while three other helpers publish with zero sampled entries.

The [October21 RT ACPI batch](../../experiments/rt-live/acpi-resource-batches-20261021/analysis.md) composes callers from already compiled resource leaves with checked argument transport, but the extended-address root still lacks its own nested `resource_win` write declaration at offset24/size8. L1 refuses program loading and the framework preserves all earlier bindings. Importing a callee and its field metadata does not grant the caller those writes; retain this missing source projection separately from compiled dependency and native-entry ABI refusals. Four other entries admit and link but remain unreached in the measured workloads. The [mapping-state follow-up](../../experiments/rt-live/mapping-preparation-batches-20261021/analysis.md) likewise admits the six-instruction VMA unlink initializer but observes no entry calls: source-visible callers can inline its store. Another prepared root still fails exact `task_struct` storage binding; neither a source call nor own-body admission supplies the missing execution or storage evidence. The [frame/reference follow-up](../../experiments/rt-live/callback-frame-batches-20261021/analysis.md) retains L1 layout refusals for newly closed `bpf_verifier_env` users and for `bpf_link`/`bpf_prog` references; canonical closure completion cannot replace storage matching in the execution image. The [pipe-limit follow-up](../../experiments/rt-live/pipe-limit-batches-20261021/analysis.md) likewise records zero pipe-helper entries despite all observers attaching and real quota/recovery cases passing; keep admission and lifecycle evidence separate from entry execution. The [terminal cursor/color follow-up](../../experiments/rt-live/terminal-color-batches-20261021/analysis.md) instead observes 128 calls per new body through real console writes and verifies screen cells and cursor positions against separate native Linux; matching actual caller context establishes execution here, without extending the per-function authority. The [serial follow-up](../../experiments/rt-live/serial-frame-batches-20261021/analysis.md) resolves the timeout caller's compiled frame-size dependency and admits it, but observes 130 calls only at the frame-size entry through real serial setting changes. A callee hit does not establish execution of every caller that imports it. The [pipe-buffer follow-up](../../experiments/rt-live/pipe-buffer-batches-20261021/analysis.md) refuses two reference helpers when a tagged page-head word becomes a scalar before a refcount load; a declared buffer extent and a checked numeric read do not confer authority over the resulting address. Keep that refusal atomic while publishing independently admitted zero-page callbacks. The [TTY baud follow-up](../../experiments/rt-live/tty-baud-batches-20261021/analysis.md) observes 130 encoder and 386 input-baud calls, but refuses the wrapper when a typed `tty_struct` subobject reaches an imported step's fixed-memory argument: that contract cannot erase the existing write authority. Preserve this boundary and the prior bindings; neither a valid compiled callee nor its ordinary entry admission grants the missing composed argument proof. The [VT query follow-up](../../experiments/rt-live/vt-query-batches-20261021/analysis.md) reaches 256 Unicode-to-font calls but refuses the second cursor byte beyond its one-byte native entry span and a typed-global variable offset. A larger callee access alone is not evidence of caller storage; both refused requests retain earlier bindings. The [RT system-query batch](../../experiments/rt-live/system-query-source-batches-20261022/analysis.md) likewise admits the load-average body but refuses its named entry when the second of three word stores exceeds an eight-byte pointer span. Preserve that real caller-capacity boundary; the separately published memory-info helper has zero observed calls because its tested native callers inline it.

The [October21 RT null-device batch](../../experiments/rt-live/null-device-batches-20261021/analysis.md) retains three preparation boundaries: null_lseek cannot match source file storage type40520 to L1, read_null/write_null fail logical argument-layout matching, and write_iter_null lacks a compiled iov_iter_advance dependency. All four stop before guest loading. Three independent callbacks publish and witness384 pipe-drain/256 iterator-read calls; an admitted caller body alone does not supply its missing compiled dependency or matching storage.

The [October21 RT filesystem follow-up](../../experiments/rt-live/filesystem-operations-batches-20261021/analysis.md) closes simple_xattr_space through the existing body-only member path: strlen lacks a native trace entry but compiles as a subprogram and is imported with a direct BPF call relocation. The complete caller/member object then admits in433 instructions; neither the absent native entry nor the earlier missing-provider record supplies admission. The xattr-size entry remains unreached, while simple_statfs executes384 calls. File-layout and source-prototype refusals remain separate before-guest boundaries. The [October22 error-sequence cut](../../experiments/rt-live/error-sequence-source-batches-20261022/analysis.md) admits four original library bodies whose native instructions exist without reserved entry sites. A checked source join imports errseq_check_and_advance into syncfs, but unresolved filesystem callback targets still prevent complete caller compilation. Keep source admission, member composition and native publication separate; neither missing entry instrumentation nor a successful child join permits rewriting ordinary native instructions or inventing a callback target.

The [integer parsing follow-up](../../experiments/rt-live/integer-parsing-batches-20261021/analysis.md) needs the same private argument layout retained in the C export scope before checked Fast-to-C call rebinding. Imported component functions must stay private when closed libraries overlap; `--private-providers` uses the existing C++ source-closure linker while preserving shared data. Fourteen L1 admissions cover seven closed libraries, without body invocation; six missing trace sites and one pointer-returning entry still prevent native publication.

The [RT directory-entry follow-up](../../experiments/rt-live/directory-entry-batches-20261021/analysis.md) removes an entirely unobserved native register suffix with the existing defined-body transformation, extending its prior packed-entry use. The original logical C signature and native result/register checks remain; no pointer is reconstructed. Fresh L1 admission and 512 compiled directory-read calls pass seven native comparisons, including protected outputs and rejection before the callback. Fourteen host controls retain unsafe/observable formals; earlier logical-argument refusal is preserved. The [RT ioctl follow-up](../../experiments/rt-live/tty-ioctl-batches-20261021/analysis.md) finds that its file input was already an unused integer word: requiring a complete historical pointee layout protected no object access and incorrectly refused the command-only callback. Retain nominal types, qualifiers/tags and native register positions; used values and pointer formals keep their existing checks. Removing that extra requirement permits 1,024 compiled ioctl calls, including null/protected arguments, with paired controls retaining the other refusals.

The [RT callback-batch refusal/CSV](../../experiments/rt-live/refused-object-batch-state-20261022/analysis.md) first fails before its intended entry-type check: unused scalar formals let LLVM omit caller register initialization, and the stock verifier rejects a map-value pointer where a scalar is required. Its diagnostic now uses all four arguments. Retain the failed verifier log and verify the rebuilt fixture before awarding publication-type-check credit; this negative fixture receives no Linux-source or execution credit.

The [scheduler enum-effects study/CSV](../../experiments/rt-linking/scheduler-enum-effects-20261024/analysis.md) found DIEnumerator constants misclassified as unresolved layout elements. Recording their names, exact values and signedness recovers source layouts without adding store bounds or pointer facts; declaration order alone does not change the type. An accepted source contract also does not establish an executable update: the shared unit planner finds no surviving native copy of the accepted inline policy helper in that image.

The [selected scheduler policy/CSV](../../experiments/rt-linking/scheduler-yield-policy-20261024/analysis.md) initially stops because Linux SYSCALL_DEFINE0 exposes an external alias to a private implementation, and the live BTF omits that alias. Preserve a direct, non-interposable C alias before optimization; refuse casts, chains and hidden argument ABIs. Recover a missing callable type only from the actual homogeneous table prototype and matching ELF slot, retaining existing BTF records. An explicit effect-free syscall replacement still leaves eight original effects unresolved; its declared exception cannot admit an internal or object function that may owe its caller a release. Seven alias controls, twenty exception controls and the KVM trial retain these distinct boundaries.

The [pointer-field ABI replay/CSV](../../experiments/p-asm-files/pointer-fields-20261024/analysis.md) catches a nominal-layout shortcut: equal containing storage does not establish the layout reached through a loaded pointer. Reach the actual pointer field and compare its complete transitive type graph before retaining downstream uses; nested and transitive changed-target controls must refuse. Keep the default object-inference rule unchanged.

The [current-source file trial/CSV](../../experiments/rt-linking/entry-effects-20261025/analysis.md) separates a module-wide address use from an effect of the analyzed entry. An unrelated native operations table must not alone preserve the entry’s scalar result in shared-state comparison. Finish the exposed-callback closure first: a stored self-address, a callback that later exposes the root, helper results and complete-source comparison still retain results exactly. Nineteen controls and589 unchanged fixtures pass; two real configured Linux pairs become compatible and execute in KVM with existing per-function field permissions. This changes neither verifier rules nor functional-correctness guarantees.

The [October26 native F1 report/CSV](../../experiments/v-linking/f1-source-20261026/analysis.md) finds 17 source kfunc prototypes completed after native LTO while their renamed, identical source-built versions retain earlier prototypes. The unchanged cold linker refuses the whole journal. Carry the completed source prototype reference only when compiler IR bodies, function types and calling conventions match; retain final BTF names and the refusal for missing names. This repairs 17 native bindings with no native text changes, not a new proof or permission. Source-unit preparation also differs from native ABI eligibility: weak definitions retain ordinary link resolution, and a source compile-time assertion exposed by opening closed-caller assumptions remains a refusal. Of 14,635 earlier prepared selections, 14,360 have every recorded native entry switched; completed workload output alone does not show every body ran.

The [October26 V table-type completion/CSV](../../experiments/v-linking/f1-table-types-20261026/analysis.md) reuses the existing homogeneous-table compiler to retain 21 missing native FUNC records, of which three have prepared F1 versions. Actual ELF table values, their retained BTF prototype, the physical register signature and the unused-pointer proof all remain required; used pointers still need source evidence. A larger allocated BTF section must go through the stock final linker with the unchanged native aggregate, rather than an in-place section replacement that could overlap later allocations. KVM gains three entries and five complete selections with zero frozen-name losses; the original machine object is byte-identical, while final symbol relocation values may move. This is a native call-type repair, not field authority or verifier admission.

The [October26 V Boolean source ABI/CSV](../../experiments/v-linking/f1-closed-abi-20261026/analysis.md) finds a valid C `_Bool` formal rejected because Clang’s debug description zero-extends its existing one-bit value to the source byte representation. Accept only that exact unsigned conversion with the Boolean source type, source argument position and ABI zero extension; signed conversions and missing extensions still refuse. The existing closed-call ABI rule then restores one native entry and its two callers after optimization, without adding assumptions, instructions or checks. Whole-image KVM gains one entry/five prepared selections, with zero losses on both frozen lists.

The [October26 V full inlining-record readback/CSV](../../experiments/v-linking/f1-inlining-records-20261026/analysis.md) corrects the earlier recorded-unit coverage. A top-level YAML scan omitted nested per-TU inliner records, and resident native versions introduced additional containing bodies. Full source IR and all retained records reveal those copies. An erased helper cannot be identified from a scope line alone: trace macros define unrelated functions at the same location. Named declarations recover 232 full-input source plans without suppressing unresolved owners. The corrected replay retains all resident copies and reports the historical nine/eight frozen-list losses explicitly; it does not promote the 14,647 patched entries into complete execution of every prepared function.

The [October26 V resident-entry KVM step/CSVs](../../experiments/v-linking/f1-resident-entries-20261026/analysis.md) includes the existing resident providers in each native transaction. Binding a provider to its own entry would loop, so the direct target starts after only its ENDBR and reserved NOP. Such a label lacks an indirect-call landing pad: retain its C signature in a separate direct-only BTF prototype domain, tag it, and verify after final linking that deduplication has not erased that distinction. The pinned native-view API requires identical prototype IDs, while the direct journal checks structure. KVM opens an ordinary native view and refuses the direct body before any task/object table can receive it. Code/data bytes stay identical; 1,649 complete current source selections are recovered without new frozen source-plan losses. Existing Linux tracing proves entry observations for 597 source bodies, not execution of every prepared function.

The [October26 V C declaration F1 step/CSVs](../../experiments/v-linking/f1-source-types-20261026/analysis.md) retains missing callable types through actual C function-pointer declarations, including aggregate returns and used pointers. Compare their source identities, nominal types and physical ABI with the original source IR, then emit only constant pointer data to existing native entries. ELF pointer values and the retained pointer VAR supply the BTF prototype; identical native IR bodies inherit it with return/parameter ABI attributes intact. This recovers seven source entries and nine complete historical selections in KVM without changing executable bytes. An empty executable section can still append alignment padding during stock `ld -r`: the byte comparison caught two changed text bytes, so strip only ELF-verified empty executable sections before combining data. The two earlier killed full-LTO builds remain failures, not evidence for this route.

The [October27 V fully inlined task-unit run/CSVs](../../experiments/v-linking/inline-changed-task-20261027/analysis.md) finds that global patch completeness and task-root completeness require different treatment of resident providers. All five bodies containing the changed helper must be accounted for, and both selected providers must contain its inline ranges, but immutable task targets need no global entry NOP. Missing callers, unresolved ranges and out-of-line internal definitions remain refusals. Two inline units prepare, with one internal unit exercised through three deferred transitions and 61 KVM assertions; this does not implement out-of-line task routing.

The [October27 V private-record epoch/CSVs](../../experiments/v-linking/private-record-epoch-20261027/analysis.md) closes the actual optimized private-global accessors rather than demanding a callable body for every C helper that stock LLVM erased. A strict field-permutation contract first compares every emitted source function; only afterwards does stock O2 produce nineteen native accessors, including helpers' containing bodies. Joint publication includes their original entries and both resident generations, 57 in total. Combined adjacent accesses are allowed only for whole-object use discovery after that proof, not for the strict source contract. Two scalar Linux getters observe the real allocation in a stopped diagnostic and a separate native boot; the 317-assertion run does not establish general type-version admission or active hardware contexts.

The [October27 V private task routes/CSVs](../../experiments/v-linking/private-task-routes-20261027/analysis.md) keep unchanged imports at their original entries even inside a private task version. Ordinary final LTO initially copied `_copy_to_user` into both separate changed helpers, despite a passing 61-assertion KVM diagnostic; that result is withdrawn. Bind original bodies and storage before O2, retain call-site `noinline` through LTO, and audit the final source units for copied imports. Only unchanged read-only forwarding callers compose the actual helper contract; public callers, address escapes and stack-sensitive bodies remain refusals. Passing a callee address as its own argument must still count as an escape. The corrected task/native pair passes 61 assertions and seventeen separate-helper stack observations; ten whole-image private caller candidates remain structural, not admitted. A broader source input also introduces an empty same-named `release_thread` declaration while its actual body survives; matching source inputs and post-init treatment yields zero frozen-name losses.

The [October27 V subsystem execution/CSVs](../../experiments/v-linking/subsystem-execution-20261027/analysis.md) classify all 14,635 historical selections after a broader real KVM workload: 884 have an observed own native body, 77 only an observed containing caller, and 13,674 no retained body entry. A caller entry cannot establish which inlined source branch ran. Exact ELF-checked alias/provider mappings and the separate native definitions are required; trace absence is not proof of nonexecution. The shared reader has four controls for these distinctions. Total source-body observations grow from 674 to 886, with 222 newly observed, ten preceding bodies not retained and a union of 896; native coverage and both frozen name lists remain unchanged.

The [October27 V repeated transitions/CSVs](../../experiments/v-linking/repeated-execution-20261027/analysis.md) distinguish task count from changed-source-unit count: sixteen tasks share two immutable prepared views of one closed private helper path. Their 48 pending transitions, 526 assertions and 122 stack observations preserve old frames until return and keep selected/original peers isolated; this does not admit sixteen new source units or general public callers. The reporter validates each worker count against actual rows, reports sixteen distinct blocked task PIDs and refuses the saved one-task run for a sixteen-task claim. Three full-image cycles still cover every historical entry set, while last retained traces vary from 886 to 861 bodies; no source-plan or native admission is lost.

The October30 source-derived F7 regression found a renamed private LLVM writer missing from a source-name lookup. A matching source name can denote several retained bodies after linking or specialization. The existing state-contract reader now checks every matching emitted copy before combining its write range; source grouping cannot hide one writer. The before-fix range omission, corrected source controls and KVM metadata-checker refusal are retained in the [source-contract PoC](../experiments/formal/formal-f8-derived/analysis.md).


The [table-callable name PoC](../../experiments/v-linking/l9/callable-names/analysis.md)
repeats the distinction between identity and permission. Omitting a table
method from text-entry publication must not discard its native load prototype.
The compiler retains callable identities separately and emits the existing
BTF target tags. When native names are permuted, the source spelling can name
another function; only the requested method's own aliases supply that mapping.
The shared resolver does not select a function by a compatible prototype or
another method's tag. Real KVM admits the methods as verified eBPF and checks
their actual attach BTF identities. Those names grant no field write authority,
object ownership or lifetime.


The [callable-context PoC](../../experiments/v-linking/l9/callable-contexts/analysis.md)
reproduces matching return values with the wrong native attach prototype when
names are permuted and preparation has already supplied a target hint. Preserve
the program section's or member's source identity through that lookup, then
consult hints if it cannot resolve. A source-named plan and a native-named plan
can identify different functions with the same spelling. The focused KVM check
reads actual attach BTF IDs; execution output alone missed this context error.
